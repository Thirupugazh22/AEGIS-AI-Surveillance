"""
Weapon Detection Training Pipeline
====================================
Project  : AI-Powered Crime Surveillance System
Module   : Weapon Detection — Phase 2
Model    : YOLOv8n (Ultralytics)
Author   : Senior CV / MLOps Engineer

Usage
-----
    python train_weapon.py              # full training run
    python train_weapon.py --resume     # resume from last.pt
    python train_weapon.py --verify     # environment check only (no training)

All outputs are written under:
    experiments/weapon_detection/runs/

best.pt is automatically copied to:
    models_storage/weapon_detection/best.pt
"""

import argparse
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Resolve project root (3 levels up from this script)
# experiments/weapon_detection/train_weapon.py → project root
# ---------------------------------------------------------------------------
SCRIPT_DIR   = Path(__file__).resolve().parent                 # experiments/weapon_detection/
EXPERIMENTS_DIR = SCRIPT_DIR                                   # same
PROJECT_ROOT = SCRIPT_DIR.parent.parent                        # project root

DATA_YAML         = PROJECT_ROOT / "datasets" / "weapon_detection" / "data.yaml"
TRAIN_IMAGES_DIR  = PROJECT_ROOT / "datasets" / "weapon_detection" / "train" / "images"
TRAIN_LABELS_DIR  = PROJECT_ROOT / "datasets" / "weapon_detection" / "train" / "labels"
VAL_IMAGES_DIR    = PROJECT_ROOT / "datasets" / "weapon_detection" / "val"   / "images"
VAL_LABELS_DIR    = PROJECT_ROOT / "datasets" / "weapon_detection" / "val"   / "labels"
RUNS_DIR          = SCRIPT_DIR / "runs"
MODELS_STORAGE    = PROJECT_ROOT / "models_storage" / "weapon_detection"
LOG_DIR           = PROJECT_ROOT / "logs" / "training"
LOG_FILE          = LOG_DIR / "training.log"

# ---------------------------------------------------------------------------
# Training hyper-parameters
# ---------------------------------------------------------------------------
CONFIG = {
    "model"    : "yolov8n.pt",
    "data"     : str(DATA_YAML),
    "imgsz"    : 640,
    "epochs"   : 100,
    "batch"    : 16,
    "workers"  : 4,
    "optimizer": "auto",
    "patience" : 20,           # early stopping
    "project"  : str(RUNS_DIR),
    "name"     : "weapon_detection_v1",
    "exist_ok" : True,
    "plots"    : True,          # saves all metric graphs
    "save"     : True,
    "save_period": 10,          # checkpoint every N epochs
    "val"      : True,
    "verbose"  : True,
}


