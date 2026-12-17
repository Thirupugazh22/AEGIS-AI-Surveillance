"""
AEGIS Surveillance - Model Manager Singleton
============================================
Unified single-instance manager that loads and caches:
  1. Role Detection Model   (models_storage/role_detection/role detection.pt)
  2. Primary Weapon Model   (models_storage/weapon_detection/best.pt)
  3. Secondary Weapon Model (models_storage/weapon_detection/best_2.pt)
  4. ST-GCN Behavior Model  (models_storage/behavior_detection/cctv_stgcn_best.pth)
  5. Pose Keypoint Model    (yolov8n-pose.pt)

Guarantees models are loaded ONCE (lazy / startup) with automatic CUDA/CPU fallback.
"""

import torch
from pathlib import Path
from typing import Dict, Any, Optional
from ultralytics import YOLO
from app.services.stgcn_model import load_stgcn_checkpoint, STGCN

# Resolve Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
ROLE_MODEL_PATH = PROJECT_ROOT / "models_storage" / "role_detection" / "role detection.pt"
PRIMARY_WEAPON_MODEL_PATH = PROJECT_ROOT / "models_storage" / "weapon_detection" / "best.pt"
SECONDARY_WEAPON_MODEL_PATH = PROJECT_ROOT / "models_storage" / "weapon_detection" / "best_2.pt"
STGCN_MODEL_PATH = PROJECT_ROOT / "models_storage" / "behavior_detection" / "cctv_stgcn_best.pth"


class ModelManager:
    _instance: Optional["ModelManager"] = None

    def __new__(cls) -> "ModelManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._initialized = True
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"[ModelManager] Initializing models on device: {self.device}")

        self._role_model: Optional[YOLO] = None
        self._primary_weapon_model: Optional[YOLO] = None
        self._secondary_weapon_model: Optional[YOLO] = None
        self._stgcn_model: Optional[STGCN] = None
        self._pose_model: Optional[YOLO] = None

    def load_all_models(self) -> Dict[str, Any]:
        """Pre-loads all trained AI models into memory."""
        self.get_role_model()
        self.get_primary_weapon_model()
        self.get_secondary_weapon_model()
        self.get_stgcn_model()
        self.get_pose_model()
        return self.get_summary()

    def get_device_str(self) -> str:
        if self.device.type == "cuda":
            return f"CUDA ({torch.cuda.get_device_name(0)})"
        return "CPU"

    def get_role_model(self) -> YOLO:
        if self._role_model is None:
            if not ROLE_MODEL_PATH.exists():
                raise FileNotFoundError(f"Role model weights not found at: {ROLE_MODEL_PATH}")
            print(f"[ModelManager] Loading Role Detection YOLO from {ROLE_MODEL_PATH.name}...")
            self._role_model = YOLO(str(ROLE_MODEL_PATH))
        return self._role_model

    def get_primary_weapon_model(self) -> YOLO:
        if self._primary_weapon_model is None:
            if not PRIMARY_WEAPON_MODEL_PATH.is_file():
                raise FileNotFoundError(f"Primary weapon model weights not found at: {PRIMARY_WEAPON_MODEL_PATH}")
            self._primary_weapon_model = YOLO(str(PRIMARY_WEAPON_MODEL_PATH))
            print(
                "[ModelManager] Primary weapon model loaded: "
                f"path={PRIMARY_WEAPON_MODEL_PATH}; classes={self._primary_weapon_model.names}; "
                f"inference_device={self.get_device_str()}"
            )
        return self._primary_weapon_model

    def get_secondary_weapon_model(self) -> YOLO:
        if self._secondary_weapon_model is None:
            if not SECONDARY_WEAPON_MODEL_PATH.is_file():
                raise FileNotFoundError(f"Secondary weapon model weights not found at: {SECONDARY_WEAPON_MODEL_PATH}")
            self._secondary_weapon_model = YOLO(str(SECONDARY_WEAPON_MODEL_PATH))
            print(
                "[ModelManager] Secondary weapon model loaded: "
                f"path={SECONDARY_WEAPON_MODEL_PATH}; classes={self._secondary_weapon_model.names}; "
                f"inference_device={self.get_device_str()}"
            )
        return self._secondary_weapon_model

    def get_weapon_model(self) -> YOLO:
        """Backward-compatible accessor; the primary model remains authoritative."""
        return self.get_primary_weapon_model()

    def get_stgcn_model(self) -> STGCN:
        if self._stgcn_model is None:
            if not STGCN_MODEL_PATH.exists():
                raise FileNotFoundError(f"ST-GCN model weights not found at: {STGCN_MODEL_PATH}")
            print(f"[ModelManager] Loading CCTV ST-GCN model from {STGCN_MODEL_PATH.name}...")
            self._stgcn_model = load_stgcn_checkpoint(str(STGCN_MODEL_PATH), self.device)
        return self._stgcn_model

    def get_pose_model(self) -> YOLO:
        if self._pose_model is None:
            print(f"[ModelManager] Loading YOLOv8 Pose Estimator (yolov8n-pose.pt)...")
            self._pose_model = YOLO("yolov8n-pose.pt")
        return self._pose_model

    def get_second_stage_model(self):
        from app.services.incident_classifier import second_stage_classifier
        return second_stage_classifier.load_model()

    def get_summary(self) -> Dict[str, Any]:
        role_m = self.get_role_model()
        primary_weapon_m = self.get_primary_weapon_model()
        secondary_weapon_m = self.get_secondary_weapon_model()
        stgcn_m = self.get_stgcn_model()

        return {
            "device": self.get_device_str(),
            "role_detection": {
                "classes": role_m.names,
                "loaded": self._role_model is not None,
                "model_path": str(ROLE_MODEL_PATH),
            },
            "weapon_detection": {
                "classes": primary_weapon_m.names,
                "loaded": self._primary_weapon_model is not None,
                "model_path": str(PRIMARY_WEAPON_MODEL_PATH),
            },
            "primary_weapon_detection": {
                "classes": primary_weapon_m.names,
                "loaded": self._primary_weapon_model is not None,
                "model_path": str(PRIMARY_WEAPON_MODEL_PATH),
            },
            "secondary_weapon_verification": {
                "classes": secondary_weapon_m.names,
                "loaded": self._secondary_weapon_model is not None,
                "model_path": str(SECONDARY_WEAPON_MODEL_PATH),
            },
            "behavior_detection": {
                "classes": stgcn_m.BEHAVIOR_CLASSES,
                "loaded": self._stgcn_model is not None,
                "model_path": str(STGCN_MODEL_PATH),
            },
            "pose_estimation": {
                "loaded": self._pose_model is not None,
                "keypoints": 17,
            }
        }


# Global Singleton instance
model_manager = ModelManager()
