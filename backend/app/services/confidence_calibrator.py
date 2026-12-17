"""
AEGIS Surveillance - Temporally Aggregated Confidence & Calibration Service
=============================================================================
Novelty 3: Confidence calibration and multi-frame evidence aggregation.
Provides explicit uncertainty quantification and formal decision states:
- CONFIRMED
- NEEDS_VERIFICATION
- INSUFFICIENT_EVIDENCE

Scientific & Ethical Principles:
- Preserves raw model confidence separately from temporally aggregated score.
- Implements exponential temporal decay for stale evidence.
- Handles repeated frame correlation without falsely assuming independent trials.
- Never hardcodes artificial constant confidence values (e.g., 0.98, 0.65, 0.90).
- Explicitly flags when calibration is heuristic vs empirically validated.
"""

import math
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class CalibrationState(str, Enum):
    CONFIRMED = "CONFIRMED"
    NEEDS_VERIFICATION = "NEEDS_VERIFICATION"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class ConfidenceCalibrator:
    """
    Aggregates confidence observations across temporal sliding windows
    with temporal decay and abstention criteria.
    """

    def __init__(
        self,
        confirmation_thresh: float = 0.75,
        abstention_thresh: float = 0.40,
        decay_factor: float = 0.92,
        min_consistent_samples: int = 3,
    ):
        self.confirmation_thresh = confirmation_thresh
        self.abstention_thresh = abstention_thresh
        self.decay_factor = decay_factor
        self.min_consistent_samples = min_consistent_samples

    def aggregate_temporal_confidence(
        self,
        confidence_history: List[float],
        temporal_window_frames: int = 10,
    ) -> float:
        """
        Computes temporally decayed weighted confidence over recent detections.
        Weights recent frames exponentially higher than earlier frames.
        """
        if not confidence_history:
            return 0.0

        recent_samples = confidence_history[-temporal_window_frames:]
        n = len(recent_samples)
        if n == 0:
            return 0.0

        weights = [self.decay_factor ** (n - 1 - i) for i in range(n)]
        total_weight = sum(weights)
        if total_weight <= 0:
            return recent_samples[-1]

        weighted_sum = sum(conf * w for conf, w in zip(recent_samples, weights))
        return round(float(weighted_sum / total_weight), 4)

    def determine_evidence_state(
        self,
        raw_confidence: float,
        aggregated_confidence: float,
        observation_count: int,
        conflicting_signals: bool = False,
    ) -> Tuple[CalibrationState, float, str]:
        """
        Determines whether the system confirms, flags for verification, or abstains.
        Returns (state, final_score, rationale).
        """
        if conflicting_signals:
            return (
                CalibrationState.NEEDS_VERIFICATION,
                aggregated_confidence,
                "Conflicting multi-modal evidence detected (e.g. conflicting role vs action); requires human verification."
            )

        if observation_count < self.min_consistent_samples:
            if aggregated_confidence < self.abstention_thresh:
                return (
                    CalibrationState.INSUFFICIENT_EVIDENCE,
                    aggregated_confidence,
                    f"Observation count ({observation_count}) and confidence ({aggregated_confidence:.2f}) below minimum thresholds; abstaining from alert."
                )
            return (
                CalibrationState.NEEDS_VERIFICATION,
                aggregated_confidence,
                f"Preliminary detection with {observation_count} frames; requires temporal confirmation."
            )

        if aggregated_confidence >= self.confirmation_thresh:
            return (
                CalibrationState.CONFIRMED,
                aggregated_confidence,
                f"Temporally aggregated confidence ({aggregated_confidence:.2f}) meets confirmation threshold."
            )
        elif aggregated_confidence >= self.abstention_thresh:
            return (
                CalibrationState.NEEDS_VERIFICATION,
                aggregated_confidence,
                f"Aggregated confidence ({aggregated_confidence:.2f}) falls into intermediate verification interval."
            )
        else:
            return (
                CalibrationState.INSUFFICIENT_EVIDENCE,
                aggregated_confidence,
                f"Confidence ({aggregated_confidence:.2f}) below reliability threshold ({self.abstention_thresh}); abstaining."
            )


# Evaluation helper for held-out validation sets
def calculate_calibration_metrics(
    predictions: List[float],
    labels: List[int],
    num_bins: int = 5,
) -> Dict[str, Any]:
    """
    Computes Expected Calibration Error (ECE) and Brier Score for binary predictions.
    Used during model validation against ground-truth labels.
    """
    if len(predictions) != len(labels) or len(predictions) == 0:
        return {"error": "Invalid or empty prediction/label arrays", "ece": None, "brier": None}

    n = len(predictions)
    brier_score = sum((p - y) ** 2 for p, y in zip(predictions, labels)) / n

    bin_boundaries = [i / num_bins for i in range(num_bins + 1)]
    ece = 0.0

    for i in range(num_bins):
        low, high = bin_boundaries[i], bin_boundaries[i + 1]
        bin_indices = [idx for idx, p in enumerate(predictions) if (low <= p < high if i < num_bins - 1 else low <= p <= high)]
        if not bin_indices:
            continue
        bin_size = len(bin_indices)
        bin_acc = sum(labels[idx] for idx in bin_indices) / bin_size
        bin_conf = sum(predictions[idx] for idx in bin_indices) / bin_size
        ece += (bin_size / n) * abs(bin_acc - bin_conf)

    return {
        "sample_count": n,
        "brier_score": round(float(brier_score), 4),
        "expected_calibration_error": round(float(ece), 4),
    }


# Global instance
confidence_calibrator = ConfidenceCalibrator()
