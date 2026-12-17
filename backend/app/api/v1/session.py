"""
AEGIS Surveillance - Video Analysis Session API Endpoints
==========================================================
Provides APIs for uploading CCTV videos, polling processing progress,
fetching detailed analysis results, and querying detection history.
"""

import os
import uuid
import threading
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session

from app.database.session import get_db, SessionLocal
from app.models.session import AnalysisSession, TrackedPerson, WeaponEvent, BehaviorEvent, Alert
from app.services.video_processor import process_cctv_video

router = APIRouter()


def _serialize_weapon_event(weapon_event):
    """Keep the legacy box array while exposing new verification evidence."""
    box_payload = weapon_event.box_json
    verification = box_payload if isinstance(box_payload, dict) else {}
    return {
        "id": weapon_event.id,
        "track_id": weapon_event.track_id,
        "weapon_class": weapon_event.weapon_class,
        "confidence": weapon_event.confidence,
        "frame_number": weapon_event.frame_number,
        "timestamp": weapon_event.timestamp_str,
        "box": verification.get("box", box_payload),
        "secondary_confirmation": verification.get("secondary_confirmation"),
        "secondary_evidence": verification.get("secondary_evidence"),
        "detection_source": verification.get("source", "primary"),
    }

# Directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
ORIGINAL_UPLOAD_DIR = PROJECT_ROOT / "uploads" / "videos"
PROCESSED_UPLOAD_DIR = PROJECT_ROOT / "uploads" / "processed"


@router.post("/upload", summary="Upload CCTV Video for Analysis Session")
async def upload_cctv_video(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Accepts CCTV video upload (MP4, AVI, MOV, MKV) and creates a unique analysis session."""
    valid_exts = [".mp4", ".avi", ".mov", ".mkv"]
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in valid_exts and not file.content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail=f"Unsupported format. Allowed: {', '.join(valid_exts)}")

    session_id = str(uuid.uuid4())
    ORIGINAL_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    saved_filename = f"{session_id}{ext}"
    saved_filepath = ORIGINAL_UPLOAD_DIR / saved_filename

    # Write uploaded video file
    try:
        contents = await file.read()
        with open(saved_filepath, "wb") as f:
            f.write(contents)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save video: {str(e)}")

    # Create Database Session Record
    session_rec = AnalysisSession(
        id=session_id,
        filename=file.filename,
        original_video_path=str(saved_filepath),
        processed_video_path=None,
        status="UPLOADING",
        progress=0,
        stage="Uploaded",
    )
    db.add(session_rec)
    db.commit()
    db.refresh(session_rec)

    # Launch background thread for video processing
    def run_background_pipeline(sid: str, vpath: str, out_dir: str):
        thread_db = SessionLocal()
        try:
            process_cctv_video(sid, vpath, out_dir, thread_db)
        finally:
            thread_db.close()

    bg_thread = threading.Thread(
        target=run_background_pipeline,
        args=(session_id, str(saved_filepath), str(PROCESSED_UPLOAD_DIR)),
        daemon=True,
    )
    bg_thread.start()

    return {
        "success": True,
        "session_id": session_id,
        "filename": file.filename,
        "status": "UPLOADING",
        "message": "CCTV Video uploaded successfully. Analysis session started."
    }


@router.get("/{session_id}/status", summary="Poll Analysis Session Status & Progress")
async def get_session_status(session_id: str, db: Session = Depends(get_db)):
    """Returns real-time processing progress (0-100%) and stage."""
    session = db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    return {
        "session_id": session.id,
        "filename": session.filename,
        "status": session.status,
        "progress": session.progress,
        "stage": session.stage,
        "processed_frames": session.processed_frames,
        "total_frames": session.total_frames,
        "duration_seconds": session.duration_seconds,
        "fps": session.fps,
        "resolution": session.resolution,
    }


@router.get("/{session_id}/results", summary="Fetch Complete Session Analysis Results")
async def get_session_results(session_id: str, db: Session = Depends(get_db)):
    """
    Returns complete results including tracked people, weapons, ST-GCN events, alerts, and video URL.
    
    Includes `incident_confirmation` object containing stage-1 and stage-2 fusion analysis.
    Note on terminology: The second-stage R3D-18 model was trained on classes [Normal, Violence, Weaponized].
    For clarity in surveillance operations, the original 'Weaponized' classification is exposed as 'Aggression'
    in the display payload (`stage2_summary.dominant_class`), distinguishing temporal video aggression
    from localized YOLO object-level weapon bounding box detections. Original model weights and indices
    remain unchanged.
    """
    session = db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    tracked_people = db.query(TrackedPerson).filter(TrackedPerson.session_id == session_id).all()
    weapon_events = db.query(WeaponEvent).filter(WeaponEvent.session_id == session_id).all()
    behavior_events = db.query(BehaviorEvent).filter(BehaviorEvent.session_id == session_id).all()
    alerts = db.query(Alert).filter(Alert.session_id == session_id).all()

    return {
        "session_id": session.id,
        "filename": session.filename,
        "status": session.status,
        "progress": session.progress,
        "stage": session.stage,
        "duration_seconds": session.duration_seconds,
        "fps": session.fps,
        "resolution": session.resolution,
        "processed_video_url": session.processed_video_path,
        "summary": {
            "people_count": session.people_count,
            "weapon_count": session.weapon_count,
            "event_count": session.event_count,
            "alert_count": len(alerts),
        },
        "incident_confirmation": session.incident_confirmation_json,
        "tracked_people": [
            {
                "track_id": p.track_id,
                "role": p.role,
                "role_confidence": p.role_confidence,
                "behavior": p.behavior,
                "behavior_subtype": p.behavior_subtype,
                "behavior_confidence": p.behavior_confidence,
            }
            for p in tracked_people
        ],
        "weapon_events": [
            _serialize_weapon_event(w)
            for w in weapon_events
        ],
        "behavior_events": [
            {
                "id": b.id,
                "track_id": b.track_id,
                "stgcn_prediction": b.stgcn_prediction,
                "kinematic_subtype": b.kinematic_subtype,
                "confidence": b.confidence,
                "timestamp": b.timestamp_str,
                "evidence": b.evidence_json,
            }
            for b in behavior_events
        ],
        "alerts": [
            {
                "id": a.alert_id_str,
                "severity": a.severity,
                "event": a.event_name,
                "weapon": a.weapon_class,
                "behavior_subtype": a.behavior_subtype,
                "camera": a.camera_source,
                "confidence": a.confidence,
                "timestamp": a.timestamp_str,
                "status": a.status,
                "evidence": a.evidence_json,
            }
            for a in alerts
        ],
    }


@router.get("/history", summary="Fetch Historical Analysis Sessions")
async def get_session_history(db: Session = Depends(get_db)):
    """Returns a list of all stored analysis sessions."""
    sessions = db.query(AnalysisSession).order_by(AnalysisSession.created_at.desc()).all()
    return [
        {
            "session_id": s.id,
            "filename": s.filename,
            "status": s.status,
            "duration_seconds": s.duration_seconds,
            "people_count": s.people_count,
            "weapon_count": s.weapon_count,
            "event_count": s.event_count,
            "created_at": s.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "processed_video_url": s.processed_video_path,
        }
        for s in sessions
    ]
