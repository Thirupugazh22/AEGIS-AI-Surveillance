"""
AEGIS Surveillance - Second-Stage R3D-18 Incident Video Classification Service
================================================================================
Loads and executes the pre-trained R3D-18 video classification model (second_model.pth)
to classify temporal 16-frame windows into:
  - Normal
  - Violence
  - Weaponized

Pre-processing specification:
- Input: 16 RGB frames per inference window, resized to 112 x 112
- Normalization:
    Mean: [0.43216, 0.394666, 0.37645]
    Std:  [0.22803, 0.22145, 0.216989]
- Tensor Layout: (B, 3, 16, 112, 112)
"""

import os
import time
import math
import cv2
import numpy as np
import torch
import torch.nn as nn
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import torchvision.models.video as video_models

from app.core.config import settings
from app.core.logging import logger

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
DEFAULT_MODEL_PATH = PROJECT_ROOT / "second_model.pth"


class SecondStageIncidentClassifier:
    """
    R3D-18 Video Classifier acting as a second-stage incident confirmation model.
    Evaluates temporal windows sampled from video files.
    """

    LABEL_MAP = {0: "Normal", 1: "Violence", 2: "Weaponized"}

    def __init__(
        self,
        model_path: Optional[str] = None,
        device: Optional[torch.device] = None,
        window_frames: int = 16,
        stride_frames: int = 16,
        batch_size: int = 4,
    ):
        self.model_path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
        if not self.model_path.is_absolute():
            self.model_path = PROJECT_ROOT / self.model_path

        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.window_frames = window_frames
        self.stride_frames = stride_frames
        self.batch_size = batch_size

        self.model: Optional[nn.Module] = None
        self.label_map: Dict[int, str] = dict(self.LABEL_MAP)
        self.inv_label_map: Dict[str, int] = {v: k for k, v in self.LABEL_MAP.items()}
        self.metadata: Dict[str, Any] = {}

        # Normalization constants (C, 1, 1, 1)
        self.mean = torch.tensor([0.43216, 0.394666, 0.37645], dtype=torch.float32).view(3, 1, 1, 1)
        self.std = torch.tensor([0.22803, 0.22145, 0.216989], dtype=torch.float32).view(3, 1, 1, 1)

    def load_model(self) -> nn.Module:
        """Loads R3D-18 model weights once into memory."""
        if self.model is not None:
            return self.model

        if not self.model_path.exists():
            raise FileNotFoundError(f"Second-stage incident model not found at {self.model_path}")

        logger.info(f"[SecondStageClassifier] Loading R3D-18 checkpoint from: {self.model_path} on {self.device}")
        checkpoint = torch.load(str(self.model_path), map_location=self.device)

        # Build architecture: r3d_18 with fc = Sequential(Dropout, Linear(512, 3))
        model = video_models.r3d_18(weights=None)
        model.fc = nn.Sequential(
            nn.Dropout(p=0.5),
            nn.Linear(512, 3)
        )

        state_dict = checkpoint.get("state_dict", checkpoint)
        model.load_state_dict(state_dict, strict=True)
        model.to(self.device)
        model.eval()

        if "inv_label_map" in checkpoint:
            self.label_map = {int(k): v for k, v in checkpoint["inv_label_map"].items()}
        if "label_map" in checkpoint:
            self.inv_label_map = checkpoint["label_map"]

        self.metadata = {
            "epoch": checkpoint.get("epoch"),
            "val_acc": checkpoint.get("val_acc"),
            "val_macro_f1": checkpoint.get("val_macro_f1"),
            "preprocessing": checkpoint.get("preprocessing"),
            "architecture": checkpoint.get("architecture", "r3d_18"),
        }

        self.model = model
        logger.info(f"[SecondStageClassifier] Successfully loaded R3D-18 with classes {self.label_map}")
        return self.model

    def preprocess_window(self, frames_rgb: List[np.ndarray]) -> torch.Tensor:
        """
        Takes 16 RGB images (112, 112, 3), returns normalized Tensor of shape (3, 16, 112, 112).
        """
        assert len(frames_rgb) == self.window_frames, f"Expected {self.window_frames} frames, got {len(frames_rgb)}"
        stack_np = np.stack(frames_rgb, axis=0)  # (16, 112, 112, 3)
        # Permute to (3, 16, 112, 112)
        tensor = torch.from_numpy(stack_np).permute(3, 0, 1, 2).float() / 255.0
        tensor = (tensor - self.mean) / self.std
        return tensor

    def analyze_video(
        self,
        video_path: str,
        stride: Optional[int] = None,
        max_windows: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Runs temporal-window inference across the video file.
        Returns detailed window predictions and aggregated video-level scores.
        """
        start_time = time.time()
        self.load_model()

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            return {
                "error": f"Failed to open video file: {video_path}",
                "windows": [],
                "aggregated_scores": {},
                "top_predicted_class": "Unknown",
            }

        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        video_duration = total_frames / fps if fps > 0 else 0.0

        if total_frames == 0:
            cap.release()
            return {
                "error": "Video file contains 0 frames",
                "windows": [],
                "aggregated_scores": {},
                "top_predicted_class": "Unknown",
            }

        stride_val = stride or self.stride_frames
        stride_val = max(1, stride_val)

        # Extract frames, resizing and converting to RGB
        extracted_frames: List[np.ndarray] = []
        frame_indices: List[int] = []

        f_idx = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            resized = cv2.resize(rgb, (112, 112), interpolation=cv2.INTER_LINEAR)
            extracted_frames.append(resized)
            frame_indices.append(f_idx)
            f_idx += 1

        cap.release()
        num_frames = len(extracted_frames)

        if num_frames == 0:
            return {
                "error": "No frames could be decoded from video",
                "windows": [],
                "aggregated_scores": {},
                "top_predicted_class": "Unknown",
            }

        # If video is shorter than window_frames (16), pad by repeating the last frame
        if num_frames < self.window_frames:
            last_frame = extracted_frames[-1]
            while len(extracted_frames) < self.window_frames:
                extracted_frames.append(last_frame.copy())
                frame_indices.append(frame_indices[-1])
            num_frames = len(extracted_frames)

        # Build sliding windows
        window_batches: List[List[np.ndarray]] = []
        window_metadata: List[Dict[str, Any]] = []

        start_f = 0
        while start_f + self.window_frames <= num_frames:
            w_frames = extracted_frames[start_f : start_f + self.window_frames]
            start_orig_idx = frame_indices[start_f]
            end_orig_idx = frame_indices[start_f + self.window_frames - 1]

            start_sec = start_orig_idx / fps
            end_sec = end_orig_idx / fps

            window_batches.append(w_frames)
            window_metadata.append({
                "window_index": len(window_batches) - 1,
                "start_frame": start_orig_idx,
                "end_frame": end_orig_idx,
                "start_time_sec": round(start_sec, 2),
                "end_time_sec": round(end_sec, 2),
                "timestamp_str": f"{int(start_sec//60):02d}:{int(start_sec%60):02d} - {int(end_sec//60):02d}:{int(end_sec%60):02d}",
            })

            start_f += stride_val
            if max_windows and len(window_batches) >= max_windows:
                break

        if not window_batches:
            # Fallback for exact edge cases
            window_batches.append(extracted_frames[:self.window_frames])
            window_metadata.append({
                "window_index": 0,
                "start_frame": 0,
                "end_frame": min(15, num_frames - 1),
                "start_time_sec": 0.0,
                "end_time_sec": round(min(15, num_frames - 1) / fps, 2),
                "timestamp_str": "00:00 - 00:01",
            })

        # Process in batches
        windows_results: List[Dict[str, Any]] = []
        batch_size = max(1, self.batch_size)

        for b_start in range(0, len(window_batches), batch_size):
            b_end = min(b_start + batch_size, len(window_batches))
            curr_window_group = window_batches[b_start:b_end]

            tensors = [self.preprocess_window(w) for w in curr_window_group]
            batch_tensor = torch.stack(tensors, dim=0).to(self.device)  # (B, 3, 16, 112, 112)

            with torch.no_grad():
                logits = self.model(batch_tensor)
                probs = torch.softmax(logits, dim=1).cpu().numpy()

            for i, p_arr in enumerate(probs):
                w_meta = window_metadata[b_start + i]
                pred_idx = int(np.argmax(p_arr))
                pred_label = self.label_map.get(pred_idx, "Unknown")

                score_dict = {
                    "Normal": round(float(p_arr[self.inv_label_map.get("Normal", 0)]), 4),
                    "Violence": round(float(p_arr[self.inv_label_map.get("Violence", 1)]), 4),
                    "Weaponized": round(float(p_arr[self.inv_label_map.get("Weaponized", 2)]), 4),
                }

                windows_results.append({
                    **w_meta,
                    "predicted_class": pred_label,
                    "confidence": round(float(p_arr[pred_idx]), 4),
                    "scores": score_dict,
                })

        # Video-level aggregation
        # Compute mean scores across all windows and max scores across windows
        mean_normal = float(np.mean([w["scores"]["Normal"] for w in windows_results]))
        mean_violence = float(np.mean([w["scores"]["Violence"] for w in windows_results]))
        mean_weaponized = float(np.mean([w["scores"]["Weaponized"] for w in windows_results]))

        max_violence = float(np.max([w["scores"]["Violence"] for w in windows_results]))
        max_weaponized = float(np.max([w["scores"]["Weaponized"] for w in windows_results]))

        aggregated_scores = {
            "mean_scores": {
                "Normal": round(mean_normal, 4),
                "Violence": round(mean_violence, 4),
                "Weaponized": round(mean_weaponized, 4),
            },
            "peak_scores": {
                "Violence": round(max_violence, 4),
                "Weaponized": round(max_weaponized, 4),
            },
        }

        # Determine dominant video classification (using mean scores)
        dominant_idx = int(np.argmax([mean_normal, mean_violence, mean_weaponized]))
        dominant_label = ["Normal", "Violence", "Weaponized"][dominant_idx]

        elapsed_sec = round(time.time() - start_time, 3)
        return {
            "model": "R3D-18",
            "device": str(self.device),
            "video_duration_seconds": round(video_duration, 2),
            "total_frames_analyzed": num_frames,
            "windows_count": len(windows_results),
            "inference_duration_seconds": elapsed_sec,
            "dominant_predicted_class": dominant_label,
            "aggregated_scores": aggregated_scores,
            "windows": windows_results,
        }


# Global singleton instance
second_stage_classifier = SecondStageIncidentClassifier()
