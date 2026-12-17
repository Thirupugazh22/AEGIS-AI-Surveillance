"""
AEGIS Surveillance - Video Processing Pipeline (Phase 4 Optimized)
===================================================================
Frame-by-frame video processor executing:
  1. Role YOLO Detection (Whole-person bounding boxes)
  2. Weapon YOLO Detection & Person-Weapon Spatial Association
  3. Pose Estimator (17 COCO keypoints per person)
  4. Multi-Person IoU Tracking & Track ID Association
  5. 30-Frame Temporal Skeleton Buffering per Track ID
  6. ST-GCN Inference (Normal vs Abnormal)
  7. Kinematic Refinement Engine (Falling / Staggering / Aggressive / Unknown)
  8. Context Fusion & Threat Alert Generation
  9. Annotated OpenCV Video Generation (MP4 / WebM)
 10. Database Session & Event Persistence
"""

import cv2
import math
import numpy as np
import torch
import torch.nn.functional as F
import uuid
import os
import json
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
from sqlalchemy.orm import Session

from app.core.config import settings
from app.services.model_manager import model_manager
from app.services.kinematic_refinement import kinematic_engine
from app.services.alert_fusion import alert_fusion_engine, AlertEvidenceInput
from app.services.weapon_association import WeaponAssociationTracker
from app.services.confidence_calibrator import confidence_calibrator
from app.services.cascade_controller import BehaviorCascadeController
from app.services.incident_classifier import second_stage_classifier
from app.services.incident_fusion import incident_confirmation_fusion, Stage1Summary, Stage2Summary
from app.utils.label_mapping import map_original_to_display
from app.models.session import AnalysisSession, TrackedPerson, WeaponEvent, BehaviorEvent, Alert


