import json
import os
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any

from app.db import get_db
from app.config import settings
from app.logger import logger
from app.models import Camera, Track, Detection, Event, VisitorSession
from app.schemas import (
    CameraSchema, TrackSchema, EventSchema, VisitorSessionSchema, 
    FunnelResponse, AnomalyResponse, DashboardStats, PipelineRunResponse
)
from app.pipeline.video_processor import video_processor
from app.events.generator import generate_events
from app.analytics.funnel import calculate_funnel_metrics
from app.analytics.anomaly import detect_anomalies

router = APIRouter()

@router.get("/health", response_model=Dict[str, Any])
def health_check(db: Session = Depends(get_db)):
    """
    Service health check checking connection to the SQLite database.
    """
    try:
        # Test DB connection with a lightweight SQL query
        db.execute(text("SELECT 1")).scalar_one()
        db_status = "healthy"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = "unhealthy"

    return {
        "status": "online",
        "database": db_status,
        "yolo_model": settings.YOLO_MODEL,
        "video_dir": str(settings.VIDEO_DIR),
        "debug_mode": settings.DEBUG
    }

@router.get("/cameras", response_model=List[CameraSchema])
def get_cameras(db: Session = Depends(get_db)):
    """
    Gets the list of registered cameras (CAM1 - CAM5).
    """
    return db.query(Camera).all()

@router.get("/tracks", response_model=List[TrackSchema])
def get_tracks(
    camera_id: Optional[str] = None,
    label: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Retrieves tracked individuals with optional camera and label (staff/customer) filters.
    """
    query = db.query(Track)
    if camera_id:
        query = query.filter(Track.camera_id == camera_id)
    if label:
        query = query.filter(Track.label == label)
    return query.all()

@router.get("/events", response_model=List[EventSchema])
def get_events(
    event_type: Optional[str] = None,
    camera_id: Optional[str] = None,
    exclude_staff: bool = False,
    db: Session = Depends(get_db)
):
    """
    Retrieves the stream of semantic events with optional filters.
    """
    query = db.query(Event)
    if event_type:
        query = query.filter(Event.event_type == event_type)
    if camera_id:
        query = query.filter(Event.camera_id == camera_id)
        
    db_events = query.order_by(Event.timestamp.asc()).all()
    
    # Parse JSON details and filter staff-related events if requested
    results = []
    for event in db_events:
        # Resolve track info to filter staff out if exclude_staff is True
        if exclude_staff and event.track_id and event.camera_id:
            track = db.query(Track).filter(
                Track.camera_id == event.camera_id,
                Track.track_id == event.track_id
            ).first()
            if track and track.label == "staff":
                continue
                
        # Parse JSON string details into a python dict
        parsed = {}
        if event.details:
            try:
                parsed = json.loads(event.details)
            except Exception:
                parsed = {"raw": event.details}
                
        event_schema = EventSchema.model_validate(event)
        event_schema.parsed_details = parsed
        results.append(event_schema)
        
    return results

@router.get("/sessions", response_model=List[VisitorSessionSchema])
def get_sessions(db: Session = Depends(get_db)):
    """
    Gets customer retail journey sessions (staff are automatically excluded).
    """
    return db.query(VisitorSession).order_by(VisitorSession.first_seen.asc()).all()

@router.get("/funnel", response_model=FunnelResponse)
def get_funnel(db: Session = Depends(get_db)):
    """
    Computes and returns the conversion funnel metrics.
    """
    return calculate_funnel_metrics(db)

@router.get("/anomalies", response_model=List[AnomalyResponse])
def get_anomalies(db: Session = Depends(get_db)):
    """
    Runs the operations rules engine and returns detected anomalies.
    """
    return detect_anomalies(db)

@router.get("/stats", response_model=DashboardStats)
def get_stats(db: Session = Depends(get_db)):
    """
    Retrieves high-level summary KPIs for the dashboard dashboard.
    """
    total_visitors = db.query(VisitorSession).count()
    
    # Staff count is based on unique track IDs classified as staff
    total_staff = db.query(Track).filter(Track.label == "staff").group_by(Track.global_visitor_id).count()
    
    # Conversion rate
    billed_count = db.query(VisitorSession).filter(VisitorSession.billed == True).count()
    conversion_rate = (billed_count / total_visitors) * 100.0 if total_visitors > 0 else 0.0
    
    # Average dwell time (last_seen - first_seen) in seconds
    sessions = db.query(VisitorSession).all()
    total_dwell = sum((s.last_seen - s.first_seen).total_seconds() for s in sessions)
    avg_dwell = total_dwell / len(sessions) if sessions else 0.0
    
    # Active anomalies
    anoms = detect_anomalies(db)
    
    return DashboardStats(
        total_visitors=total_visitors,
        total_staff=total_staff,
        conversion_rate=round(conversion_rate, 2),
        avg_dwell_time_seconds=round(avg_dwell, 1),
        active_alerts_count=len(anoms)
    )

@router.get("/metrics", response_model=DashboardStats)
def get_metrics(db: Session = Depends(get_db)):
    """
    Compatibility alias for the evaluation endpoint that expects /metrics.
    """
    return get_stats(db)


def run_processing_task(video_path: str, camera_id: str, db_url: str):
    """
    Helper background worker to process video and trigger event calculations.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    
    logger.info(f"Background worker started for camera {camera_id}...")
    engine = create_engine(db_url)
    SessionClass = sessionmaker(bind=engine)
    db = SessionClass()
    
    try:
        # Run YOLO + ByteTrack extraction
        video_processor.process_video(video_path, camera_id, db)
        
        # Regenerate events and update visitor sessions based on new tracks
        generate_events(db)
        logger.info(f"Background worker completed processing for camera {camera_id}.")
    except Exception as e:
        logger.error(f"Background worker processing failed for camera {camera_id}: {e}", exc_info=True)
    finally:
        db.close()

@router.post("/pipeline/run", response_model=PipelineRunResponse)
def run_pipeline(
    camera_id: str = Query(..., description="Camera ID to run, e.g. CAM1, CAM5"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db)
):
    """
    Asynchronously triggers the YOLO + ByteTrack processing pipeline for a specific camera feed.
    """
    # Map camera_id to actual video clip filename
    filename_map = {
        "CAM1": "CAM 1.mp4",
        "CAM2": "CAM 2.mp4",
        "CAM3": "CAM 3.mp4",
        "CAM4": "CAM 4.mp4",
        "CAM5": "CAM 5.mp4"
    }

    if camera_id not in filename_map:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid camera_id: {camera_id}. Must be one of: CAM1, CAM2, CAM3, CAM4, CAM5"
        )

    video_file = filename_map[camera_id]
    video_path = settings.VIDEO_DIR / video_file

    if not video_path.exists():
        raise HTTPException(
            status_code=404, 
            detail=f"Video file for {camera_id} not found at: {video_path}"
        )

    # Spawn background task
    background_tasks.add_task(
        run_processing_task,
        video_path=str(video_path),
        camera_id=camera_id,
        db_url=settings.DATABASE_URL
    )

    logger.info(f"Triggered background video processing for {camera_id}")
    return PipelineRunResponse(
        status="started",
        camera_id=camera_id,
        tracks_processed=0,
        detections_processed=0,
        message=f"Video processing for {camera_id} has started in the background. Analytics will update on completion."
    )
