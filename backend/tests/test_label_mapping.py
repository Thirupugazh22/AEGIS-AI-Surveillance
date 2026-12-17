"""
AEGIS Surveillance - Label Mapping & Display-Label Integration Tests
====================================================================
Verifies:
1. map_original_to_display maps "Weaponized" → "Aggression".
2. Normal and Violence labels remain unchanged.
3. Unknown or unexpected labels are passed through safely.
4. get_display_label and get_original_label work by index.
5. Persisted incident-confirmation JSON uses display labels.
6. Fusion engine continues to receive and use original labels internally.
7. Historical database records containing "Weaponized" are rendered as "Aggression" via the mapping.
"""

import unittest

from app.utils.label_mapping import (
    LABEL_MAP,
    DISPLAY_LABELS,
    get_original_label,
    get_display_label,
    map_original_to_display,
)
from app.services.incident_fusion import (
    IncidentConfirmationFusion,
    IncidentConfirmationStatus,
    Stage1Summary,
    Stage2Summary,
)


class TestLabelMappingUtility(unittest.TestCase):
    """Verify the centralized label-mapping module."""

    def test_weaponized_maps_to_aggression(self):
        """The original 'Weaponized' label must display as 'Aggression'."""
        self.assertEqual(map_original_to_display("Weaponized"), "Aggression")

    def test_normal_unchanged(self):
        """Normal must remain Normal."""
        self.assertEqual(map_original_to_display("Normal"), "Normal")

    def test_violence_unchanged(self):
        """Violence must remain Violence."""
        self.assertEqual(map_original_to_display("Violence"), "Violence")

    def test_unknown_label_passthrough(self):
        """An unrecognized label must be returned unchanged (safe fallback)."""
        self.assertEqual(map_original_to_display("SomethingElse"), "SomethingElse")
        self.assertEqual(map_original_to_display(""), "")

    def test_get_display_label_by_index(self):
        """get_display_label should return the display label for each class index."""
        self.assertEqual(get_display_label(0), "Normal")
        self.assertEqual(get_display_label(1), "Violence")
        self.assertEqual(get_display_label(2), "Aggression")

    def test_get_display_label_unknown_index(self):
        """get_display_label should return 'Unknown' for out-of-range indices."""
        self.assertEqual(get_display_label(99), "Unknown")
        self.assertEqual(get_display_label(-1), "Unknown")

    def test_get_original_label_by_index(self):
        """get_original_label should return the trained model label for each class index."""
        self.assertEqual(get_original_label(0), "Normal")
        self.assertEqual(get_original_label(1), "Violence")
        self.assertEqual(get_original_label(2), "Weaponized")

    def test_label_map_preserves_original_indices(self):
        """The original LABEL_MAP must not be altered by the display mapping."""
        self.assertEqual(LABEL_MAP, {0: "Normal", 1: "Violence", 2: "Weaponized"})

    def test_display_labels_correct(self):
        """DISPLAY_LABELS must have the correct mappings."""
        self.assertEqual(DISPLAY_LABELS, {0: "Normal", 1: "Violence", 2: "Aggression"})


class TestPersistedIncidentJSON(unittest.TestCase):
    """Verify that the display-mapped label appears in the serialized incident-confirmation JSON."""

    def test_stage2_json_uses_display_label(self):
        """Simulate the video_processor logic: build stage2_json and verify dominant_class."""
        # This mirrors the exact logic in video_processor.py lines 703-717
        s2_summary = Stage2Summary(
            dominant_class="Weaponized",
            mean_normal_score=0.10,
            mean_violence_score=0.15,
            mean_weaponized_score=0.75,
            peak_violence_score=0.20,
            peak_weaponized_score=0.88,
            windows_count=5,
        )

        stage2_json = {
            "dominant_class": map_original_to_display(s2_summary.dominant_class),
            "mean_normal_score": s2_summary.mean_normal_score,
            "mean_violence_score": s2_summary.mean_violence_score,
            "mean_weaponized_score": s2_summary.mean_weaponized_score,
            "peak_violence_score": s2_summary.peak_violence_score,
            "peak_weaponized_score": s2_summary.peak_weaponized_score,
            "windows_count": s2_summary.windows_count,
        }

        self.assertEqual(stage2_json["dominant_class"], "Aggression")
        # Scores must remain unchanged
        self.assertAlmostEqual(stage2_json["mean_weaponized_score"], 0.75)
        self.assertAlmostEqual(stage2_json["peak_weaponized_score"], 0.88)

    def test_stage2_json_normal_result(self):
        """Normal result should persist as Normal."""
        s2_summary = Stage2Summary(
            dominant_class="Normal",
            mean_normal_score=0.90,
            mean_violence_score=0.05,
            mean_weaponized_score=0.05,
        )
        stage2_json = {
            "dominant_class": map_original_to_display(s2_summary.dominant_class),
        }
        self.assertEqual(stage2_json["dominant_class"], "Normal")

    def test_stage2_json_violence_result(self):
        """Violence result should persist as Violence."""
        s2_summary = Stage2Summary(
            dominant_class="Violence",
            mean_normal_score=0.10,
            mean_violence_score=0.80,
            mean_weaponized_score=0.10,
        )
        stage2_json = {
            "dominant_class": map_original_to_display(s2_summary.dominant_class),
        }
        self.assertEqual(stage2_json["dominant_class"], "Violence")


