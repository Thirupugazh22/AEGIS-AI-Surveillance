"""
Kinematic Refinement Engine for Abnormal Behavior Subtype Classification
==========================================================================
Novelty 5: Post-hoc kinematic refinement of binary ST-GCN predictions
with structured, per-alert evidence audit records.

17 COCO Keypoint Index Mapping:
  0: Nose, 1: L-Eye, 2: R-Eye, 3: L-Ear, 4: R-Ear
  5: L-Shoulder, 6: R-Shoulder
  7: L-Elbow, 8: R-Elbow
  9: L-Wrist, 10: R-Wrist
  11: L-Hip, 12: R-Hip
  13: L-Knee, 14: R-Knee
  15: L-Ankle, 16: R-Ankle
"""

import numpy as np
import math
from typing import Dict, Any, List, Tuple


class KinematicRefinementEngine:
    """
    Analyzes normalized keypoint sequences over a temporal window
    to categorize ST-GCN Class 1 (Abnormal) outputs into:
      - 'Falling'
      - 'Staggering'
      - 'Aggressive Behaviour'
      - 'Unknown Abnormal Behaviour' (fallback when evidence is inadequate or ambiguous)
    Produces an exhaustive, audit-ready evidence record for each inference.
    """

    def __init__(
        self,
        fall_drop_threshold: float = 0.25,        # Vertical drop fraction of body height
        fall_angle_threshold: float = 50.0,       # Torso angle relative to vertical (degrees)
        stagger_sway_threshold: float = 0.08,     # Lateral shoulder/hip sway variance
        stagger_sway_flips: int = 3,              # Min direction changes for sway oscillation
        aggressive_wrist_vel_thresh: float = 0.12, # Wrist displacement per frame (norm units)
        min_subtype_score_thresh: float = 0.60,   # Score required to assign concrete subtype
    ):
        self.fall_drop_threshold = fall_drop_threshold
        self.fall_angle_threshold = fall_angle_threshold
        self.stagger_sway_threshold = stagger_sway_threshold
        self.stagger_sway_flips = stagger_sway_flips
        self.aggressive_wrist_vel_thresh = aggressive_wrist_vel_thresh
        self.min_subtype_score_thresh = min_subtype_score_thresh

    def analyze(self, keypoint_sequence: np.ndarray) -> Dict[str, Any]:
        """
        Input: keypoint_sequence of shape (T, 17, 3) or (T, 17, 2)
               T: number of frames (e.g., 30)
               17: COCO joints
               3 or 2: normalized (x, y, confidence) or (x, y)
        Returns:
            Dict with 'subtype', 'confidence', and full 'evidence' audit trail.
        """
        T, V, C = keypoint_sequence.shape
        if T < 5:
            return {
                "subtype": "Unknown Abnormal Behaviour",
                "confidence": 0.50,
                "evidence": {
                    "reason": "Sequence too short for kinematic evaluation",
                    "sequence_length": T,
                    "measurements": {},
                    "rules_triggered": [],
                }
            }

        coords = keypoint_sequence[:, :, :2]  # (T, 17, 2)
        conf = keypoint_sequence[:, :, 2] if C >= 3 else np.ones((T, 17))  # (T, 17)

        # 1. Compute Body Center / Scale Normalization Factor
        head_y = np.nanmean(coords[:, [0, 1, 2], 1], axis=1)  # (T,)
        ankle_y = np.nanmean(coords[:, [15, 16], 1], axis=1) # (T,)
        body_heights = np.abs(ankle_y - head_y)
        avg_body_height = np.nanmean(body_heights) if len(body_heights) > 0 and not np.isnan(np.nanmean(body_heights)) else 1.0
        avg_body_height = max(avg_body_height, 0.001)

        rules_triggered: List[str] = []

        # ---------------------------------------------------------------------
        # EVALUATE FALLING KINEMATICS
        # ---------------------------------------------------------------------
        hip_y = np.nanmean(coords[:, [11, 12], 1], axis=1)  # (T,)
        initial_hip_y = np.nanmean(hip_y[:5])
        final_hip_y = np.nanmean(hip_y[-5:])
        hip_drop = (final_hip_y - initial_hip_y) / avg_body_height  # Positive = downwards in image coords

        shoulder_center = np.mean(coords[:, [5, 6], :], axis=1)  # (T, 2)
        hip_center = np.mean(coords[:, [11, 12], :], axis=1)      # (T, 2)
        dx = shoulder_center[:, 0] - hip_center[:, 0]
        dy = shoulder_center[:, 1] - hip_center[:, 1]
        
        torso_angles = np.degrees(np.abs(np.arctan2(dx, -dy)))  # (T,)
        max_torso_angle = np.nanmax(torso_angles)
        final_torso_angle = np.nanmean(torso_angles[-5:])

        fall_score = 0.0
        if hip_drop > self.fall_drop_threshold:
            fall_score += 0.50
            rules_triggered.append(f"hip_drop_exceeded ({hip_drop:.3f} > {self.fall_drop_threshold})")
        if max_torso_angle > self.fall_angle_threshold:
            fall_score += 0.40
            rules_triggered.append(f"max_torso_angle_exceeded ({max_torso_angle:.1f}deg > {self.fall_angle_threshold}deg)")
        if final_torso_angle > self.fall_angle_threshold:
            fall_score += 0.10
            rules_triggered.append(f"final_torso_angle_exceeded ({final_torso_angle:.1f}deg)")

        # ---------------------------------------------------------------------
        # EVALUATE STAGGERING KINEMATICS
        # ---------------------------------------------------------------------
        shoulder_x = shoulder_center[:, 0]
        shoulder_x_detrend = shoulder_x - np.polyval(np.polyfit(np.arange(T), shoulder_x, 1), np.arange(T))
        sway_std = np.std(shoulder_x_detrend) / avg_body_height

        diff_x = np.diff(shoulder_x)
        sign_flips = np.diff(np.sign(diff_x))
        num_flips = int(np.sum(np.abs(sign_flips) > 0))

        stagger_score = 0.0
        if sway_std > self.stagger_sway_threshold:
            stagger_score += 0.55
            rules_triggered.append(f"sway_std_exceeded ({sway_std:.3f} > {self.stagger_sway_threshold})")
        if num_flips >= self.stagger_sway_flips:
            stagger_score += 0.45
            rules_triggered.append(f"sway_flips_exceeded ({num_flips} >= {self.stagger_sway_flips})")

        # ---------------------------------------------------------------------
        # EVALUATE AGGRESSIVE BEHAVIOUR KINEMATICS
        # ---------------------------------------------------------------------
        l_wrist = coords[:, 9, :]   # (T, 2)
        r_wrist = coords[:, 10, :]  # (T, 2)
        
        l_wrist_vel = np.sqrt(np.sum(np.diff(l_wrist, axis=0)**2, axis=1)) / avg_body_height
        r_wrist_vel = np.sqrt(np.sum(np.diff(r_wrist, axis=0)**2, axis=1)) / avg_body_height
        max_wrist_vel = max(np.nanmax(l_wrist_vel), np.nanmax(r_wrist_vel)) if len(l_wrist_vel) > 0 else 0.0
        avg_wrist_vel = (np.nanmean(l_wrist_vel) + np.nanmean(r_wrist_vel)) / 2.0 if len(l_wrist_vel) > 0 else 0.0

        aggressive_score = 0.0
        if max_wrist_vel > self.aggressive_wrist_vel_thresh * 1.5:
            aggressive_score += 0.50
            rules_triggered.append(f"max_wrist_velocity_exceeded ({max_wrist_vel:.3f})")
        if avg_wrist_vel > self.aggressive_wrist_vel_thresh:
            aggressive_score += 0.50
            rules_triggered.append(f"avg_wrist_velocity_exceeded ({avg_wrist_vel:.3f})")

        # ---------------------------------------------------------------------
        # SUBTYPE DECISION ENGINE WITH THRESHOLDS & EVIDENCE
        # ---------------------------------------------------------------------
        candidates = [
            ("Falling", fall_score),
            ("Staggering", stagger_score),
            ("Aggressive Behaviour", aggressive_score),
        ]
        candidates.sort(key=lambda x: x[1], reverse=True)
        top_name, top_score = candidates[0]

        if top_score >= self.min_subtype_score_thresh:
            final_subtype = top_name
            # Dynamic continuous score computation without artificial clamping constants
            final_conf = round(float(top_score), 4)
        else:
            final_subtype = "Unknown Abnormal Behaviour"
            # Explicitly reports top score as uncertain rather than hardcoding 0.65
            final_conf = round(float(max(top_score, 0.50)), 4)
            rules_triggered.append(f"subtype_threshold_unmet (top_score={top_score:.2f} < {self.min_subtype_score_thresh})")

        return {
            "subtype": final_subtype,
            "confidence": final_conf,
            "evidence": {
                "decision_subtype": final_subtype,
                "confidence_score": final_conf,
                "temporal_frames_analyzed": T,
                "rules_triggered": rules_triggered,
                "measurements": {
                    "hip_drop": round(float(hip_drop), 4),
                    "max_torso_angle_deg": round(float(max_torso_angle), 2),
                    "final_torso_angle_deg": round(float(final_torso_angle), 2),
                    "sway_std": round(float(sway_std), 4),
                    "sway_flips": num_flips,
                    "max_wrist_velocity": round(float(max_wrist_vel), 4),
                    "avg_wrist_velocity": round(float(avg_wrist_vel), 4),
                },
                "scores": {
                    "fall_score": round(float(fall_score), 4),
                    "stagger_score": round(float(stagger_score), 4),
                    "aggressive_score": round(float(aggressive_score), 4),
                }
            }
        }


# Singleton instance
kinematic_engine = KinematicRefinementEngine()
