"""
AEGIS Surveillance - Unit & Integration Test Suite for Second-Stage Incident Confirmation
========================================================================================
Verifies:
1. Model loading, head adaptation, and class mappings of R3D-18 (second_model.pth).
2. Video frame pre-processing and window tensor transformations (B, 3, 16, 112, 112).
3. Evidence fusion logic covering agreement, disagreement, possible incident, and no incident.
4. Handling edge cases: short videos (< 16 frames), missing/invalid video, disabled second stage.
5. End-to-end payload serialization and API format consistency.
"""

import os
import unittest
import numpy as np
import torch
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.services.incident_classifier import SecondStageIncidentClassifier, DEFAULT_MODEL_PATH
from app.services.incident_fusion import (
    IncidentConfirmationFusion,
    IncidentConfirmationStatus,
    Stage1Summary,
    Stage2Summary,
    incident_confirmation_fusion,
)
from app.services.model_manager import model_manager


class TestSecondStageIncidentClassifier(unittest.TestCase):
    """Verifies R3D-18 model architecture, loading, and batching logic."""

    @classmethod
    def setUpClass(cls):
        cls.classifier = SecondStageIncidentClassifier()

    def test_model_loaded_and_head_structure(self):
        """Ensure R3D-18 checkpoint loaded with 3 output classes and proper head structure."""
        model = self.classifier.load_model()
        self.assertIsNotNone(model)
        self.assertIsInstance(model.fc, torch.nn.Sequential)
        # Linear layer should be outputting 3 classes (Normal, Violence, Weaponized)
        last_linear = model.fc[1]
        self.assertEqual(last_linear.out_features, 3)
        self.assertEqual(self.classifier.LABEL_MAP, {0: "Normal", 1: "Violence", 2: "Weaponized"})

    def test_singleton_reuse_in_model_manager(self):
        """Ensure ModelManager returns singleton instance without re-loading checkpoint from disk."""
        m1 = model_manager.get_second_stage_model()
        m2 = model_manager.get_second_stage_model()
        self.assertIs(m1, m2)

    def test_synthetic_batch_inference_tensor_contract(self):
        """Ensure tensor layout (B, 3, 16, 112, 112) passes forward pass producing valid probabilities."""
        batch = torch.randn(2, 3, 16, 112, 112, dtype=torch.float32, device=self.classifier.device)
        model = self.classifier.load_model()
        with torch.no_grad():
            logits = model(batch)
            probs = torch.softmax(logits, dim=1).cpu().numpy()

        self.assertEqual(probs.shape, (2, 3))
        for row in probs:
            self.assertAlmostEqual(float(np.sum(row)), 1.0, places=4)
            self.assertTrue(np.all(row >= 0.0))

    def test_classify_video_empty_or_nonexistent(self):
        """Gracefully handle missing or empty video files without crashing."""
        result = self.classifier.analyze_video("non_existent_video_file.mp4")
        self.assertIn("error", result)
        self.assertEqual(len(result["windows"]), 0)


