import os
import sys
from pathlib import Path

# Add backend/ to python path so we can import app modules
backend_path = str(Path(__file__).resolve().parent / "backend")
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from app.db import Base, engine, SessionLocal
from app.models import Camera, Track, Detection
from app.pipeline.video_processor import video_processor
from app.logger import logger

def main():
    logger.info("Starting pipeline verification...")

    # Step 1: Create Database Tables
    logger.info("Creating SQLite database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully.")

    # Step 2: Identify video file to test (using CAM 5 as it is smaller)
    video_dir = Path(__file__).resolve().parent / "CCTV Footage"
    video_path = video_dir / "CAM 1.mp4"

    if not video_path.exists():
        logger.error(f"Test video not found at {video_path}")
        logger.info("Scanning for other videos...")
        videos = list(video_dir.glob("*.mp4"))
        if not videos:
            logger.error("No MP4 video files found in CCTV Footage directory!")
            sys.exit(1)
        video_path = videos[0]
        logger.info(f"Using alternative video: {video_path}")

    # Step 3: Run pipeline for a few frames
    # Let's patch the frame count in the processor or just let it run.
    # To run a quick check, we can verify that imports work and we can process frames.
    db = SessionLocal()
    try:
        # We will process a small segment. Since we process every 5th frame, 
        # let's run the processor. To make it quick, we'll verify it reads, detects, and writes.
        logger.info(f"Processing test clip: {video_path}")
        
        # We will run the processor. Since we want to make sure it is working,
        # we can let it run. Let's see how many tracks it finds.
        tracks_count, detections_count = video_processor.process_video(
            video_path=str(video_path),
            camera_id="CAM5",
            db_session=db
        )
        
        logger.info("=== VERIFICATION SUMMARY ===")
        logger.info(f"Successfully processed video.")
        logger.info(f"Tracks saved to DB: {tracks_count}")
        logger.info(f"Detections saved to DB: {detections_count}")
        
        # Query database to confirm
        saved_tracks = db.query(Track).all()
        saved_detections = db.query(Detection).all()
        
        logger.info(f"Total Tracks in DB: {len(saved_tracks)}")
        logger.info(f"Total Detections in DB: {len(saved_detections)}")
        for track in saved_tracks:
            logger.info(f"Track ID: {track.track_id}, Global ID: {track.global_visitor_id}, Label: {track.label}, Duration: {track.end_time - track.start_time:.2f}s")
            
    except Exception as e:
        logger.error(f"Pipeline verification failed with error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    main()
