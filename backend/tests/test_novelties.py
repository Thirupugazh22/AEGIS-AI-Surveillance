"""
AEGIS Surveillance - Comprehensive Automated Verification Suite for Five Novelties
===================================================================================
Tests all 5 research novelties independently and integratively:
- Novelty 1: Role-Conditioned Contextual Alert Fusion
- Novelty 2: Pose-Anchored Weapon-to-Person Association with Temporal Persistence
- Novelty 3: Temporally Aggregated Confidence Calibration & Abstention
- Novelty 4: Event-Triggered Behavior-Inference Cascade Controller
- Novelty 5: Kinematic Behavior Subtyping & Evidence Records
- API Response & Database Schema Compatibility
"""

import unittest
import numpy as np
import torch

from app.services.alert_fusion import (
    ContextualAlertFusionEngine,
    AlertEvidenceInput,
    AlertSeverity,
    AlertStatus,
)
from app.services.weapon_association import WeaponAssociationTracker
from app.services.confidence_calibrator import (
    ConfidenceCalibrator,
    CalibrationState,
    calculate_calibration_metrics,
)
from app.services.cascade_controller import BehaviorCascadeController
from app.services.kinematic_refinement import KinematicRefinementEngine
from app.services.model_manager import model_manager


class TestNovelty1AlertFusion(unittest.TestCase):
    """Novelty 1: Contextual fusion tests covering all required operational conditions."""

    def setUp(self):
        self.engine = ContextualAlertFusionEngine()

    def test_normal_civilian_activity(self):
        evidence = AlertEvidenceInput(
            track_id=1,
            role="Civilian",
            role_confidence=0.85,
            weapon_class="None",
            weapon_confidence=0.0,
            behavior_subtype="Normal / Walking",
            behavior_confidence=0.90,
        )
        decision = self.engine.evaluate(evidence)
        self.assertFalse(decision.requires_alert)
        self.assertEqual(decision.severity, AlertSeverity.INFO)
        self.assertEqual(decision.status, AlertStatus.CONFIRMED.value)

    def test_police_role_with_weapon(self):
        # Police with handgun doing normal patrol should be authorized context
        evidence = AlertEvidenceInput(
            track_id=2,
            role="Police",
            role_confidence=0.92,
            weapon_class="Handgun",
            weapon_confidence=0.88,
            is_weapon_associated=True,
            behavior_subtype="Normal / Walking",
            behavior_confidence=0.90,
        )
        decision = self.engine.evaluate(evidence)
        self.assertFalse(decision.requires_alert)
        self.assertIn("Authorized Patrol", decision.event_title)

    def test_chef_role_with_knife(self):
        # Chef with knife in normal work activity
        evidence = AlertEvidenceInput(
            track_id=3,
            role="Chef",
            role_confidence=0.89,
            weapon_class="Knife",
            weapon_confidence=0.84,
            is_weapon_associated=True,
            behavior_subtype="Normal / Walking",
            behavior_confidence=0.85,
        )
        decision = self.engine.evaluate(evidence)
        self.assertFalse(decision.requires_alert)
        self.assertIn("Culinary Activity", decision.event_title)

    def test_unassociated_weapon_detection(self):
        # Weapon without confirmed person custody
        evidence = AlertEvidenceInput(
            track_id=None,
            role="Civilian",
            weapon_class="Handgun",
            weapon_confidence=0.82,
            is_weapon_associated=False,
            behavior_subtype="Normal / Walking",
        )
        decision = self.engine.evaluate(evidence)
        self.assertTrue(decision.requires_alert)
        self.assertEqual(decision.severity, AlertSeverity.MEDIUM)
        self.assertEqual(decision.status, AlertStatus.NEEDS_VERIFICATION.value)
        self.assertTrue(decision.human_verification_required)

    def test_thief_role_without_weapon_or_crime(self):
        # Ensure zero-tolerance identity profiling rule holds: role == Thief is NOT an alert without crime
        evidence = AlertEvidenceInput(
            track_id=4,
            role="Thief",
            role_confidence=0.78,
            weapon_class="None",
            behavior_subtype="Normal / Walking",
            behavior_confidence=0.80,
        )
        decision = self.engine.evaluate(evidence)
        self.assertFalse(decision.requires_alert)
        self.assertEqual(decision.status, AlertStatus.INSUFFICIENT_EVIDENCE.value)

    def test_missing_role_classification(self):
        # Missing role should default gracefully to Civilian/Unknown without crashing
        evidence = AlertEvidenceInput(
            track_id=5,
            role=None,
            role_confidence=0.0,
            weapon_class="Shotgun",
            weapon_confidence=0.85,
            is_weapon_associated=True,
            behavior_subtype="Aggressive Behaviour",
            behavior_confidence=0.88,
            temporal_persistence_frames=4,
        )
        decision = self.engine.evaluate(evidence)
        self.assertTrue(decision.requires_alert)
        self.assertEqual(decision.severity, AlertSeverity.CRITICAL)

    def test_low_confidence_weapon_detection(self):
        evidence = AlertEvidenceInput(
            track_id=6,
            role="Civilian",
            weapon_class="Knife",
            weapon_confidence=0.30,  # Below 0.40 threshold
            is_weapon_associated=True,
            behavior_subtype="Normal / Walking",
        )
        decision = self.engine.evaluate(evidence)
        self.assertFalse(decision.requires_alert)

    def test_unarmed_physical_altercation(self):
        # Violence without weapon
        evidence = AlertEvidenceInput(
            track_id=7,
            role="Civilian",
            weapon_class="None",
            behavior_subtype="Aggressive Behaviour",
            behavior_confidence=0.85,
            temporal_persistence_frames=4,
        )
        decision = self.engine.evaluate(evidence)
        self.assertTrue(decision.requires_alert)
        self.assertEqual(decision.severity, AlertSeverity.HIGH)
        self.assertIn("Physical Altercation", decision.event_title)


