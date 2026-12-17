# Weapon Detection Dataset

Stores image data and annotation labels formatted for object detection models (e.g., YOLO format).

## Layout
- `raw/`: Unprocessed imagery and raw source annotations.
- `processed/`: Intermediate normalized or augmented dataset files.
- `train/`: Training images (`images/`) and bounding box annotations (`labels/`).
- `val/`: Validation images (`images/`) and bounding box annotations (`labels/`).
- `test/`: Benchmark test set images (`images/`) and labels (`labels/`).
