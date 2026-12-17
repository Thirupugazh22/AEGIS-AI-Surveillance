"""
AEGIS Surveillance - Event-Triggered Behavior-Inference Cascade Controller
============================================================================
Novelty 4: Event-triggered cascade to gate ST-GCN temporal graph inference.

Optimized Design:
- Evaluates lightweight frame-level signals:
    1. Nearby or confirmed weapon detection on person track (immediate priority)
    2. Normalized joint velocity exceeding threshold on recent keypoints
    3. Periodic safety fallback interval (guarantees low-motion or unarmed anomalies are analyzed)
- Enforces an effective cooldown/stride (`min_interval_frames`) so high-motion continuous
  sequences do not trigger repeatedly on every frame.
- Explicitly normalizes keypoint pixel coordinates by frame dimensions (width & height)
  before velocity calculation for scale invariance.
- Maintains strict input shape compatibility with binary ST-GCN (1, 3, 30, 17, 2).
"""

import math
import numpy as np
from typing import Dict, Any, List, Optional, Tuple


class BehaviorCascadeController:
    """
    Decides when to trigger ST-GCN behavior analysis for a given Track ID,
    reducing redundant forward passes while preserving detection sensitivity.
    """

    def __init__(
        self,
        motion_velocity_thresh: float = 0.015,  # Normalized keypoint displacement per frame
        min_interval_frames: int = 12,          # Minimum frames between inferences on same track
        fallback_interval_frames: int = 24,     # Run periodic check even if low motion
        frame_width: float = 848.0,
        frame_height: float = 478.0,
    ):
        self.motion_velocity_thresh = motion_velocity_thresh
        self.min_interval_frames = min_interval_frames
        self.fallback_interval_frames = fallback_interval_frames
        self.frame_width = max(float(frame_width), 1.0)
        self.frame_height = max(float(frame_height), 1.0)

        # State tracking: track_id -> last_executed_frame
        self.last_inference_frame: Dict[int, int] = {}
        # Metrics tracking
        self.total_triggers = 0
        self.motion_triggers = 0
        self.weapon_triggers = 0
        self.fallback_triggers = 0
        self.suppressed_evaluations = 0

    def should_trigger_inference(
        self,
        track_id: int,
        frame_idx: int,
        keypoint_history: List[np.ndarray],
        has_associated_weapon: bool = False,
        force_evaluation: bool = False,
        frame_width: Optional[float] = None,
        frame_height: Optional[float] = None,
    ) -> Tuple[bool, str]:
        """
        Evaluates whether ST-GCN should be invoked for track_id at frame_idx.
        Returns (should_run, trigger_reason).
        """
        # Minimum sequence requirement for ST-GCN: 30 frames
        if len(keypoint_history) < 30:
            return False, "insufficient_pose_history"

        w = float(frame_width) if frame_width else self.frame_width
        h = float(frame_height) if frame_height else self.frame_height

        last_frame = self.last_inference_frame.get(track_id, -999)
        frames_since_last = frame_idx - last_frame

        # Cooldown / Minimum stride gating:
        # Prevents running repeatedly on immediately adjacent frames even under continuous movement
        if frames_since_last < self.min_interval_frames and not force_evaluation and not (has_associated_weapon and frames_since_last >= (self.min_interval_frames // 2)):
            self.suppressed_evaluations += 1
            return False, "cooldown_suppression"

        # 1. Weapon association trigger (High priority)
        if has_associated_weapon:
            self.total_triggers += 1
            self.weapon_triggers += 1
            self.last_inference_frame[track_id] = frame_idx
            return True, "weapon_detected_trigger"

        # 2. Keypoint motion velocity trigger (Scale-normalized keypoint displacement)
        recent_seq = np.array(keypoint_history[-10:])  # Last 10 frames
        if recent_seq.ndim >= 3 and recent_seq.shape[0] >= 2:
            # Measure displacement of key joints: shoulders (5,6), elbows (7,8), wrists (9,10), hips (11,12)
            joint_indices = [5, 6, 7, 8, 9, 10, 11, 12]
            key_joints = recent_seq[:, joint_indices, :2].copy()
            # Normalize by frame dimensions for scale invariance
            key_joints[:, :, 0] /= w
            key_joints[:, :, 1] /= h
            velocities = np.linalg.norm(np.diff(key_joints, axis=0), axis=-1)
            mean_vel = float(np.mean(velocities))

            if mean_vel >= self.motion_velocity_thresh:
                self.total_triggers += 1
                self.motion_triggers += 1
                self.last_inference_frame[track_id] = frame_idx
                return True, f"high_motion_trigger (vel={mean_vel:.4f})"

        # 3. Periodic fallback trigger (Guarantees unarmed / gradual behavior is analyzed)
        if frames_since_last >= self.fallback_interval_frames or force_evaluation:
            self.total_triggers += 1
            self.fallback_triggers += 1
            self.last_inference_frame[track_id] = frame_idx
            return True, "periodic_safety_fallback"

        self.suppressed_evaluations += 1
        return False, "quiescent_activity"

    def get_performance_stats(self) -> Dict[str, Any]:
        """Returns statistics on cascaded vs suppressed ST-GCN inferences."""
        return {
            "total_triggers": self.total_triggers,
            "motion_triggers": self.motion_triggers,
            "weapon_triggers": self.weapon_triggers,
            "fallback_triggers": self.fallback_triggers,
            "suppressed_evaluations": self.suppressed_evaluations,
            "cooldown_suppression_ratio": (
                round(self.suppressed_evaluations / (self.total_triggers + self.suppressed_evaluations), 4)
                if (self.total_triggers + self.suppressed_evaluations) > 0 else 0.0
            )
        }


# Global instance
cascade_controller = BehaviorCascadeController()