class TestNovelty2WeaponAssociation(unittest.TestCase):
    """Novelty 2: Pose-anchored association and temporal persistence tests."""

    def setUp(self):
        self.tracker = WeaponAssociationTracker(
            wrist_dist_thresh=0.35,
            min_temporal_hits=2,
            temporal_window_size=5,
        )

    def test_weapon_near_wrist_keypoint(self):
        tracked_persons = [{"track_id": 1, "box": [100, 100, 200, 300]}]
        # Create keypoints where right wrist (index 10) is at [190, 220]
        kpts = np.zeros((17, 3))
        kpts[10] = [190.0, 220.0, 0.9]  # Confirmed keypoint
        track_kpts = {1: kpts}

        weapons = [{"box": [185, 215, 205, 235], "label": "Handgun", "confidence": 0.85}]
        res = self.tracker.associate_frame(1, weapons, tracked_persons, track_kpts)
        self.assertEqual(res[0]["assoc_track_id"], 1)
        self.assertEqual(res[0]["association_type"], "pose_wrist")

    def test_weapon_far_from_all_people(self):
        tracked_persons = [{"track_id": 1, "box": [10, 10, 50, 100]}]
        track_kpts = {1: np.zeros((17, 3))}
        # Weapon far away at bottom right
        weapons = [{"box": [600, 600, 650, 650], "label": "Knife", "confidence": 0.80}]
        res = self.tracker.associate_frame(1, weapons, tracked_persons, track_kpts)
        self.assertIsNone(res[0]["assoc_track_id"])
        self.assertEqual(res[0]["association_type"], "unassociated")

    def test_temporal_persistence_confirmation(self):
        tracked_persons = [{"track_id": 1, "box": [100, 100, 200, 300]}]
        track_kpts = {1: np.zeros((17, 3))}
        weapons = [{"box": [140, 150, 160, 180], "label": "Handgun", "confidence": 0.85}]

        # Frame 1: first detection -> not yet confirmed
        res1 = self.tracker.associate_frame(1, weapons, tracked_persons, track_kpts)
        self.assertFalse(res1[0]["is_temporally_confirmed"])

        # Frame 2: second detection -> meets min_temporal_hits=2
        res2 = self.tracker.associate_frame(2, weapons, tracked_persons, track_kpts)
        self.assertTrue(res2[0]["is_temporally_confirmed"])

    def test_single_frame_dropout_tolerance(self):
        tracked_persons = [{"track_id": 1, "box": [100, 100, 200, 300]}]
        track_kpts = {1: np.zeros((17, 3))}
        weapons = [{"box": [140, 150, 160, 180], "label": "Handgun", "confidence": 0.85}]

        self.tracker.associate_frame(1, weapons, tracked_persons, track_kpts)
        self.tracker.associate_frame(2, weapons, tracked_persons, track_kpts)
        # Frame 3: weapon dropout
        self.tracker.associate_frame(3, [], tracked_persons, track_kpts)
        # Verify track history still retains persistence
        is_conf, hits, w_class, _ = self.tracker.get_track_weapon_persistence(1)
        self.assertTrue(is_conf)
        self.assertEqual(w_class, "Handgun")


