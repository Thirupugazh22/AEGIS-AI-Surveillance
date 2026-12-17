"""
Run benchmark on 'police sample.mp4' to verify active tracking, weapon association,
cascade gating, and role-conditioned fusion on realistic surveillance footage.
"""

import time
import os
from app.database.session import SessionLocal
from app.services.video_processor import process_cctv_video
from app.models.session import AnalysisSession, Alert

def run_police_sample_benchmark():
    video_path = "D:/untra backup project/backend/uploads/videos/19f7c5c5-4425-4463-9361-c7ef788e38a6.mp4"
    if not os.path.exists(video_path):
        print(f"Video not found: {video_path}")
        return

    output_dir = "D:/untra backup project/backend/uploads/processed"
    db = SessionLocal()
    session_id = "benchmark-police-sample-02"

    existing = db.query(AnalysisSession).filter(AnalysisSession.id == session_id).first()
    if existing:
        db.delete(existing)
        db.commit()

    session_rec = AnalysisSession(
        id=session_id,
        filename="police sample.mp4",
        original_video_path=video_path,
        status="UPLOADING",
        progress=0,
        stage="Uploaded",
    )
    db.add(session_rec)
    db.commit()

    print(f"=== Starting Benchmark on police sample ({video_path}) ===")
    start_time = time.time()
    process_cctv_video(session_id, video_path, output_dir, db)
    elapsed = time.time() - start_time

    db.refresh(session_rec)
    alerts = db.query(Alert).filter(Alert.session_id == session_id).all()

    print(f"\n--- POLICE SAMPLE BENCHMARK RESULTS ---")
    print(f"Session Status: {session_rec.status}")
    print(f"Total Frames Processed: {session_rec.total_frames}")
    print(f"Total Elapsed Time: {elapsed:.2f} seconds")
    print(f"Pipeline FPS: {session_rec.total_frames / max(elapsed, 0.001):.2f}")
    print(f"People Tracked: {session_rec.people_count}")
    print(f"Weapons Tracked: {session_rec.weapon_count}")
    print(f"Alerts Generated: {len(alerts)}")

    for i, a in enumerate(alerts[:5]):
        print(f"Alert {i+1}: ID={a.alert_id_str}, Severity={a.severity}, Title={a.event_name}, Status={a.status}, Conf={a.confidence:.2f}")
        if a.evidence_json:
            print(f"  Role: {a.evidence_json.get('role')}, Weapon: {a.evidence_json.get('weapon')}, Subtype: {a.evidence_json.get('behavior_subtype')}")
            print(f"  Reasons: {a.evidence_json.get('reasons')}")
            if "cascade_stats" in a.evidence_json:
                print(f"  Cascade Stats: {a.evidence_json['cascade_stats']}")

    db.close()

if __name__ == "__main__":
    run_police_sample_benchmark()
