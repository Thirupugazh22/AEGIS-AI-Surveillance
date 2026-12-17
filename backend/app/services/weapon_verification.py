"""Run primary weapon detection and spatially associate helper evidence."""

from math import hypot
from typing import Any, Dict, List, Optional, Sequence, Tuple


Box = Sequence[float]


def _box_iou(a: Box, b: Box) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - intersection
    return intersection / union if union > 0 else 0.0


def _spatial_match(primary_box: Box, secondary_box: Box) -> Optional[Tuple[float, str]]:
    """Match overlapping boxes, or close box centers for differently sized boxes."""
    iou = _box_iou(primary_box, secondary_box)
    if iou >= 0.10:
        return iou, "overlap"

    primary_center = ((primary_box[0] + primary_box[2]) / 2, (primary_box[1] + primary_box[3]) / 2)
    secondary_center = ((secondary_box[0] + secondary_box[2]) / 2, (secondary_box[1] + secondary_box[3]) / 2)
    distance = hypot(primary_center[0] - secondary_center[0], primary_center[1] - secondary_center[1])
    primary_diagonal = hypot(primary_box[2] - primary_box[0], primary_box[3] - primary_box[1])
    secondary_diagonal = hypot(secondary_box[2] - secondary_box[0], secondary_box[3] - secondary_box[1])
    proximity_limit = 0.25 * max(primary_diagonal, secondary_diagonal)
    if proximity_limit > 0 and distance <= proximity_limit:
        return 0.10 * (1 - distance / proximity_limit), "proximity"
    return None


def _result_detections(result: Any) -> List[Dict[str, Any]]:
    detections: List[Dict[str, Any]] = []
    if result.boxes is None:
        return detections

    for box in result.boxes:
        class_id = int(box.cls[0].item())
        coords = [float(value) for value in box.xyxy[0].tolist()]
        detections.append({
            "class_id": class_id,
            "label": result.names[class_id],
            "confidence": float(box.conf[0].item()),
            "box": coords,
        })
    return detections


def infer_weapon_verification(
    source: Any,
    primary_model: Any,
    secondary_model: Any,
    device: str,
    confidence: float = 0.30,
) -> Dict[str, Any]:
    """Infer on both models, retaining primary labels and all helper outputs."""
    primary_result = primary_model.predict(
        source=source, conf=confidence, device=device, verbose=False
    )[0]
    secondary_result = secondary_model.predict(
        source=source, conf=confidence, device=device, verbose=False
    )[0]
    primary = _result_detections(primary_result)
    secondary = _result_detections(secondary_result)

    for detection in primary:
        detection["secondary_confirmation"] = None
    for detection in secondary:
        detection["matched_primary_index"] = None
        detection["spatial_match"] = None

    # Greedily take the best spatial matches, enforcing one-to-one association.
    pairs = []
    for primary_index, primary_detection in enumerate(primary):
        for secondary_index, secondary_detection in enumerate(secondary):
            match = _spatial_match(primary_detection["box"], secondary_detection["box"])
            if match is not None:
                score, relation = match
                pairs.append((score, primary_index, secondary_index, relation))

    used_primary, used_secondary = set(), set()
    for _, primary_index, secondary_index, relation in sorted(pairs, reverse=True):
        if primary_index in used_primary or secondary_index in used_secondary:
            continue
        primary_detection = primary[primary_index]
        secondary_detection = secondary[secondary_index]
        confirmation = {
            "class_id": secondary_detection["class_id"],
            "label": secondary_detection["label"],
            "confidence": secondary_detection["confidence"],
            "box": secondary_detection["box"],
            "spatial_match": relation,
        }
        primary_detection["secondary_confirmation"] = confirmation
        secondary_detection["matched_primary_index"] = primary_index
        secondary_detection["spatial_match"] = relation
        used_primary.add(primary_index)
        used_secondary.add(secondary_index)

    return {
        "primary_detections": primary,
        "secondary_evidence": secondary,
        "primary_result": primary_result,
        "secondary_result": secondary_result,
    }