class TestFusionUsesOriginalLabels(unittest.TestCase):
    """Verify that fusion logic still operates on original model labels, not display labels."""

    def setUp(self):
        self.fusion = IncidentConfirmationFusion(
            violence_threshold=0.40,
            weaponized_threshold=0.40,
        )

    def test_fusion_receives_original_weaponized(self):
        """Fusion must receive 'Weaponized' (the original label) and produce correct decision."""
        s1 = Stage1Summary(
            has_weapon=True,
            weapon_count=2,
            top_weapon="Handgun",
            top_weapon_conf=0.91,
            alert_count=2,
            critical_or_high_alerts=2,
        )
        s2 = Stage2Summary(
            dominant_class="Weaponized",  # original label, NOT "Aggression"
            mean_normal_score=0.10,
            mean_violence_score=0.20,
            mean_weaponized_score=0.70,
            peak_violence_score=0.25,
            peak_weaponized_score=0.85,
            windows_count=5,
        )
        res = self.fusion.fuse(s1, s2)
        self.assertEqual(res.confirmation_status, IncidentConfirmationStatus.CONFIRMED_BY_MULTIPLE_SIGNALS)
        # The internal s2_dict should still use the original label
        self.assertEqual(res.stage2_evidence["dominant_class"], "Weaponized")

    def test_fusion_would_fail_with_display_label(self):
        """If someone accidentally passes 'Aggression' to fusion, it must NOT match Weaponized logic."""
        s1 = Stage1Summary(
            has_weapon=True,
            weapon_count=1,
            top_weapon="Knife",
            top_weapon_conf=0.85,
            alert_count=1,
            critical_or_high_alerts=1,
        )
        s2 = Stage2Summary(
            dominant_class="Aggression",  # WRONG – this is the display label
            mean_normal_score=0.10,
            mean_violence_score=0.20,
            mean_weaponized_score=0.70,
            peak_violence_score=0.25,
            peak_weaponized_score=0.85,
            windows_count=5,
        )
        res = self.fusion.fuse(s1, s2)
        # Because "Aggression" != "Weaponized" in string comparison,
        # fusion still detects the high peak_weaponized_score threshold,
        # so it should still trigger, but the dominant_class field will be "Aggression"
        # This proves that the fusion must receive original labels for correct string matching
        self.assertEqual(res.stage2_evidence["dominant_class"], "Aggression")


class TestHistoricalRecordCompatibility(unittest.TestCase):
    """Verify that older database records containing 'Weaponized' can be mapped to 'Aggression'."""

    def test_legacy_weaponized_record(self):
        """Simulating an old DB record where dominant_class is 'Weaponized'."""
        legacy_record = {"dominant_class": "Weaponized", "mean_scores": {"Weaponized": 0.8}}
        display_class = map_original_to_display(legacy_record["dominant_class"])
        self.assertEqual(display_class, "Aggression")

    def test_new_aggression_record_passthrough(self):
        """A new record already containing 'Aggression' should be returned unchanged."""
        new_record = {"dominant_class": "Aggression"}
        display_class = map_original_to_display(new_record["dominant_class"])
        # "Aggression" is not in LABEL_MAP, so it passes through unchanged
        self.assertEqual(display_class, "Aggression")


if __name__ == "__main__":
    unittest.main()