# ===========================================================================
# Logging helper
# ===========================================================================
def log(msg: str, also_print: bool = True):
    """Append a timestamped message to training.log and optionally print it."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    if also_print:
        print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


# ===========================================================================
# Environment verification
# ===========================================================================
def verify_environment() -> bool:
    """
    Check all pre-conditions before training starts.
    Returns True if everything is ready, False otherwise.
    """
    import torch
    import yaml

    print("\n" + "=" * 60)
    print("  ENVIRONMENT VERIFICATION")
    print("=" * 60)

    hard_ok  = True   # dataset / model — must pass before training
    warnings = []     # advisory only (e.g. no GPU)

    def check(label: str, condition: bool, detail: str = "", warn_only: bool = False):
        nonlocal hard_ok
        if condition:
            status = "[OK]  "
        else:
            status = "[WARN]" if warn_only else "[FAIL]"
        msg = f"  {status}  {label}"
        if detail:
            msg += f"  ({detail})"
        print(msg)
        if not condition:
            if warn_only:
                warnings.append(label)
            else:
                hard_ok = False

    # --- dataset files (hard requirements) ---
    check("data.yaml exists",     DATA_YAML.exists(),        str(DATA_YAML))
    check("train/images/ exists", TRAIN_IMAGES_DIR.exists(), str(TRAIN_IMAGES_DIR))
    check("train/labels/ exists", TRAIN_LABELS_DIR.exists(), str(TRAIN_LABELS_DIR))
    check("val/images/ exists",   VAL_IMAGES_DIR.exists(),   str(VAL_IMAGES_DIR))
    check("val/labels/ exists",   VAL_LABELS_DIR.exists(),   str(VAL_LABELS_DIR))

    # --- label files present (hard) ---
    label_files = list(TRAIN_LABELS_DIR.glob("*.txt")) if TRAIN_LABELS_DIR.exists() else []
    check("Train labels present", len(label_files) > 0,
          f"{len(label_files)} .txt files found")

    # --- CUDA (advisory warning — CPU fallback is supported) ---
    cuda_ok = torch.cuda.is_available()
    check("CUDA / GPU available", cuda_ok,
          "GPU found" if cuda_ok else "no GPU -- will use CPU (slower but functional)",
          warn_only=True)
    if cuda_ok:
        gpu_name = torch.cuda.get_device_name(0)
        check("GPU name",    True, gpu_name)
        check("CUDA version", True, torch.version.cuda)

    # --- YOLOv8n model (hard) ---
    try:
        from ultralytics import YOLO
        _ = YOLO("yolov8n.pt")
        check("YOLOv8n model ready", True, "yolov8n.pt downloaded / cached")
    except Exception as exc:
        check("YOLOv8n model ready", False, str(exc))

    # --- data.yaml parse (hard) ---
    if DATA_YAML.exists():
        with open(DATA_YAML, encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh)
        nc = len(cfg.get("names", {}))
        check("data.yaml valid", nc > 0,
              f"{nc} classes: {list(cfg.get('names', {}).values())}")

    print("=" * 60)
    if hard_ok and not warnings:
        print("  [READY]  All checks passed -- ready to train.")
    elif hard_ok:
        print("  [READY]  Core checks passed -- training can proceed (with warnings above).")
    else:
        print("  [ERROR]  Critical checks failed -- fix issues before training.")
    print("=" * 60 + "\n")

    return hard_ok


# ===========================================================================
# Training
# ===========================================================================
def train(resume: bool = False):
    """Launch the YOLOv8n training run."""
    import torch
    from ultralytics import YOLO

    # --- determine device ---
    if torch.cuda.is_available():
        device = 0                               # first GPU
        gpu_name = torch.cuda.get_device_name(0)
        amp = True                               # mixed precision
    else:
        device = "cpu"
        gpu_name = "N/A (CPU)"
        amp = False

    start_time = datetime.now()
    log("=" * 60)
    log("  WEAPON DETECTION TRAINING — STARTED")
    log("=" * 60)
    log(f"  Start time   : {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"  Dataset      : {DATA_YAML}")
    log(f"  Model        : {CONFIG['model']}")
    log(f"  Device       : {device}  ({gpu_name})")
    log(f"  Image size   : {CONFIG['imgsz']}")
    log(f"  Epochs       : {CONFIG['epochs']}")
    log(f"  Batch size   : {CONFIG['batch']}")
    log(f"  Mixed prec.  : {amp}")
    log(f"  Output dir   : {RUNS_DIR}")
    log("=" * 60)

    # --- load model ---
    RUNS_DIR.mkdir(parents=True, exist_ok=True)

    if resume:
        resume_weights = RUNS_DIR / CONFIG["name"] / "weights" / "last.pt"
        if not resume_weights.exists():
            log(f"ERROR: last.pt not found at {resume_weights}. Cannot resume.")
            sys.exit(1)
        log(f"Resuming from: {resume_weights}")
        model = YOLO(str(resume_weights))
    else:
        model = YOLO(CONFIG["model"])

    # --- train ---
    results = model.train(
        data      = CONFIG["data"],
        imgsz     = CONFIG["imgsz"],
        epochs    = CONFIG["epochs"],
        batch     = CONFIG["batch"],
        workers   = CONFIG["workers"],
        optimizer = CONFIG["optimizer"],
        patience  = CONFIG["patience"],
        project   = CONFIG["project"],
        name      = CONFIG["name"],
        exist_ok  = CONFIG["exist_ok"],
        plots     = CONFIG["plots"],
        save      = CONFIG["save"],
        save_period = CONFIG["save_period"],
        val       = CONFIG["val"],
        verbose   = CONFIG["verbose"],
        device    = device,
        amp       = amp,
        resume    = resume,
        # TensorBoard is auto-enabled by Ultralytics when tensorboard is installed
    )

    end_time = datetime.now()
    duration = end_time - start_time

    # --- extract final metrics ---
    try:
        metrics = results.results_dict
        map50    = metrics.get("metrics/mAP50(B)",    "N/A")
        map50_95 = metrics.get("metrics/mAP50-95(B)", "N/A")
        precision = metrics.get("metrics/precision(B)", "N/A")
        recall    = metrics.get("metrics/recall(B)",    "N/A")
    except Exception:
        map50 = map50_95 = precision = recall = "N/A"

    log("=" * 60)
    log("  TRAINING COMPLETE")
    log(f"  End time     : {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"  Duration     : {str(duration).split('.')[0]}")
    log(f"  mAP@0.5      : {map50}")
    log(f"  mAP@0.5:0.95 : {map50_95}")
    log(f"  Precision    : {precision}")
    log(f"  Recall       : {recall}")
    log("=" * 60)

    # --- copy best.pt to models_storage ---
    best_src = RUNS_DIR / CONFIG["name"] / "weights" / "best.pt"
    if best_src.exists():
        MODELS_STORAGE.mkdir(parents=True, exist_ok=True)
        best_dst = MODELS_STORAGE / "best.pt"
        shutil.copy2(str(best_src), str(best_dst))
        log(f"[DONE]  best.pt copied -> {best_dst}")
    else:
        log("[WARN]  best.pt not found -- check training output.")

    log("  All artefacts saved under:")
    log(f"    {RUNS_DIR / CONFIG['name']}")
    log("=" * 60 + "\n")

    return results


# ===========================================================================
# Entry point
# ===========================================================================
def parse_args():
    parser = argparse.ArgumentParser(
        description="YOLOv8n Weapon Detection Training Pipeline"
    )
    parser.add_argument(
        "--verify", action="store_true",
        help="Run environment verification only — do NOT start training."
    )
    parser.add_argument(
        "--resume", action="store_true",
        help="Resume training from experiments/weapon_detection/runs/<name>/weights/last.pt"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    if args.verify:
        # verification-only mode
        ok = verify_environment()
        sys.exit(0 if ok else 1)

    # Always verify before training
    ok = verify_environment()
    if not ok:
        print("[ERROR]  Verification failed. Fix issues and retry.")
        sys.exit(1)

    train(resume=args.resume)