class TestNovelty3ConfidenceCalibration(unittest.TestCase):
    """Novelty 3: Confidence aggregation, decay, and explicit abstention states."""

    def setUp(self):
        self.calibrator = ConfidenceCalibrator(
            confirmation_thresh=0.75,
            abstention_thresh=0.40,
            decay_factor=0.90,
            min_consistent_samples=3,
        )

    def test_temporal_confidence_decay(self):
        # A sequence where recent confidence drops sharply
        history = [0.90, 0.90, 0.90, 0.40, 0.30]
        agg_conf = self.calibrator.aggregate_temporal_confidence(history)
        # Weighted aggregate should reflect the recent drop and be substantially lower than 0.90
        self.assertLess(agg_conf, 0.65)

    def test_abstention_state_on_insufficient_evidence(self):
        state, score, rationale = self.calibrator.determine_evidence_state(
            raw_confidence=0.35,
            aggregated_confidence=0.32,
            observation_count=2,
        )
        self.assertEqual(state, CalibrationState.INSUFFICIENT_EVIDENCE)
        self.assertIn("abstaining", rationale.lower())

    def test_needs_verification_on_conflicting_signals(self):
        state, score, rationale = self.calibrator.determine_evidence_state(
            raw_confidence=0.85,
            aggregated_confidence=0.82,
            observation_count=5,
            conflicting_signals=True,
        )
        self.assertEqual(state, CalibrationState.NEEDS_VERIFICATION)

    def test_confirmed_state(self):
        state, score, rationale = self.calibrator.determine_evidence_state(
            raw_confidence=0.88,
            aggregated_confidence=0.84,
            observation_count=5,
            conflicting_signals=False,
        )
        self.assertEqual(state, CalibrationState.CONFIRMED)

    def test_ece_brier_evaluation_calculation(self):
        preds = [0.9, 0.8, 0.7, 0.3, 0.2]
        labels = [1, 1, 1, 0, 0]
        metrics = calculate_calibration_metrics(preds, labels)
        self.assertIsNotNone(metrics["brier_score"])
        self.assertIsNotNone(metrics["expected_calibration_error"])
        self.assertLess(metrics["brier_score"], 0.15)


class TestNovelty4CascadeController(unittest.TestCase):
    """Novelty 4: Event-triggered cascade inference controller tests."""

    def setUp(self):
        self.cascade = BehaviorCascadeController(
            motion_velocity_thresh=0.015,
            min_interval_frames=3,
            fallback_interval_frames=10,
            frame_width=848.0,
            frame_height=478.0,
        )

    def test_insufficient_pose_history(self):
        # Sequence of length 20 (less than 30 required for ST-GCN)
        kpts = [np.zeros((17, 3)) for _ in range(20)]
        should_run, reason = self.cascade.should_trigger_inference(1, 1, kpts)
        self.assertFalse(should_run)
        self.assertEqual(reason, "insufficient_pose_history")

    def test_weapon_triggered_inference(self):
        kpts = [np.zeros((17, 3)) for _ in range(30)]
        should_run, reason = self.cascade.should_trigger_inference(
            track_id=1,
            frame_idx=10,
            keypoint_history=kpts,
            has_associated_weapon=True,
        )
        self.assertTrue(should_run)
        self.assertIn("weapon", reason)

    def test_high_motion_triggered_inference(self):
        # Create a 30-frame sequence with large joint displacements in the last 10 frames
        kpts = []
        for i in range(20):
            kpts.append(np.zeros((17, 3)))
        for i in range(10):
            arr = np.zeros((17, 3))
            arr[:, 0] = i * 20.0  # Rapid displacement in pixel space (20px / 848px > 0.015)
            kpts.append(arr)

        self.cascade.last_inference_frame[2] = 5
        should_run, reason = self.cascade.should_trigger_inference(
            track_id=2,
            frame_idx=9,  # frames_since = 4 >= min_interval (3) and < fallback (10)
            keypoint_history=kpts,
        )
        self.assertTrue(should_run)
        self.assertIn("high_motion", reason)

    def test_periodic_fallback_inference(self):
        kpts = [np.zeros((17, 3)) for _ in range(30)]
        self.cascade.last_inference_frame[3] = 0
        should_run, reason = self.cascade.should_trigger_inference(
            track_id=3,
            frame_idx=11,  # 11 frames since last (fallback_interval=10)
            keypoint_history=kpts,
        )
        self.assertTrue(should_run)
        self.assertEqual(reason, "periodic_safety_fallback")


