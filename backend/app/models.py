from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db import Base

class Camera(Base):
    __tablename__ = "cameras"

    id = Column(String, primary_key=True, index=True)  # e.g., "CAM1", "CAM2"
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)

    tracks = relationship("Track", back_populates="camera")
    detections = relationship("Detection", back_populates="camera")
    events = relationship("Event", back_populates="camera")

class Track(Base):
    __tablename__ = "tracks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    camera_id = Column(String, ForeignKey("cameras.id"), nullable=False)
    track_id = Column(Integer, nullable=False)  # Local tracking ID from ByteTrack
    global_visitor_id = Column(String, nullable=False)  # Cross-camera associated ID
    label = Column(String, nullable=False)  # "staff" or "customer"
    start_time = Column(Float, nullable=False)  # Video relative start timestamp (seconds)
    end_time = Column(Float, nullable=False)    # Video relative end timestamp (seconds)
    created_at = Column(DateTime, default=datetime.utcnow)

    camera = relationship("Camera", back_populates="tracks")
    detections = relationship(
        "Detection",
        primaryjoin="and_(Track.camera_id==Detection.camera_id, Track.track_id==Detection.track_id)",
        foreign_keys="[Detection.camera_id, Detection.track_id]",
        back_populates="track_relation",
        viewonly=True
    )

class Detection(Base):
    __tablename__ = "detections"

    id = Column(Integer, primary_key=True, autoincrement=True)
    camera_id = Column(String, ForeignKey("cameras.id"), nullable=False)
    track_id = Column(Integer, nullable=False)
    frame_idx = Column(Integer, nullable=False)
    timestamp = Column(Float, nullable=False)  # Video relative timestamp (seconds)
    x1 = Column(Float, nullable=False)
    y1 = Column(Float, nullable=False)
    x2 = Column(Float, nullable=False)
    y2 = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    camera = relationship("Camera", back_populates="detections")
    
    # We set a virtual relationship to the Track table. Since the combination of
    # camera_id and track_id is unique per track, we use primaryjoin to link them.
    track_relation = relationship(
        "Track",
        primaryjoin="and_(Detection.camera_id==Track.camera_id, Detection.track_id==Track.track_id)",
        foreign_keys="[Detection.camera_id, Detection.track_id]",
        back_populates="detections",
        viewonly=True
    )

class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_type = Column(String, index=True, nullable=False)  # e.g., "customer_entrance", "storeroom_entry"
    track_id = Column(Integer, nullable=True)  # Local camera track ID
    global_visitor_id = Column(String, index=True, nullable=True)  # Cross-camera associated ID
    camera_id = Column(String, ForeignKey("cameras.id"), nullable=True)
    timestamp = Column(Float, nullable=False)  # Video relative timestamp (seconds)
    details = Column(String, nullable=True)  # JSON string representing additional event data
    created_at = Column(DateTime, default=datetime.utcnow)

    camera = relationship("Camera", back_populates="events")

class VisitorSession(Base):
    __tablename__ = "visitor_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    global_visitor_id = Column(String, unique=True, index=True, nullable=False)
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)
    entered_store = Column(Boolean, default=False)
    explored_store = Column(Boolean, default=False)
    visited_storeroom = Column(Boolean, default=False)
    visited_cash_counter = Column(Boolean, default=False)
    billed = Column(Boolean, default=False)
    billing_time = Column(DateTime, nullable=True)
    path_taken = Column(String, default="")  # e.g. "CAM3 -> CAM1 -> CAM5"
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
