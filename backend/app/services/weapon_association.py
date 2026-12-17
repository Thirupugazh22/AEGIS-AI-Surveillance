"""
AEGIS Surveillance - Pose-Anchored Weapon-to-Person Association Engine
========================================================================
Novelty 2: Spatial-temporal weapon association using COCO wrist keypoints,
bounding box geometry, and multi-frame temporal persistence filters.

Key Features:
- Prioritizes wrist keypoint proximity (COCO joints 9 [L-Wrist] and 10 [R-Wrist]).
- Normalizes distances by individual torso / body height scale.
- Returns explicit unassociated state when weapon is distant or ambiguous.
- Applies K-of-N temporal persistence filter to suppress single-frame glitches.
- Tracks stable Track IDs and expires stale associations.
"""

import math
from typing import Dict, Any, List, Optional, Tuple


class WeaponAssociationTracker:
    """
    Maintains temporal weapon association histories across video frames.
    Suppresses transient false alarms via K-of-N temporal confirmation window.
    """

    def __init__(
        self,
        wrist_dist_thresh: float = 0.35,      # Max normalized distance from hand to weapon center
        box_overlap_margin: float = 0.20,     # Bounding box expansion ratio
        min_temporal_hits: int = 3,           # Minimum appearances within window
        temporal_window_size: int = 8,        # Sliding window length
        stale_expiry_frames: int = 20,        # Clean up stale track histories
    ):
        self.wrist_dist_thresh = wrist_dist_thresh
        self.box_overlap_margin = box_overlap_margin
        self.min_temporal_hits = min_temporal_hits
        self.temporal_window_size = temporal_window_size
        self.stale_expiry_frames = stale_expiry_frames

        # Structure: track_id -> list of bool (True = weapon detected on person)
        self.person_weapon_history: Dict[int, List[Dict[str, Any]]] = {}
        self.unassociated_weapons_history: List[Dict[str, Any]] = []
        self.last_seen_frame: Dict[int, int] = {}

    def associate_frame(
        self,
        frame_idx: int,
        weapons: List[Dict[str, Any]],
        tracked_persons: List[Dict[str, Any]],
        track_keypoints: Dict[int, Any],
    ) -> List[Dict[str, Any]]:
        """
        Matches weapons in the current frame to tracked persons using wrist keypoints & box geometry.
        Returns enriched weapon records with 'assoc_track_id', 'association_type', and 'is_temporally_confirmed'.
        """
        # Cleanup stale tracks
        for tid in list(self.last_seen_frame.keys()):
            if frame_idx - self.last_seen_frame[tid] > self.stale_expiry_frames:
                self.person_weapon_history.pop(tid, None)
                self.last_seen_frame.pop(tid, None)

        associated_results = []
        used_persons = set()

        for w in weapons:
            wbox = w["box"]
            w_center = [(wbox[0] + wbox[2]) / 2.0, (wbox[1] + wbox[3]) / 2.0]
            w_label = w.get("label", "Weapon")
            w_conf = w.get("confidence", w.get("conf", 0.0))

            best_tid = None
            best_match_type = "unassociated"
            min_score = float("inf")

            for p in tracked_persons:
                tid = p["track_id"]
                self.last_seen_frame[tid] = frame_idx
                pbox = p["box"]

                p_width = max(pbox[2] - pbox[0], 1.0)
                p_height = max(pbox[3] - pbox[1], 1.0)
                body_scale = max(p_height, p_width)

                # Check wrist proximity if pose keypoints exist for this person
                kpts = track_keypoints.get(tid)
                wrist_dist = None

                if kpts is not None and len(kpts) >= 17:
                    # COCO Keypoints: 9: L-Wrist, 10: R-Wrist (shape 17x3 or 17x2)
                    valid_wrists = []
                    for wrist_idx in [9, 10]:
                        if kpts.shape[1] >= 3:
                            if kpts[wrist_idx, 2] > 0.20:
                                valid_wrists.append(kpts[wrist_idx, :2])
                        else:
                            valid_wrists.append(kpts[wrist_idx, :2])

                    for wrist_pt in valid_wrists:
                        d = math.hypot(w_center[0] - wrist_pt[0], w_center[1] - wrist_pt[1]) / body_scale
                        if wrist_dist is None or d < wrist_dist:
                            wrist_dist = d

                # 1. Pose wrist match condition
                if wrist_dist is not None and wrist_dist <= self.wrist_dist_thresh:
                    if wrist_dist < min_score:
                        min_score = wrist_dist
                        best_tid = tid
                        best_match_type = "pose_wrist"
                    continue

                # 2. Geometric bounding box fallback (within expanded margins)
                margin_x = p_width * self.box_overlap_margin
                margin_y = p_height * self.box_overlap_margin

                if (pbox[0] - margin_x <= w_center[0] <= pbox[2] + margin_x) and \
                   (pbox[1] - margin_y <= w_center[1] <= pbox[3] + margin_y):
                    p_center = [(pbox[0] + pbox[2]) / 2.0, (pbox[1] + pbox[3]) / 2.0]
                    box_dist = math.hypot(w_center[0] - p_center[0], w_center[1] - p_center[1]) / body_scale
                    if best_match_type != "pose_wrist" and box_dist < min_score:
                        min_score = box_dist
                        best_tid = tid
                        best_match_type = "bounding_box"

            # Update temporal history for the associated person (or unassociated pool)
            is_confirmed = False
            hit_count = 1

            if best_tid is not None:
                used_persons.add(best_tid)
                if best_tid not in self.person_weapon_history:
                    self.person_weapon_history[best_tid] = []

                self.person_weapon_history[best_tid].append({
                    "frame": frame_idx,
                    "weapon": w_label,
                    "conf": w_conf,
                    "match_type": best_match_type,
                })

                if len(self.person_weapon_history[best_tid]) > self.temporal_window_size:
                    self.person_weapon_history[best_tid].pop(0)

                hit_count = len(self.person_weapon_history[best_tid])
                is_confirmed = hit_count >= self.min_temporal_hits
            else:
                self.unassociated_weapons_history.append({
                    "frame": frame_idx,
                    "weapon": w_label,
                    "conf": w_conf,
                    "box": wbox,
                })
                if len(self.unassociated_weapons_history) > self.temporal_window_size * 2:
                    self.unassociated_weapons_history.pop(0)

            associated_results.append({
                **w,
                "assoc_track_id": best_tid,
                "association_type": best_match_type,
                "is_temporally_confirmed": is_confirmed,
                "temporal_hit_count": hit_count,
            })

        return associated_results

    def get_track_weapon_persistence(self, track_id: int) -> Tuple[bool, int, Optional[str], float]:
        """Returns (is_confirmed, hit_count, weapon_class, avg_conf) for a given Track ID."""
        history = self.person_weapon_history.get(track_id, [])
        if not history:
            return False, 0, None, 0.0

        hit_count = len(history)
        is_confirmed = hit_count >= self.min_temporal_hits
        latest = history[-1]
        avg_conf = sum(h["conf"] for h in history) / hit_count
        return is_confirmed, hit_count, latest["weapon"], avg_conf


# Global instance
weapon_association_tracker = WeaponAssociationTracker()
