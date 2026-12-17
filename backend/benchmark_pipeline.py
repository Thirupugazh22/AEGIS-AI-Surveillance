"""
Benchmark script comparing video pipeline processing:
Measures frames processed, cascade activations, inference calls, execution time, and FPS.
"""

import time
import os
from pathlib import Path
from app.database.session import SessionLocal
from app.services.video_processor import process_cctv_video
from app.models.session import AnalysisSession, Alert

def run_benchmark():
    video_path = "D:/untra backup project/test_phase5_video.mp4"
    if not os.path.exists(video_path):
        print(f"Benchmark video not found: {video_path}")
        return

    output_dir = "D:/untra backup project/backend/uploads/processed"
    db = SessionLocal()
    session_id = "benchmark-novelties-test-01"

    # Clean existing session if present
    existing = db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()
    if existing:
        db.delete(existing)
        db.commit()

    session_rec = AnalysisSession(
        id=session_id,
        filename="test_phase5_video.mp4",
        original_video_path=video_path,
        status="UPLOADING",
        progress=0,
        stage="Uploaded",
    )
    db.add(session_rec)
    db.commit()

    print(f"=== Starting Benchmark on {video_path} ===")
    start_time = time.time()
    process_cctv_video(session_id, video_path, output_dir, db)
    elapsed = time.time() - start_time

    db.refresh(session_rec)
    alerts = db.query(Alert).filter(Alert.session_id == session_id).all()

    print(f"\n--- BENCHMARK RESULTS ---")
    print(f"Session Status: {session_rec.status}")
    print(f"Total Frames Processed: {session_rec.total_frames}")
    print(f"Total Elapsed Time: {elapsed:.2f} seconds")
    print(f"Average Pipeline FPS: {session_rec.total_frames / max(elapsed, 0.001):.2f}")
    print(f"People Count Tracked: {session_rec.people_count}")
    print(f"Weapons Count Tracked: {session_rec.weapon_count}")
    print(f"Alerts Generated: {len(alerts)}")

    for i, a in enumerate(alerts):
        print(f"Alert {i+1}: ID={a.alert_id_str}, Severity={a.severity}, Title={a.event_name}, Status={a.status}, Conf={a.confidence:.2f}")
        if a.evidence_json:
            print(f"  Evidence Keys: {list(a.evidence_json.keys())}")
            if "cascade_stats" in a.evidence_json:
                print(f"  Cascade Controller Stats: {a.evidence_json['cascade_stats']}")

    db.close()

if __name__ == "__main__":
    run_benchmark()
