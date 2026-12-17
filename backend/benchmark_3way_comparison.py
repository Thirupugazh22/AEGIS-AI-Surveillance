"""
AEGIS - 3-Way Controlled Benchmark Script
==========================================
Compares:
  1. Fixed-Stride Baseline (runs ST-GCN every 10 frames once 30-frame buffer is reached)
  2. Unoptimized Initial Cascade (velocity threshold 0.04 in pixel space, cooldown 5, fallback 15)
  3. Optimized Cascade (scale-normalized velocity threshold 0.015, min_interval 12, fallback 24)

Runs on identical frames, tracking outputs, pose skeletons, and hardware environment.
Computes forward passes, execution times, FPS, and reduction percentage.
"""

import time
import os
import math
import numpy as np
import torch
import torch.nn.functional as F
from app.services.model_manager import model_manager
from app.services.video_processor import PersonTracker
from app.services.kinematic_refinement import kinematic_engine

def run_comparative_benchmark(num_frames_to_test: int = 300):
    video_path = "uploads/videos/19f7c5c5-4425-4463-9361-c7ef788e38a6.mp4"
    if not os.path.exists(video_path):
        print(f"Error: Video not found at {video_path}")
        return

    import cv2
    cap = cv2.VideoCapture(video_path)
    width = float(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 848.0)
    height = float(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 478.0)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

    print(f"Loading first {num_frames_to_test} frames of {video_path}...")
    frames = []
    for _ in range(num_frames_to_test):
        ret, frame = cap.read()
        if not ret: break
        frames.append(frame)
    cap.release()
    total_frames = len(frames)
    print(f"Captured {total_frames} frames ({width}x{height} @ {fps:.1f} fps).")

    role_model = model_manager.get_role_model()
    pose_model = model_manager.get_pose_model()
    stgcn_model = model_manager.get_stgcn_model()
    device = model_manager.device

    # Step 1: Precompute detections and tracking to guarantee identical inputs
    print("Precomputing detection & tracking inputs across all test frames...")
    tracker = PersonTracker(iou_thresh=0.25)
    histories = {}
    frame_track_data = [] # List of (frame_idx, list of (track_id, 30_kpt_seq))

    for f_idx, frame in enumerate(frames, 1):
        rr = role_model.predict(source=frame, conf=0.35, verbose=False)[0]
        dets = []
        if rr.boxes is not None:
            for b in rr.boxes:
                dets.append({
                    "box": [round(c, 2) for c in b.xyxy[0].tolist()],
                    "role": rr.names.get(int(b.cls[0].item()), "Civilian"),
                    "role_conf": float(b.conf[0].item()),
                })
        t_persons = tracker.update(dets)

        pr = pose_model.predict(source=frame, conf=0.30, verbose=False)[0]
        frame_kpts = [k.cpu().numpy() for k in pr.keypoints.data] if (pr.keypoints is not None and len(pr.keypoints) > 0) else []

        current_frame_people = []
        for p in t_persons:
            tid = p["track_id"]
            pbox = p["box"]
            p_center = [(pbox[0] + pbox[2]) / 2.0, (pbox[1] + pbox[3]) / 2.0]
            best_kpts = None
            min_d = float("inf")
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

            current_frame_people.append((tid, list(histories[tid])))
        frame_track_data.append(current_frame_people)

    print("Input precomputation complete. Executing 3 benchmark configurations...\n")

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
        return int(np.argmax(probs)), float(probs[int(np.argmax(probs))])

    # -------------------------------------------------------------
    # 1. FIXED-STRIDE BASELINE
    # -------------------------------------------------------------
    print("--- 1. Running Fixed-Stride Baseline (stride=10) ---")
    t0 = time.time()
    base_forward_passes = 0
    base_abnormal_count = 0
    inference_durations_base = []

    for f_idx, people in enumerate(frame_track_data, 1):
        for tid, kh in people:
            if len(kh) == 30 and (f_idx % 10 == 0):
                seq_arr = np.array(kh)
                seq_norm = seq_arr.copy()
                seq_norm[:, :, 0] /= width
                seq_norm[:, :, 1] /= height
                st0 = time.time()
                cls_id, conf = run_stgcn_inference(seq_norm)
                inference_durations_base.append(time.time() - st0)
                base_forward_passes += 1
                if cls_id == 1:
                    base_abnormal_count += 1
    t_base = time.time() - t0

    # -------------------------------------------------------------
    # 2. CURRENT UNOPTIMIZED CASCADE
    # -------------------------------------------------------------
    print("--- 2. Running Unoptimized Cascade (vel_thresh=0.04 unnormalized, cooldown=5, fallback=15) ---")
    from app.services.cascade_controller import BehaviorCascadeController
    unopt_cascade = BehaviorCascadeController(
        motion_velocity_thresh=0.04,
        min_interval_frames=5,
        fallback_interval_frames=15,
        frame_width=1.0, frame_height=1.0 # reproduces unnormalized behavior
    )
    t1 = time.time()
    unopt_forward_passes = 0
    unopt_abnormal_count = 0
    inference_durations_unopt = []

    for f_idx, people in enumerate(frame_track_data, 1):
        for tid, kh in people:
            run, reason = unopt_cascade.should_trigger_inference(tid, f_idx, kh, False, False, 1.0, 1.0)
            if run:
                seq_arr = np.array(kh)
                seq_norm = seq_arr.copy()
                seq_norm[:, :, 0] /= width
                seq_norm[:, :, 1] /= height
                st0 = time.time()
                cls_id, conf = run_stgcn_inference(seq_norm)
                inference_durations_unopt.append(time.time() - st0)
                unopt_forward_passes += 1
                if cls_id == 1:
                    unopt_abnormal_count += 1
    t_unopt = time.time() - t1
    unopt_stats = unopt_cascade.get_performance_stats()

    # -------------------------------------------------------------
    # 3. OPTIMIZED CASCADE
    # -------------------------------------------------------------
    print("--- 3. Running Optimized Cascade (vel_thresh=0.015 normalized, min_interval=12, fallback=24) ---")
    opt_cascade = BehaviorCascadeController(
        motion_velocity_thresh=0.015,
        min_interval_frames=12,
        fallback_interval_frames=24,
        frame_width=width, frame_height=height
    )
    t2 = time.time()
    opt_forward_passes = 0
    opt_abnormal_count = 0
    inference_durations_opt = []

    for f_idx, people in enumerate(frame_track_data, 1):
        for tid, kh in people:
            run, reason = opt_cascade.should_trigger_inference(tid, f_idx, kh, False, False, width, height)
            if run:
                seq_arr = np.array(kh)
                seq_norm = seq_arr.copy()
                seq_norm[:, :, 0] /= width
                seq_norm[:, :, 1] /= height
                st0 = time.time()
                cls_id, conf = run_stgcn_inference(seq_norm)
                inference_durations_opt.append(time.time() - st0)
                opt_forward_passes += 1
                if cls_id == 1:
                    opt_abnormal_count += 1
    t_opt = time.time() - t2
    opt_stats = opt_cascade.get_performance_stats()

    print("\n" + "="*80)
    print("=== FINAL 3-WAY COMPARATIVE BENCHMARK RESULTS ===")
    print("="*80)
    print(f"Test Frames Evaluated: {total_frames}")
    print(f"Hardware Inference Device: {device}\n")

    print(f"1. FIXED-STRIDE BASELINE:")
    print(f"   - ST-GCN Forward Passes: {base_forward_passes}")
    print(f"   - Total ST-GCN Loop Time: {t_base:.3f} s (Avg per pass: {np.mean(inference_durations_base)*1000:.2f} ms)")
    print(f"   - ST-GCN Anomaly Detections: {base_abnormal_count}")

    print(f"\n2. UNOPTIMIZED CASCADE:")
    print(f"   - ST-GCN Forward Passes: {unopt_forward_passes}")
    print(f"   - Reduction vs Baseline: {100*(1 - unopt_forward_passes/base_forward_passes):.2f}% (Negative = more calls)")
    print(f"   - Total ST-GCN Loop Time: {t_unopt:.3f} s")
    print(f"   - Suppressed Opps: {unopt_stats['suppressed_evaluations']}")
    print(f"   - Triggers: {unopt_stats['total_triggers']} (Motion={unopt_stats['motion_triggers']}, Fallback={unopt_stats['fallback_triggers']})")
    print(f"   - ST-GCN Anomaly Detections: {unopt_abnormal_count}")

    print(f"\n3. OPTIMIZED CASCADE:")
    print(f"   - ST-GCN Forward Passes: {opt_forward_passes}")
    opt_reduction = 100 * (1 - opt_forward_passes / base_forward_passes)
    print(f"   - True Measured Compute Reduction vs Baseline: {opt_reduction:.2f}%")
    print(f"   - Total ST-GCN Loop Time: {t_opt:.3f} s (Avg per pass: {np.mean(inference_durations_opt)*1000:.2f} ms)")
    print(f"   - Suppressed Opps: {opt_stats['suppressed_evaluations']}")
    print(f"   - Triggers: {opt_stats['total_triggers']} (Motion={opt_stats['motion_triggers']}, Fallback={opt_stats['fallback_triggers']})")
    print(f"   - ST-GCN Anomaly Detections: {opt_abnormal_count}")

    return {
        "frames": total_frames,
        "base_passes": base_forward_passes,
        "unopt_passes": unopt_forward_passes,
        "opt_passes": opt_forward_passes,
        "opt_reduction_pct": round(opt_reduction, 2),
        "opt_stats": opt_stats,
    }

if __name__ == "__main__":
    run_comparative_benchmark(300)
