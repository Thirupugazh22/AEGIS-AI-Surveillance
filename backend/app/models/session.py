"""
SQLAlchemy Database ORM Models for AEGIS Analysis Sessions & Detections
========================================================================
Stores video processing sessions, tracked individuals, weapon events,
ST-GCN + Kinematic behavior events, and security alerts.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from app.database.base import Base


class AnalysisSession(Base):
    """Represents a single CCTV Video Analysis Session."""

    __tablename__ = "analysis_sessions"

    id = Column(String(36), primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    original_video_path = Column(String(512), nullable=False)
    processed_video_path = Column(String(512), nullable=True)
    status = Column(String(50), default="UPLOADING", nullable=False)  # UPLOADING, PROCESSING, COMPLETED, FAILED
    progress = Column(Integer, default=0, nullable=False)  # 0 to 100%
    stage = Column(String(100), default="Uploaded", nullable=False)
    duration_seconds = Column(Float, default=0.0, nullable=False)
    fps = Column(Float, default=30.0, nullable=False)
    resolution = Column(String(50), default="1080p", nullable=False)
    total_frames = Column(Integer, default=0, nullable=False)
    processed_frames = Column(Integer, default=0, nullable=False)

    people_count = Column(Integer, default=0, nullable=False)  # Unique tracked people
    weapon_count = Column(Integer, default=0, nullable=False)
    event_count = Column(Integer, default=0, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    incident_confirmation_json = Column(JSON, nullable=True)

    # Relationships
    tracked_people = relationship("TrackedPerson", back_populates="session", cascade="all, delete-orphan")
    weapon_events = relationship("WeaponEvent", back_populates="session", cascade="all, delete-orphan")
    behavior_events = relationship("BehaviorEvent", back_populates="session", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="session", cascade="all, delete-orphan")


class TrackedPerson(Base):
    """Represents a unique tracked person across frames in a video session."""

    __tablename__ = "tracked_people"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("analysis_sessions.id"), nullable=False, index=True)
    track_id = Column(Integer, nullable=False)
    role = Column(String(50), default="Civilian", nullable=False)  # Police, Chef, Watchman, Thief, Civilian
    role_confidence = Column(Float, default=0.0, nullable=False)
    behavior = Column(String(100), default="Normal / Walking", nullable=False)
    behavior_subtype = Column(String(100), default="Normal / Walking", nullable=False)
    behavior_confidence = Column(Float, default=0.0, nullable=False)
    has_weapon = Column(Integer, default=0, nullable=False)
    weapon_class = Column(String(50), default="None", nullable=False)

    session = relationship("AnalysisSession", back_populates="tracked_people")


class WeaponEvent(Base):
    """Records a specific weapon detection event in a video frame."""

    __tablename__ = "weapon_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("analysis_sessions.id"), nullable=False, index=True)
    track_id = Column(Integer, nullable=True)  # Associated person ID if IoU matched
    weapon_class = Column(String(50), nullable=False)
    confidence = Column(Float, nullable=False)
    frame_number = Column(Integer, nullable=False)
    timestamp_str = Column(String(20), nullable=False)  # e.g., "00:18"
    box_json = Column(JSON, nullable=True)

    session = relationship("AnalysisSession", back_populates="weapon_events")


class BehaviorEvent(Base):
    """Records an ST-GCN + Kinematic Behavior detection event."""

    __tablename__ = "behavior_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("analysis_sessions.id"), nullable=False, index=True)
    track_id = Column(Integer, nullable=False)
    stgcn_prediction = Column(String(50), nullable=False)  # "Normal / Walking" vs "Abnormal / Security Incident"
    kinematic_subtype = Column(String(100), nullable=False)  # "Falling", "Staggering", "Aggressive Behaviour", etc.
    confidence = Column(Float, nullable=False)
    frame_number = Column(Integer, nullable=False)
    timestamp_str = Column(String(20), nullable=False)
    evidence_json = Column(JSON, nullable=True)

    session = relationship("AnalysisSession", back_populates="behavior_events")


class Alert(Base):
    """Security Alerts generated via Context Fusion Engine."""

    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("analysis_sessions.id"), nullable=False, index=True)
    alert_id_str = Column(String(50), nullable=False)  # e.g., "ALT-9082"
    severity = Column(String(20), nullable=False)  # INFO, LOW, MEDIUM, HIGH, CRITICAL
    event_name = Column(String(255), nullable=False)
    weapon_class = Column(String(50), default="None", nullable=False)
    behavior_subtype = Column(String(100), default="Normal / Walking", nullable=False)
    camera_source = Column(String(255), default="Uploaded CCTV Feed", nullable=False)
    confidence = Column(Float, nullable=False)
    timestamp_str = Column(String(20), nullable=False)
    status = Column(String(50), default="Pending", nullable=False)  # Pending, Acknowledged, Reviewed, Resolved
    evidence_json = Column(JSON, nullable=True)

    session = relationship("AnalysisSession", back_populates="alerts")
