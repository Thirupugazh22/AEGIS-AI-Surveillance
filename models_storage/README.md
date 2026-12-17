# Models Storage Directory

This directory stores trained model weights, checkpoints, exported ONNX/TensorRT artifacts, and model architecture definitions.

## Layout
- `weapon_detection/`: Exported production model weights for weapon detection (e.g. `.pt`, `.onnx`, `.engine`).
- `behavior_detection/`: Trained weights for behavior & action recognition models.
- `checkpoints/`: Intermediate training checkpoints for resuming training runs.