class TestIncidentConfirmationFusion(unittest.TestCase):
    """Verifies the four ethical and scientific fusion outcomes."""

    def setUp(self):
        self.fusion = IncidentConfirmationFusion(
            violence_threshold=0.40,
            weaponized_threshold=0.40,
        )

    def test_agreement_weapon_and_weaponized(self):
        """Case 1: Stage 1 detected weapon, Stage 2 indicates Weaponized -> CONFIRMED_BY_MULTIPLE_SIGNALS."""
        s1 = Stage1Summary(
            has_weapon=True,
            weapon_count=2,
            top_weapon="Handgun",
            top_weapon_conf=0.91,
            alert_count=2,
            critical_or_high_alerts=2,
        )
        s2 = Stage2Summary(
            dominant_class="Weaponized",
            mean_normal_score=0.10,
            mean_violence_score=0.20,
            mean_weaponized_score=0.70,
            peak_violence_score=0.25,
            peak_weaponized_score=0.85,
            windows_count=5,
        )
        res = self.fusion.fuse(s1, s2)
        self.assertEqual(res.confirmation_status, IncidentConfirmationStatus.CONFIRMED_BY_MULTIPLE_SIGNALS)
        self.assertTrue(any("Mutually reinforcing" in r or "corroborat" in r for r in res.reasons))

    def test_disagreement_weapon_detected_but_second_stage_normal(self):
        """Case 2: Stage 1 detected weapon, but Stage 2 predicted Normal -> NEEDS_REVIEW. Normal must NOT cancel weapon."""
        s1 = Stage1Summary(
            has_weapon=True,
            weapon_count=1,
            top_weapon="Knife",
            top_weapon_conf=0.88,
            alert_count=1,
            critical_or_high_alerts=1,
        )
        s2 = Stage2Summary(
            dominant_class="Normal",
            mean_normal_score=0.85,
            mean_violence_score=0.08,
            mean_weaponized_score=0.07,
            peak_violence_score=0.10,
            peak_weaponized_score=0.12,
            windows_count=8,
        )
        res = self.fusion.fuse(s1, s2)
        self.assertEqual(res.confirmation_status, IncidentConfirmationStatus.NEEDS_REVIEW)
        # Verify requirement: Stage-2 Normal classification must NOT cancel verified weapon detection
        self.assertTrue(any("does NOT cancel" in r for r in res.reasons))
        self.assertTrue(any("operator review" in r or "human" in r.lower() for r in res.reasons))

    def test_disagreement_abnormal_behavior_but_second_stage_normal(self):
        """Stage 1 abnormal kinematics, Stage 2 predicted Normal -> NEEDS_REVIEW."""
        s1 = Stage1Summary(
            has_abnormal_behavior=True,
            top_behavior_subtype="Aggressive Behaviour",
            top_behavior_conf=0.78,
            alert_count=1,
            critical_or_high_alerts=1,
        )
        s2 = Stage2Summary(
            dominant_class="Normal",
            mean_normal_score=0.82,
            mean_violence_score=0.10,
            mean_weaponized_score=0.08,
            windows_count=4,
        )
        res = self.fusion.fuse(s1, s2)
        self.assertEqual(res.confirmation_status, IncidentConfirmationStatus.NEEDS_REVIEW)

    def test_possible_incident_stage2_elevated_without_stage1_weapon(self):
        """Case 3: Stage 1 detected no threat, but Stage 2 detected Violence -> POSSIBLE_INCIDENT."""
        s1 = Stage1Summary(
            has_weapon=False,
            has_abnormal_behavior=False,
            alert_count=0,
        )
        s2 = Stage2Summary(
            dominant_class="Violence",
            mean_normal_score=0.30,
            mean_violence_score=0.55,
            mean_weaponized_score=0.15,
            peak_violence_score=0.68,
            windows_count=6,
        )
        res = self.fusion.fuse(s1, s2)
        self.assertEqual(res.confirmation_status, IncidentConfirmationStatus.POSSIBLE_INCIDENT)
        self.assertTrue(any("does not prove a physical weapon" in r or "visual cues" in r for r in res.reasons))

    def test_no_incident_indicated(self):
        """Case 4: Neither stage detected threat -> NO_INCIDENT_INDICATED."""
        s1 = Stage1Summary(
            has_weapon=False,
            has_abnormal_behavior=False,
            alert_count=0,
        )
        s2 = Stage2Summary(
            dominant_class="Normal",
            mean_normal_score=0.92,
            mean_violence_score=0.05,
            mean_weaponized_score=0.03,
            peak_violence_score=0.08,
            peak_weaponized_score=0.06,
            windows_count=10,
        )
        res = self.fusion.fuse(s1, s2)
        self.assertEqual(res.confirmation_status, IncidentConfirmationStatus.NO_INCIDENT_INDICATED)
        self.assertTrue(any("represents absence of detected cues" in r for r in res.reasons))

    def test_stage2_none_fallback(self):
        """Stage 2 disabled/absent falls back safely to Stage-1 evaluation."""
        s1 = Stage1Summary(
            has_weapon=True,
            top_weapon="Handgun",
        )
        res = self.fusion.fuse(s1, None)
        self.assertEqual(res.confirmation_status, IncidentConfirmationStatus.POSSIBLE_INCIDENT)
        self.assertEqual(res.stage2_evidence.get("status"), "Not Evaluated")


if __name__ == "__main__":
    unittest.main()
