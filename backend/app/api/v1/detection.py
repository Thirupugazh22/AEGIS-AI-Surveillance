import io
import base64
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from PIL import Image
import numpy as np
import cv2
from app.services.model_manager import model_manager
from app.services.weapon_verification import infer_weapon_verification

router = APIRouter()

@router.post("/predict", summary="Run YOLO Weapon Detection on Uploaded Image")
async def detect_weapon(
    file: UploadFile = File(...),
    conf_threshold: float = Form(0.25)
):
    """
    Accepts an uploaded image file and optional confidence threshold.
    Runs YOLOv8 detection and returns bounding boxes, labels, confidence scores, and annotated base64 image.
    """
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image.")

    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")
        img_np = np.array(image)
        width, height = image.size
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid image file: {str(e)}")

    # Run inference
    try:
        fusion = infer_weapon_verification(
            source=img_np,
            primary_model=model_manager.get_primary_weapon_model(),
            secondary_model=model_manager.get_secondary_weapon_model(),
            device=str(model_manager.device),
            confidence=conf_threshold,
        )
        detections = fusion["primary_detections"]
        secondary_evidence = fusion["secondary_evidence"]

        for detection in detections + secondary_evidence:
            detection["confidence"] = round(detection["confidence"], 4)
            detection["box"] = [round(coord, 2) for coord in detection["box"]]
            detection["normalized_box"] = [
                round(detection["box"][0] / width, 4),
                round(detection["box"][1] / height, 4),
                round(detection["box"][2] / width, 4),
                round(detection["box"][3] / height, 4),
            ]
        for detection in detections:
            detection["is_weapon"] = True
            detection["is_person"] = False
            if detection["secondary_confirmation"] is not None:
                detection["secondary_confirmation"]["confidence"] = round(
                    detection["secondary_confirmation"]["confidence"], 4
                )
                detection["secondary_confirmation"]["box"] = [
                    round(coord, 2) for coord in detection["secondary_confirmation"]["box"]
                ]
        for evidence in secondary_evidence:
            evidence["is_weapon"] = True
            evidence["is_person"] = False

        unmatched_evidence_count = sum(
            1 for item in secondary_evidence if item["matched_primary_index"] is None
        )

        # Render annotated frame as Base64
        annotated_bgr = fusion["primary_result"].plot()
        for evidence in secondary_evidence:
            x1, y1, x2, y2 = map(int, evidence["box"])
            cv2.rectangle(annotated_bgr, (x1, y1), (x2, y2), (0, 191, 255), 2)
            tag = f"SECONDARY {evidence['label']} {int(evidence['confidence'] * 100)}%"
            cv2.putText(annotated_bgr, tag, (x1, max(16, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 191, 255), 2)
        annotated_rgb = annotated_bgr[:, :, ::-1]
        annotated_pil = Image.fromarray(annotated_rgb)
        
        buffered = io.BytesIO()
        annotated_pil.save(buffered, format="JPEG", quality=85)
        base64_image = base64.b64encode(buffered.getvalue()).decode("utf-8")

        return {
            "success": True,
            "filename": file.filename,
            "image_dimensions": {"width": width, "height": height},
            "summary": {
                "total_objects": len(detections) + unmatched_evidence_count,
                "weapons_count": len(detections),
                "persons_count": 0,
                "secondary_evidence_count": len(secondary_evidence),
                "status": "CRITICAL" if detections else ("WARNING" if secondary_evidence else "NORMAL")
            },
            "detections": detections,
            "secondary_weapon_evidence": secondary_evidence,
            "annotated_image": f"data:image/jpeg;base64,{base64_image}"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Detection failed: {str(e)}")