class TestNovelty5KinematicRefinement(unittest.TestCase):
    """Novelty 5: Kinematic subtyping with per-alert evidence audit records."""

    def setUp(self):
        self.engine = KinematicRefinementEngine()

    def test_falling_kinematics_evidence(self):
        # Generate 30 frames simulating a vertical fall (hip drops rapidly, torso tilts > 50 deg)
        seq = np.zeros((30, 17, 3))
        # Initial standing: head at y=0.2, hip at y=0.5, ankle at y=0.8
        for t in range(15):
            seq[t, [0, 1, 2], 1] = 0.2
            seq[t, [5, 6], 1] = 0.3
            seq[t, [11, 12], 1] = 0.5
            seq[t, [15, 16], 1] = 0.8
        # Fall occurs in frames 15-30: hip drops to y=0.8, torso rotates horizontal
        for t in range(15, 30):
            seq[t, [0, 1, 2], 1] = 0.8
            seq[t, [5, 6], 1] = 0.8
            seq[t, [5, 6], 0] = 0.6  # Horizontal shift
            seq[t, [11, 12], 1] = 0.85
            seq[t, [11, 12], 0] = 0.2
            seq[t, [15, 16], 1] = 0.85

        res = self.engine.analyze(seq)
        self.assertEqual(res["subtype"], "Falling")
        self.assertIn("rules_triggered", res["evidence"])
        self.assertIn("hip_drop", res["evidence"]["measurements"])

    def test_aggressive_kinematics_evidence(self):
        # Generate 30 frames with high wrist velocity (punching/striking motion)
        seq = np.zeros((30, 17, 3))
        for t in range(30):
            seq[t, [0, 1, 2], 1] = 0.2
            seq[t, [11, 12], 1] = 0.5
            seq[t, [15, 16], 1] = 0.9
            # Oscillate wrists rapidly
            seq[t, 9, 0] = (t % 2) * 0.4
            seq[t, 10, 0] = (t % 2) * 0.4

        res = self.engine.analyze(seq)
        self.assertEqual(res["subtype"], "Aggressive Behaviour")
        self.assertGreater(res["evidence"]["measurements"]["max_wrist_velocity"], 0.12)

    def test_insufficient_or_ambiguous_evidence(self):
        # Neutral stationary standing
        seq = np.zeros((30, 17, 3))
        for t in range(30):
            seq[t, [0, 1, 2], 1] = 0.2
            seq[t, [5, 6], 1] = 0.3
            seq[t, [11, 12], 1] = 0.5
            seq[t, [15, 16], 1] = 0.8
        res = self.engine.analyze(seq)
        self.assertEqual(res["subtype"], "Unknown Abnormal Behaviour")


class TestSystemIntegration(unittest.TestCase):
    """System-level integration tests: Checkpoints loading, DB models, API contracts."""

    def test_model_checkpoints_preserved_and_loadable(self):
        summary = model_manager.get_summary()
        self.assertTrue(summary["role_detection"]["loaded"])
        self.assertTrue(summary["primary_weapon_detection"]["loaded"])
        self.assertTrue(summary["secondary_weapon_verification"]["loaded"])
        self.assertTrue(summary["behavior_detection"]["loaded"])

        # Primary detector must have 10 classes
        self.assertEqual(len(summary["primary_weapon_detection"]["classes"]), 10)
        # Secondary detector must have 2 classes
        self.assertEqual(len(summary["secondary_weapon_verification"]["classes"]), 2)
        # Behavior classifier must be binary
        self.assertEqual(len(summary["behavior_detection"]["classes"]), 2)


if __name__ == "__main__":
    unittest.main()