class PersonTracker:
    """Multi-Person IoU + Center Distance Tracker across video frames."""

    def __init__(self, iou_thresh: float = 0.25, max_age: int = 30):
        self.iou_thresh = iou_thresh
        self.max_age = max_age
        self.next_id = 1
        self.tracks: Dict[int, Dict[str, Any]] = {}

    def update(self, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        detections: List of dicts with 'box' [x1, y1, x2, y2], 'role', 'role_conf'
        Returns updated detections with assigned 'track_id'
        """
        for tid in list(self.tracks.keys()):
            self.tracks[tid]["age"] += 1
            if self.tracks[tid]["age"] > self.max_age:
                del self.tracks[tid]

        updated_results = []
        unmatched_dets = list(range(len(detections)))

        if len(self.tracks) > 0 and len(detections) > 0:
            track_ids = list(self.tracks.keys())
            iou_matrix = np.zeros((len(track_ids), len(detections)))

            for i, tid in enumerate(track_ids):
                tbox = self.tracks[tid]["box"]
                for j, det in enumerate(detections):
                    iou_matrix[i, j] = self._compute_iou(tbox, det["box"])

            matched_t_indices = set()
            matched_d_indices = set()

            while True:
                if iou_matrix.size == 0:
                    break
                max_iou = np.max(iou_matrix)
                if max_iou < self.iou_thresh:
                    break
                i, j = np.unravel_index(np.argmax(iou_matrix), iou_matrix.shape)
                if i in matched_t_indices or j in matched_d_indices:
                    iou_matrix[i, j] = -1.0
                    continue

                tid = track_ids[i]
                det = detections[j]
                self.tracks[tid]["box"] = det["box"]
                self.tracks[tid]["role"] = det["role"]
                self.tracks[tid]["role_conf"] = det["role_conf"]
                self.tracks[tid]["age"] = 0

                det["track_id"] = tid
                updated_results.append(det)

                matched_t_indices.add(i)
                matched_d_indices.add(j)
                iou_matrix[i, :] = -1.0
                iou_matrix[:, j] = -1.0

            unmatched_dets = [j for j in range(len(detections)) if j not in matched_d_indices]

        for j in unmatched_dets:
            det = detections[j]
            tid = self.next_id
            self.next_id += 1
            self.tracks[tid] = {
                "box": det["box"],
                "role": det["role"],
                "role_conf": det["role_conf"],
                "age": 0,
            }
            det["track_id"] = tid
            updated_results.append(det)

        return updated_results

    def _compute_iou(self, boxA: List[float], boxB: List[float]) -> float:
        xA = max(boxA[0], boxB[0])
        yA = max(boxA[1], boxB[1])
        xB = min(boxA[2], boxB[2])
        yB = min(boxA[3], boxB[3])

        interArea = max(0, xB - xA) * max(0, yB - yA)
        boxAArea = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
        boxBArea = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])

        denom = float(boxAArea + boxBArea - interArea)
        return interArea / denom if denom > 0 else 0.0


def associate_weapon_to_person(weapon_box: List[float], tracked_persons: List[Dict[str, Any]]) -> Optional[int]:
    """
    Finds which person box contains or is closest to the weapon box.
    Returns associated person's track_id or None.
    """
    wx1, wy1, wx2, wy2 = weapon_box
    w_center = [(wx1 + wx2) / 2.0, (wy1 + wy2) / 2.0]

    best_tid = None
    min_dist = float("inf")

    for p in tracked_persons:
        px1, py1, px2, py2 = p["box"]
        # Expand person box slightly to capture held weapons
        margin_x = (px2 - px1) * 0.2
        margin_y = (py2 - py1) * 0.2

        if (px1 - margin_x) <= w_center[0] <= (px2 + margin_x) and (py1 - margin_y) <= w_center[1] <= (py2 + margin_y):
            p_center = [(px1 + px2) / 2.0, (py1 + py2) / 2.0]
            dist = math.hypot(w_center[0] - p_center[0], w_center[1] - p_center[1])
            if dist < min_dist:
                min_dist = dist
                best_tid = p["track_id"]

    return best_tid


def process_cctv_video(session_id: str, video_path: str, output_dir: str, db: Session):
    """Full multi-person frame-by-frame video processing pipeline."""
    session = db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()
    if not session:
        return

    session.status = "PROCESSING"
    session.progress = 5
    session.stage = "Initializing Models"
    db.commit()

    role_model = model_manager.get_role_model()
    primary_weapon_model = model_manager.get_primary_weapon_model()
    stgcn_model = model_manager.get_stgcn_model()
    pose_model = model_manager.get_pose_model()
    device = model_manager.device

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        session.status = "FAILED"
        session.stage = "Failed to open video file"
        db.commit()
        return

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1

    session.resolution = f"{width}x{height}"
    session.fps = round(fps, 2)
    session.total_frames = total_frames
    session.duration_seconds = round(total_frames / fps, 2)
    session.stage = "Processing Frames"
    db.commit()

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    output_filename = f"{session_id}_processed.mp4"
    output_path = os.path.join(output_dir, output_filename)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out_writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    if not out_writer.isOpened():
        cap.release()
        session.status = "FAILED"
        session.stage = "Error: Could not initialize processed video writer"
        db.commit()
        return

    tracker = PersonTracker(iou_thresh=0.25)
    weapon_assoc_tracker = WeaponAssociationTracker(
        wrist_dist_thresh=0.35,
        box_overlap_margin=0.20,
        min_temporal_hits=2,
        temporal_window_size=8,
    )
    cascade_ctrl = BehaviorCascadeController(
        motion_velocity_thresh=getattr(settings, "CASCADE_MOTION_VELOCITY_THRESH", 0.015),
        min_interval_frames=getattr(settings, "CASCADE_MIN_INTERVAL_FRAMES", 12),
        fallback_interval_frames=getattr(settings, "CASCADE_FALLBACK_INTERVAL_FRAMES", 24),
        frame_width=float(width),
        frame_height=float(height),
    )
    track_keypoints_history: Dict[int, List[np.ndarray]] = {}
    track_role_stats: Dict[int, Dict[str, Any]] = {}
    track_behavior_stats: Dict[int, Dict[str, Any]] = {}
    track_weapon_stats: Dict[int, Dict[str, Any]] = {}
    track_confidence_history: Dict[int, List[float]] = {}

    weapon_event_count = 0
    behavior_event_count = 0
    frame_idx = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame_idx += 1
            timestamp_sec = frame_idx / fps
            mins = int(timestamp_sec // 60)
            secs = int(timestamp_sec % 60)
            timestamp_str = f"{mins:02d}:{secs:02d}"

            # 1. Role YOLO Detection
            role_results = role_model.predict(source=frame, conf=0.35, verbose=False)[0]
            person_dets = []

            if role_results.boxes is not None:
                for box in role_results.boxes:
                    cls_id = int(box.cls[0].item())
                    conf = float(box.conf[0].item())
                    xyxy = box.xyxy[0].tolist()
                    label = role_results.names.get(cls_id, "Civilian")

                    person_dets.append({
                        "box": [round(c, 2) for c in xyxy],
                        "role": label,
                        "role_conf": conf,
                    })

            tracked_persons = tracker.update(person_dets)

            # 2. Pose Keypoint Extraction
            pose_results = pose_model.predict(source=frame, conf=0.30, verbose=False)[0]
            frame_keypoints = []

            if pose_results.keypoints is not None and len(pose_results.keypoints) > 0:
                for kpt_tensor in pose_results.keypoints.data:
                    kpts = kpt_tensor.cpu().numpy()
                    frame_keypoints.append(kpts)

            for p in tracked_persons:
                tid = p["track_id"]
                pbox = p["box"]
                best_kpts = None
                min_dist = float("inf")
                p_center = [(pbox[0] + pbox[2]) / 2.0, (pbox[1] + pbox[3]) / 2.0]

                for kpts in frame_keypoints:
                    valid_kpts = kpts[kpts[:, 2] > 0.2]
                    if len(valid_kpts) > 0:
                        k_center = [np.mean(valid_kpts[:, 0]), np.mean(valid_kpts[:, 1])]
                        dist = math.hypot(p_center[0] - k_center[0], p_center[1] - k_center[1])
                        if dist < min_dist:
                            min_dist = dist
                            best_kpts = kpts

                if best_kpts is None:
                    best_kpts = np.zeros((17, 3))

                if tid not in track_keypoints_history:
                    track_keypoints_history[tid] = []
                track_keypoints_history[tid].append(best_kpts)

                if len(track_keypoints_history[tid]) > 30:
                    track_keypoints_history[tid].pop(0)

                if tid not in track_role_stats or p["role_conf"] > track_role_stats[tid]["conf"]:
                    track_role_stats[tid] = {"role": p["role"], "conf": p["role_conf"]}

            # 3. Weapon YOLO Detection & Pose-Anchored Temporal Association (Novelty 2)
            confirmation_thresh = getattr(settings, "WEAPON_CONFIRMATION_THRESHOLD", 0.70)
            primary_result = primary_weapon_model.predict(
                source=frame, conf=0.30, device=str(device), verbose=False
            )[0]
            frame_raw_weapons = []
            if primary_result.boxes is not None:
                for box in primary_result.boxes:
                    conf_val = float(box.conf[0].item())
                    if conf_val >= confirmation_thresh:
                        class_id = int(box.cls[0].item())
                        frame_raw_weapons.append({
                            "confidence": conf_val,
                            "box": box.xyxy[0].tolist(),
                            "label": primary_result.names[class_id],
                        })

            # Pose-anchored association with temporal tracking
            track_latest_kpts = {
                p["track_id"]: (track_keypoints_history[p["track_id"]][-1] if track_keypoints_history.get(p["track_id"]) else None)
                for p in tracked_persons
            }
            associated_weapons = weapon_assoc_tracker.associate_frame(
                frame_idx=frame_idx,
                weapons=frame_raw_weapons,
                tracked_persons=tracked_persons,
                track_keypoints=track_latest_kpts,
            )

            frame_weapons = []
            for w in associated_weapons:
                xyxy = w["box"]
                w_label = w["label"]
                conf = w["confidence"]
                assoc_tid = w["assoc_track_id"]
                is_confirmed = w["is_temporally_confirmed"]

                frame_weapons.append({
                    "box": [round(c, 2) for c in xyxy],
                    "label": w_label,
                    "conf": conf,
                    "assoc_track_id": assoc_tid,
                    "source": "primary",
                    "association_type": w.get("association_type", "unassociated"),
                    "is_temporally_confirmed": is_confirmed,
                })

                if assoc_tid is not None:
                    current = track_weapon_stats.get(assoc_tid)
                    if current is None or current.get("source") != "primary" or conf > current["conf"]:
                        track_weapon_stats[assoc_tid] = {
                            "weapon": w_label,
                            "conf": conf,
                            "source": "primary",
                            "is_confirmed": is_confirmed,
                            "association_type": w.get("association_type", "unassociated"),
                        }

                if frame_idx % 15 == 0:
                    box_payload = {
                        "box": [round(c, 2) for c in xyxy],
                        "source": "primary",
                        "secondary_confirmation": None,
                        "association_type": w.get("association_type", "unassociated"),
                        "is_temporally_confirmed": is_confirmed,
                    }
                    w_evt = WeaponEvent(
                        session_id=session_id,
                        track_id=assoc_tid,
                        weapon_class=w_label,
                        confidence=conf,
                        frame_number=frame_idx,
                        timestamp_str=timestamp_str,
                        box_json=box_payload,
                    )
                    db.add(w_evt)
                    weapon_event_count += 1

            # 4. Event-Triggered ST-GCN + Kinematic Refinement per Track ID (Novelty 4 & 5)
            for p in tracked_persons:
                tid = p["track_id"]
                kpt_hist = track_keypoints_history.get(tid, [])
                has_weapon_assoc = (tid in track_weapon_stats and track_weapon_stats[tid].get("weapon") != "None")

                should_run, trigger_reason = cascade_ctrl.should_trigger_inference(
                    track_id=tid,
                    frame_idx=frame_idx,
                    keypoint_history=kpt_hist,
                    has_associated_weapon=has_weapon_assoc,
                    force_evaluation=(tid not in track_behavior_stats),
                )

                if should_run:
                    seq_arr = np.array(kpt_hist)
                    seq_norm = seq_arr.copy()
                    seq_norm[:, :, 0] /= float(width)
                    seq_norm[:, :, 1] /= float(height)

                    stgcn_input_np = np.zeros((1, 3, 30, 17, 2), dtype=np.float32)
                    for t_i in range(30):
                        stgcn_input_np[0, 0, t_i, :, 0] = seq_norm[t_i, :, 0]
                        stgcn_input_np[0, 1, t_i, :, 0] = seq_norm[t_i, :, 1]
                        stgcn_input_np[0, 2, t_i, :, 0] = seq_norm[t_i, :, 2]

                    tensor_in = torch.tensor(stgcn_input_np, device=device)
                    with torch.no_grad():
                        out_logits = stgcn_model(tensor_in)
                        probs = F.softmax(out_logits, dim=1).cpu().numpy()[0]

                    stgcn_class_id = int(np.argmax(probs))
                    stgcn_conf = float(probs[stgcn_class_id])

                    if tid not in track_confidence_history:
                        track_confidence_history[tid] = []
                    track_confidence_history[tid].append(stgcn_conf)

                    if stgcn_class_id == 0:
                        final_behavior = "Normal / Walking"
                        stgcn_pred_label = "Normal / Walking"
                        kinematic_subtype = "Normal / Walking"
                        behavior_conf = round(stgcn_conf, 4)
                        evidence = {
                            "stgcn_prob_normal": round(float(probs[0]), 4),
                            "trigger_reason": trigger_reason,
                        }
                    else:
                        stgcn_pred_label = "Abnormal / Security Incident"
                        kin_res = kinematic_engine.analyze(seq_norm)
                        kinematic_subtype = kin_res["subtype"]
                        final_behavior = kinematic_subtype
                        behavior_conf = kin_res["confidence"]
                        evidence = {
                            **kin_res["evidence"],
                            "trigger_reason": trigger_reason,
                            "stgcn_prob_abnormal": round(float(probs[1]), 4),
                        }

                        b_evt = BehaviorEvent(
                            session_id=session_id,
                            track_id=tid,
                            stgcn_prediction=stgcn_pred_label,
                            kinematic_subtype=kinematic_subtype,
                            confidence=behavior_conf,
                            frame_number=frame_idx,
                            timestamp_str=timestamp_str,
                            evidence_json=evidence,
                        )
                        db.add(b_evt)
                        behavior_event_count += 1

                    track_behavior_stats[tid] = {
                        "behavior": final_behavior,
                        "stgcn_pred": stgcn_pred_label,
                        "subtype": kinematic_subtype,
                        "conf": behavior_conf,
                        "evidence": evidence,
                    }

            # 5. Draw Whole-Person Bounding Boxes & Annotations
            for p in tracked_persons:
                tid = p["track_id"]
                box = p["box"]
                role = p["role"]
                role_conf = p["role_conf"]
                w_info = track_weapon_stats.get(tid, None)

                x1, y1, x2, y2 = map(int, box)

                color = (0, 255, 0) if role == "Police" else ((0, 165, 255) if role == "Watchman" else (0, 0, 255) if role == "Thief" else (255, 255, 0))
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

                # Whole-Person Box Label: [ Role | ID XX | XX% ]
                if w_info:
                    label_text = f"{role} | ID {tid:02d} | {int(role_conf * 100)}% | [{w_info['weapon']}]"
                else:
                    label_text = f"{role} | ID {tid:02d} | {int(role_conf * 100)}%"

                (w_t, h_t), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                cv2.rectangle(frame, (x1, max(0, y1 - 20)), (x1 + w_t + 8, y1), color, -1)
                cv2.putText(frame, label_text, (x1 + 4, max(14, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)

                behavior_info = track_behavior_stats.get(tid)
                behavior_text = "Behaviour: Analyzing"
                if behavior_info:
                    behavior_text = f"Behaviour: {'NORMAL' if behavior_info['stgcn_pred'] == 'Normal / Walking' else 'ABNORMAL'}"
                    if behavior_info['stgcn_pred'] != 'Normal / Walking':
                        behavior_text += f"\nSubtype: {behavior_info['subtype']}"

                behavior_lines = behavior_text.splitlines()
                behavior_y = y1 + 16
                if behavior_y + 12 * len(behavior_lines) > height:
                    behavior_y = max(14, y1 - 20 - 14 * len(behavior_lines))
                for line_index, behavior_line in enumerate(behavior_lines):
                    cv2.putText(
                        frame,
                        behavior_line,
                        (x1 + 4, behavior_y + 14 * line_index),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.42,
                        color,
                        1,
                        cv2.LINE_AA,
                    )

            # Draw Weapons
            for w in frame_weapons:
                wx1, wy1, wx2, wy2 = map(int, w["box"])
                cv2.rectangle(frame, (wx1, wy1), (wx2, wy2), (0, 0, 255), 2)
                w_tag = f"WEAPON: {w['label']} ({int(w['conf'] * 100)}%)"
                if w["assoc_track_id"] is not None:
                    w_tag += f" -> ID {w['assoc_track_id']:02d}"
                cv2.putText(frame, w_tag, (wx1, max(15, wy1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 2, cv2.LINE_AA)

            out_writer.write(frame)

            if frame_idx % 25 == 0:
                prog = int((frame_idx / total_frames) * 90) + 5
                session.progress = min(prog, 95)
                session.processed_frames = frame_idx
                db.commit()

        cap.release()
        out_writer.release()

        # Publish only a browser-compatible MP4; never mark an mp4v fallback as complete.
        import imageio_ffmpeg
        import subprocess as _sp
        _ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        _h264_tmp = output_path + ".tmp_h264.mp4"
        if os.path.exists(_h264_tmp):
            os.remove(_h264_tmp)
        _transcode_cmd = [
            _ffmpeg_exe, "-y", "-i", output_path,
            "-vcodec", "libx264",
            "-pix_fmt", "yuv420p",
            "-preset", "fast",
            "-crf", "23",
            "-movflags", "+faststart",
            "-an",
            _h264_tmp
        ]
        print(f"[VideoProcessor] Transcoding to H.264: {output_path}")
        _tres = _sp.run(_transcode_cmd, stdout=_sp.PIPE, stderr=_sp.PIPE, text=True, timeout=300)
        _h264_ok = (
            _tres.returncode == 0
            and os.path.exists(_h264_tmp)
            and os.path.getsize(_h264_tmp) > 0
            and "video: h264" in _tres.stderr.lower()
        )
        if not _h264_ok:
            if os.path.exists(_h264_tmp):
                os.remove(_h264_tmp)
            raise RuntimeError(f"H.264 MP4 encoding failed: {_tres.stderr[-800:]}")
        os.replace(_h264_tmp, output_path)
        print(f"[VideoProcessor] H.264 transcode SUCCESS. Size: {os.path.getsize(output_path):,} bytes")

        # 6. Final Session Summary & Database Persistence
        session.processed_video_path = f"/uploads/processed/{output_filename}"
        session.people_count = len(track_role_stats)
        session.weapon_count = weapon_event_count
        session.event_count = behavior_event_count + weapon_event_count
        session.status = "COMPLETED"
        session.progress = 100
        session.stage = "Completed"

        for tid, r_stat in track_role_stats.items():
            b_stat = track_behavior_stats.get(tid, {
                "behavior": "Normal / Walking",
                "subtype": "Normal / Walking",
                "conf": 0.90
            })
            w_stat = track_weapon_stats.get(tid, {"weapon": "None"})

            tp = TrackedPerson(
                session_id=session_id,
                track_id=tid,
                role=r_stat["role"],
                role_confidence=r_stat["conf"],
                behavior=b_stat["stgcn_pred"] if "stgcn_pred" in b_stat else b_stat["behavior"],
                behavior_subtype=b_stat["subtype"],
                behavior_confidence=b_stat["conf"],
                has_weapon=1 if w_stat["weapon"] != "None" else 0,
                weapon_class=w_stat["weapon"],
            )
            db.add(tp)

            # Context Fusion Alert Generation (Novelty 1 & Novelty 3)
            subtype = b_stat.get("subtype", "Normal / Walking")
            role_name = r_stat.get("role", "Civilian")
            role_conf = r_stat.get("conf", 0.0)
            w_name = w_stat.get("weapon", "None")
            w_conf = w_stat.get("conf", 0.0)
            has_w_assoc = (w_name != "None")
            is_w_confirmed = w_stat.get("is_confirmed", False)
            b_conf = b_stat.get("conf", 0.0)

            # Temporal confidence calibration
            conf_hist = track_confidence_history.get(tid, [b_conf])
            calibrated_behavior_conf = confidence_calibrator.aggregate_temporal_confidence(conf_hist)

            fusion_input = AlertEvidenceInput(
                track_id=tid,
                role=role_name,
                role_confidence=role_conf,
                weapon_class=w_name,
                weapon_confidence=w_conf,
                is_weapon_associated=has_w_assoc,
                behavior_label=b_stat.get("behavior", "Normal / Walking"),
                behavior_subtype=subtype,
                behavior_confidence=calibrated_behavior_conf,
                temporal_persistence_frames=len(conf_hist),
                camera_source="Uploaded CCTV Feed",
                timestamp_str="00:10",
            )
            fusion_decision = alert_fusion_engine.evaluate(fusion_input)

            if fusion_decision.requires_alert:
                full_evidence = {
                    **fusion_decision.contributing_evidence,
                    "reasons": fusion_decision.reasons,
                    "human_verification_required": fusion_decision.human_verification_required,
                    "behavior_evidence": b_stat.get("evidence", {}),
                    "cascade_stats": cascade_ctrl.get_performance_stats(),
                }
                alt = Alert(
                    session_id=session_id,
                    alert_id_str=f"ALT-{uuid.uuid4().hex[:4].upper()}",
                    severity=fusion_decision.severity.value,
                    event_name=fusion_decision.event_title,
                    weapon_class=w_name,
                    behavior_subtype=subtype,
                    camera_source="Uploaded CCTV Feed",
                    confidence=fusion_decision.confidence,
                    timestamp_str="00:10",
                    status=fusion_decision.status,
                    evidence_json=full_evidence,
                )
                db.add(alt)

        # 7. Second-Stage Incident Confirmation Model (R3D-18) & Evidence Fusion
        if getattr(settings, "SECOND_STAGE_ENABLED", True):
            try:
                session.stage = "Second-Stage Incident Confirmation (R3D-18)"
                db.commit()

                # Build Stage 1 summary
                stage1_alerts = db.query(Alert).filter(Alert.session_id == session_id).all()
                crit_or_high = sum(1 for a in stage1_alerts if a.severity in ["CRITICAL", "HIGH"])
                has_weapon_detected = (weapon_event_count > 0 or any(w.get("weapon", "None") != "None" for w in track_weapon_stats.values()))
                top_w = "None"
                top_w_conf = 0.0
                for w in track_weapon_stats.values():
                    if w.get("weapon", "None") != "None" and w.get("conf", 0.0) > top_w_conf:
                        top_w = w["weapon"]
                        top_w_conf = w["conf"]

                has_abnormal = any(b.get("behavior") != "Normal / Walking" for b in track_behavior_stats.values())
                top_b_subtype = "Normal / Walking"
                top_b_conf = 0.0
                for b in track_behavior_stats.values():
                    if b.get("subtype") not in ["Normal / Walking", "Normal"] and b.get("conf", 0.0) > top_b_conf:
                        top_b_subtype = b["subtype"]
                        top_b_conf = b["conf"]

                s1_summary = Stage1Summary(
                    has_weapon=has_weapon_detected,
                    weapon_count=weapon_event_count,
                    top_weapon=top_w,
                    top_weapon_conf=top_w_conf,
                    has_abnormal_behavior=has_abnormal,
                    top_behavior_subtype=top_b_subtype,
                    top_behavior_conf=top_b_conf,
                    alert_count=len(stage1_alerts),
                    critical_or_high_alerts=crit_or_high,
                )

                # Execute R3D-18 video classifier on uploaded video
                stride_param = getattr(settings, "SECOND_STAGE_STRIDE_FRAMES", 16)
                s2_raw = second_stage_classifier.analyze_video(
                    video_path=video_path,
                    stride=stride_param,
                )

                if "error" not in s2_raw and s2_raw.get("windows"):
                    mean_scores = s2_raw.get("aggregated_scores", {}).get("mean_scores", {})
                    peak_scores = s2_raw.get("aggregated_scores", {}).get("peak_scores", {})
                    s2_summary = Stage2Summary(
                        dominant_class=s2_raw.get("dominant_predicted_class", "Normal"),
                        mean_normal_score=mean_scores.get("Normal", 0.0),
                        mean_violence_score=mean_scores.get("Violence", 0.0),
                        mean_weaponized_score=mean_scores.get("Weaponized", 0.0),
                        peak_violence_score=peak_scores.get("Violence", 0.0),
                        peak_weaponized_score=peak_scores.get("Weaponized", 0.0),
                        windows_count=s2_raw.get("windows_count", 0),
                        windows=s2_raw.get("windows", []),
                    )
                else:
                    s2_summary = None

                fusion_res = incident_confirmation_fusion.fuse(s1_summary, s2_summary)

                # Build JSON for incident confirmation with display label mapping
                stage2_json = None
                if s2_summary is not None:
                    stage2_json = {
                        "dominant_class": map_original_to_display(s2_summary.dominant_class),
                        "mean_normal_score": s2_summary.mean_normal_score,
                        "mean_violence_score": s2_summary.mean_violence_score,
                        "mean_weaponized_score": s2_summary.mean_weaponized_score,
                        "peak_violence_score": s2_summary.peak_violence_score,
                        "peak_weaponized_score": s2_summary.peak_weaponized_score,
                        "windows_count": s2_summary.windows_count,
                        "windows": s2_summary.windows,
                    }
                else:
                    stage2_json = None

                session.incident_confirmation_json = {
                    "confirmation_status": fusion_res.confirmation_status.value,
                    "status_label": fusion_res.status_label,
                    "explanation": fusion_res.explanation,
                    "reasons": fusion_res.reasons,
                    "stage1_summary": fusion_res.stage1_evidence,
                    "stage2_summary": stage2_json,
                    "timeline_events": fusion_res.timeline_events,
                    "r3d18_metadata": {
                        "model": "R3D-18",
                        "inference_duration_seconds": s2_raw.get("inference_duration_seconds", 0.0) if s2_raw else 0.0,
                        "windows_count": s2_raw.get("windows_count", 0) if s2_raw else 0,
                    },
                    "windows": s2_raw.get("windows", []) if s2_raw else [],
                }
            except Exception as e:
                print(f"[VideoProcessor] Second-stage incident classification warning/error: {e}")
                session.incident_confirmation_json = {
                    "confirmation_status": "NEEDS_REVIEW",
                    "status_label": "Needs Review",
                    "explanation": f"Second-stage analysis encountered an error: {str(e)}",
                    "reasons": [str(e)],
                    "stage1_summary": {"status": "Evaluated"},
                    "stage2_summary": {"error": str(e)},
                    "timeline_events": [],
                    "windows": [],
                }

        session.stage = "Completed"
        db.commit()

    except Exception as exc:
        print(f"[VideoProcessor] Error processing video session {session_id}: {exc}")
        if 'cap' in locals() and cap is not None:
            cap.release()
        if 'out_writer' in locals() and out_writer is not None:
            out_writer.release()
        session.status = "FAILED"
        session.stage = f"Error: {str(exc)}"
        db.commit()
