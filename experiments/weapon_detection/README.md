# Weapon Detection — Training Experiment

## Overview

This experiment trains a **YOLOv8n** object detection model to detect 9 weapon classes from surveillance footage.

**Classes:** Automatic Rifle, Bazooka, Grenade Launcher, Handgun, Knife, Shotgun, SMG, Sniper, Sword.

---

## Quick Start

### 1. First-time setup (verify environment)

```bash
cd experiments/weapon_detection
python train_weapon.py --verify
```

This will check:
- `data.yaml` exists and is valid
- `train/images/` and `train/labels/` are populated
- `val/images/` and `val/labels/` are populated
- GPU / CUDA availability
- YOLOv8n model cached and ready

No training starts during `--verify`.

---

### 2. Start Training

```bash
cd experiments/weapon_detection
python train_weapon.py
```

Training will:
1. Auto-detect GPU (falls back to CPU if none available).
2. Download `yolov8n.pt` weights if not already cached.
3. Train for up to **100 epochs** with early stopping at patience **20**.
4. Save checkpoints every **10 epochs**.
5. Copy `best.pt` to `models_storage/weapon_detection/best.pt` automatically.

---

### 3. Resume Interrupted Training

```bash
cd experiments/weapon_detection
python train_weapon.py --resume
```

Resumes from `runs/weapon_detection_v1/weights/last.pt`.

---

## Expected Output Structure

```
experiments/weapon_detection/
│
├── train_weapon.py              ← Training script
│
└── runs/
    └── weapon_detection_v1/
        ├── weights/
        │   ├── best.pt          ← Best checkpoint (also copied to models_storage/)
        │   └── last.pt          ← Latest checkpoint (used for --resume)
        ├── results.csv          ← Epoch-by-epoch metrics (loss, mAP, P, R)
        ├── results.png          ← Training curves plot
        ├── confusion_matrix.png ← Per-class confusion matrix
        ├── PR_curve.png         ← Precision-Recall curve
        ├── F1_curve.png         ← F1-Confidence curve
        ├── labels.jpg           ← Dataset label distribution
        └── events.out.tfevents  ← TensorBoard log file
```

---

## TensorBoard

To visualise training metrics in real time:

```bash
tensorboard --logdir experiments/weapon_detection/runs
```

Then open `http://localhost:6006` in your browser.

---

## Training Logs

Plain-text log written to:

```
logs/training/training.log
```

Records: start time, end time, device, GPU name, epochs, mAP@0.5, Precision, Recall, duration.

---

## Using best.pt After Training

### Python inference (future integration)

```python
from ultralytics import YOLO

model = YOLO("models_storage/weapon_detection/best.pt")

results = model.predict(
    source="path/to/image.jpg",  # or video, directory, URL, webcam index
    conf=0.5,                    # confidence threshold
    iou=0.45,                    # NMS IoU threshold
    save=True
)
```

### CLI inference

```bash
yolo predict model=models_storage/weapon_detection/best.pt \
             source=path/to/image.jpg \
             conf=0.5
```

---

## Hyper-parameters (train_weapon.py)

| Parameter   | Value       | Notes                            |
|-------------|-------------|----------------------------------|
| Model       | yolov8n     | Nano baseline — fastest training |
| Image size  | 640 × 640   | Standard YOLO input              |
| Epochs      | 100         | Max; early stopping at 20        |
| Batch       | 16          | Reduce to 8 if OOM on GPU        |
| Optimizer   | Auto        | Ultralytics adaptive default     |
| Patience    | 20          | Early stopping patience          |
| Mixed prec. | Auto (AMP)  | Enabled only when CUDA present   |

---

## After Training — Next Steps

| Step | Description |
|------|-------------|
| Phase 2.1 | Evaluate `best.pt` on the test set |
| Phase 2.2 | Export to ONNX / TensorRT for inference |
| Phase 2.3 | Integrate into `ai/weapon_detection/` module |
| Phase 2.4 | Connect to backend inference API endpoint |
