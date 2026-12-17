"""
AEGIS - Event-Level Frame-by-Frame Comparison Generator
========================================================
Runs both:
  1. Fixed-Stride Baseline (runs ST-GCN every 10 frames once 30 keypoint history frames are buffered)
  2. Optimized Cascade Controller (min_interval=12, fallback=24, vel_thresh=0.015 normalized)
on identical frames and tracking inputs.

Produces:
  1. backend/cascade_frame_comparison.csv (frame-by-frame log with triggers, confidences, predictions)
  2. Statistical summaries of skipped intervals, detection delays, and baseline disagreement events.
"""

import time
import os
import math
import numpy as np
import csv
import torch
import torch.nn.functional as F
from app.services.model_manager import model_manager
from app.services.video_processor import PersonTracker
from app.services.cascade_controller import BehaviorCascadeController

def run_event_level_comparison(num_frames_to_test: int = 300):
    video_path = "uploads/videos/19f7c5c5-4425-4463-9361-c7ef788e38a6.mp4"
    if not os.path.exists(video_path):
        print(f"Error: {video_path} not found.")
        return

    import cv2
    cap = cv2.VideoCapture(video_path)
    width = float(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 848.0)
    height = float(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 478.0)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

    frames = []
    for _ in range(num_frames_to_test):
        ret, frame = cap.read()
        if not ret: break
        frames.append(frame)
    cap.release()

    role_model = model_manager.get_role_model()
    pose_model = model_manager.get_pose_model()
    stgcn_model = model_manager.get_stgcn_model()
    device = model_manager.device

    print("Step 1: Extracting detections & pose tracks across all 300 frames...")
    tracker = PersonTracker(iou_thresh=0.25)
    histories = {}
    frame_track_data = []

    for f_idx, frame in enumerate(frames, 1):
        ts_sec = f_idx / fps
        mins, secs = int(ts_sec // 60), int(ts_sec % 60)
        ms = int((ts_sec % 1) * 100)
        ts_str = f"{mins:02d}:{secs:02d}.{ms:02d}"

        rr = role_model.predict(source=frame, conf=0.35, verbose=False)[0]
        dets = [{'box': [round(c, 2) for c in b.xyxy[0].tolist()], 'role': rr.names.get(int(b.cls[0].item()), 'Civilian'), 'role_conf': float(b.conf[0].item())} for b in (rr.boxes or [])]
        t_persons = tracker.update(dets)

        pr = pose_model.predict(source=frame, conf=0.30, verbose=False)[0]
        frame_kpts = [k.cpu().numpy() for k in pr.keypoints.data] if (pr.keypoints is not None and len(pr.keypoints) > 0) else []

        plist = []
        for p in t_persons:
            tid = p['track_id']
            pbox = p['box']
            p_center = [(pbox[0] + pbox[2]) / 2.0, (pbox[1] + pbox[3]) / 2.0]
            best_kpts = None
            min_d = float('inf')
            for k in frame_kpts:
                vk = k[k[:, 2] > 0.2]
                if len(vk) > 0:
                    kc = [np.mean(vk[:, 0]), np.mean(vk[:, 1])]
                    d = math.hypot(p_center[0] - kc[0], p_center[1] - kc[1])
                    if d < min_d: min_d = d; best_kpts = k
            if best_kpts is None: best_kpts = np.zeros((17, 3))
            if tid not in histories: histories[tid] = []
            histories[tid].append(best_kpts)
            if len(histories[tid]) > 30: histories[tid].pop(0)
            plist.append((tid, list(histories[tid])))

        frame_track_data.append((f_idx, ts_str, plist))

    def run_stgcn_inference(seq_norm):
        stgcn_input_np = np.zeros((1, 3, 30, 17, 2), dtype=np.float32)
        for t_i in range(30):
            stgcn_input_np[0, 0, t_i, :, 0] = seq_norm[t_i, :, 0]
            stgcn_input_np[0, 1, t_i, :, 0] = seq_norm[t_i, :, 1]
            stgcn_input_np[0, 2, t_i, :, 0] = seq_norm[t_i, :, 2]
        tensor_in = torch.tensor(stgcn_input_np, device=device)
        with torch.no_grad():
            out_logits = stgcn_model(tensor_in)
            probs = F.softmax(out_logits, dim=1).cpu().numpy()[0]
        cls_id = int(np.argmax(probs))
        return cls_id, float(probs[cls_id])

    print("Step 2: Executing frame-by-frame comparison across Baseline & Optimized Cascade...")
    cascade_ctrl = BehaviorCascadeController(
        motion_velocity_thresh=0.015,
        min_interval_frames=12,
        fallback_interval_frames=24,
        frame_width=width, frame_height=height
    )

    csv_rows = []
    # Columns:
    # frame_idx, timestamp, track_id, pose_frames_available,
    # baseline_evaluated, baseline_prediction, baseline_confidence,
    # cascade_evaluated, cascade_trigger_reason, cascade_prediction, cascade_confidence,
    # cascade_skipped, disagreement_flag

    baseline_total_calls = 0
    cascade_total_calls = 0
    disagreement_counts = 0

    # Track-level history for delay measurement
    # track_id -> dict of last baseline abnormal frame, last cascade eval frame
    track_state = {}

    for f_idx, ts_str, plist in frame_track_data:
        for tid, kh in plist:
            pose_len = len(kh)
            sufficient_pose = (pose_len == 30)

            # 1. Baseline logic
            base_eval = sufficient_pose and (f_idx % 10 == 0)
            base_pred = "None"
            base_conf = 0.0

            seq_norm = None
            if sufficient_pose:
                seq_arr = np.array(kh)
                seq_norm = seq_arr.copy()
                seq_norm[:, :, 0] /= width
                seq_norm[:, :, 1] /= height

            if base_eval:
                baseline_total_calls += 1
                cls_id, conf = run_stgcn_inference(seq_norm)
                base_pred = "Abnormal" if cls_id == 1 else "Normal"
                base_conf = round(conf, 4)

            # 2. Optimized Cascade logic
            cascade_eval, trigger_reason = cascade_ctrl.should_trigger_inference(
                track_id=tid,
                frame_idx=f_idx,
                keypoint_history=kh,
                has_associated_weapon=False,
                force_evaluation=False,
                frame_width=width,
                frame_height=height
            )

            casc_pred = "None"
            casc_conf = 0.0
            if cascade_eval:
                cascade_total_calls += 1
                cls_id, conf = run_stgcn_inference(seq_norm)
                casc_pred = "Abnormal" if cls_id == 1 else "Normal"
                casc_conf = round(conf, 4)

            cascade_skipped = base_eval and not cascade_eval
            disagreement_flag = "AGREEMENT"
            if base_eval and cascade_eval:
                if base_pred != casc_pred:
                    disagreement_flag = f"PREDICTION_DIFF ({base_pred} vs {casc_pred})"
                    disagreement_counts += 1
            elif base_eval and not cascade_eval:
                if base_pred == "Abnormal":
                    disagreement_flag = "SKIPPED_BASELINE_ABNORMAL"
                    disagreement_counts += 1
                else:
                    disagreement_flag = "SKIPPED_BASELINE_NORMAL"
            elif not base_eval and cascade_eval:
                if casc_pred == "Abnormal":
                    disagreement_flag = "CASCADE_EARLY_ABNORMAL"
                else:
                    disagreement_flag = "CASCADE_EARLY_NORMAL"

            csv_rows.append({
                "frame_idx": f_idx,
                "timestamp": ts_str,
                "track_id": tid,
                "pose_frames_available": pose_len,
                "baseline_evaluated": base_eval,
                "baseline_prediction": base_pred,
                "baseline_confidence": base_conf,
                "cascade_evaluated": cascade_eval,
                "cascade_trigger_reason": trigger_reason if cascade_eval else trigger_reason,
                "cascade_prediction": casc_pred,
                "cascade_confidence": casc_conf,
                "cascade_skipped": cascade_skipped,
                "disagreement_flag": disagreement_flag,
            })

    # Write CSV
    csv_path = "cascade_frame_comparison.csv"
    with open(csv_path, mode="w", newline="") as f:
        fieldnames = [
            "frame_idx", "timestamp", "track_id", "pose_frames_available",
            "baseline_evaluated", "baseline_prediction", "baseline_confidence",
            "cascade_evaluated", "cascade_trigger_reason", "cascade_prediction", "cascade_confidence",
            "cascade_skipped", "disagreement_flag"
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in csv_rows:
            writer.writerow(r)

    print(f"Generated {csv_path} with {len(csv_rows)} rows.")

    # Step 3: Compute Skipped Intervals and Disagreement Statistics
    skipped_intervals = []
    # Group skipped baseline predictions by track_id
    from collections import defaultdict
    track_rows = defaultdict(list)
    for r in csv_rows:
        if r["pose_frames_available"] == 30:
            track_rows[r["track_id"]].append(r)

    for tid, rows in track_rows.items():
        in_skip = False
        start_f = None
        base_preds = []
        for i, r in enumerate(rows):
            if r["baseline_evaluated"] and not r["cascade_evaluated"]:
                if not in_skip:
                    in_skip = True
                    start_f = r["frame_idx"]
                base_preds.append((r["frame_idx"], r["baseline_prediction"], r["baseline_confidence"]))
            elif r["cascade_evaluated"] and in_skip:
                in_skip = False
                end_f = r["frame_idx"]
                duration_frames = end_f - start_f
                next_casc_pred = r["cascade_prediction"]
                next_casc_conf = r["cascade_confidence"]
                skipped_intervals.append({
                    "track_id": tid,
                    "start_frame": start_f,
                    "end_frame": end_f,
                    "duration_frames": duration_frames,
                    "baseline_predictions": list(base_preds),
                    "had_baseline_abnormal": any(p[1] == "Abnormal" for p in base_preds),
                    "next_cascade_frame": end_f,
                    "next_cascade_pred": next_casc_pred,
                    "next_cascade_conf": next_casc_conf,
                })
                base_preds = []

    print("\n--- Summary of Event-Level Comparison ---")
    print(f"Total Rows: {len(csv_rows)}")
    print(f"Baseline Invocations: {baseline_total_calls}")
    print(f"Optimized Cascade Invocations: {cascade_total_calls}")
    print(f"Measured Forward-Pass Reduction: {100*(1 - cascade_total_calls/baseline_total_calls):.2f}%")
    print(f"Total Skipped Intervals: {len(skipped_intervals)}")
    skipped_with_abnormal = [s for s in skipped_intervals if s["had_baseline_abnormal"]]
    print(f"Skipped Intervals Containing Baseline 'Abnormal': {len(skipped_with_abnormal)}")

    # Return summary dict for report generation
    return {
        "csv_path": csv_path,
        "total_rows": len(csv_rows),
        "baseline_calls": baseline_total_calls,
        "cascade_calls": cascade_total_calls,
        "reduction_pct": round(100*(1 - cascade_total_calls/baseline_total_calls), 2),
        "skipped_intervals": skipped_intervals,
        "skipped_with_abnormal": skipped_with_abnormal,
    }

if __name__ == "__main__":
    run_event_level_comparison(300)
