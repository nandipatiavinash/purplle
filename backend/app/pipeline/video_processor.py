import cv2
import json
import numpy as np
from pathlib import Path
from ultralytics import YOLO
from typing import Dict, List, Tuple

from app.config import settings
from app.logger import logger
from app.pipeline.staff_classifier import is_black_shirt, track_classifier
from app.pipeline.tracker import cross_camera_tracker

class VideoProcessor:
    """
    Processes a CCTV video file frame-by-frame, tracks persons using YOLO11 + ByteTrack,
    classifies them as staff or customers, and prepares the database entries.
    """
    def __init__(self, model_path: str = settings.YOLO_MODEL):
        logger.info(f"Loading YOLO model from {model_path}...")
        self.model = YOLO(model_path)
        # Warmup model
        self.model(np.zeros((100, 100, 3), dtype=np.uint8), verbose=False)

    def process_video(self, video_path: str, camera_id: str, db_session) -> Tuple[int, int]:
        """
        Processes a single CCTV clip.
        Returns (number_of_tracks, number_of_detections)
        """
        # Circular imports avoidance
        from app.models import Camera, Track, Detection
        
        path = Path(video_path)
        if not path.exists():
            logger.error(f"Video file not found: {video_path}")
            raise FileNotFoundError(f"Video file not found: {video_path}")
            
        logger.info(f"Starting processing for {camera_id} - file: {path.name}")
        
        # Ensure camera is registered in DB
        camera = db_session.query(Camera).filter(Camera.id == camera_id).first()
        if not camera:
            camera = Camera(id=camera_id, name=f"Camera {camera_id}", description=f"CCTV feed for {camera_id}")
            db_session.add(camera)
            db_session.commit()

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            logger.error(f"Failed to open video: {video_path}")
            raise ValueError(f"Failed to open video: {video_path}")

        # Get video properties
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        # Avoid division by zero
        if fps <= 0:
            fps = 30.0
            
        duration = total_frames / fps
        logger.info(f"Video properties: {width}x{height} @ {fps:.2f}fps, Total frames: {total_frames}, Duration: {duration:.2f}s")

        frame_idx = 0
        detections_to_save = []
        
        # Keep track of active tracks details
        # track_id -> {start_time, end_time, hsv_colors: List[np.ndarray]}
        track_details: Dict[int, dict] = {}

        # Reset classifier state for this video run
        track_classifier.clear()

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # Frame skipping to optimize performance
            if frame_idx % settings.FRAME_SKIP != 0:
                frame_idx += 1
                continue

            timestamp = frame_idx / fps

            # Run tracking on the frame (persist=True ensures ByteTrack maintains IDs)
            # Track class 0 only (person)
            results = self.model.track(
                source=frame, 
                persist=True, 
                classes=[0], 
                conf=settings.CONFIDENCE_THRESHOLD,
                iou=settings.IOU_THRESHOLD,
                tracker="bytetrack.yaml", 
                verbose=False
            )

            if results and results[0].boxes is not None:
                boxes = results[0].boxes
                for box in boxes:
                    # ByteTrack might detect a person but not immediately assign a track ID in the first frame
                    if box.id is None:
                        continue
                        
                    track_id = int(box.id[0].item())
                    conf = float(box.conf[0].item())
                    xyxy = box.xyxy[0].tolist()
                    x1, y1, x2, y2 = xyxy

                    # Ensure coordinates are within frame boundary
                    x1_c = max(0, int(x1))
                    y1_c = max(0, int(y1))
                    x2_c = min(width - 1, int(x2))
                    y2_c = min(height - 1, int(y2))

                    crop = frame[y1_c:y2_c, x1_c:x2_c]

                    # Classify if person is wearing a black shirt (staff vs customer)
                    is_staff = is_black_shirt(crop)
                    track_classifier.add_prediction(camera_id, track_id, is_staff)

                    # Store crop upper-body HSV profile for cross-camera tracker (only if not staff)
                    hsv_mean = None
                    if crop.size > 0:
                        # Extract torso crop (same coordinates as classifier)
                        th, tw, _ = crop.shape
                        ty_start = int(th * 0.12)
                        ty_end = int(th * 0.48)
                        tx_start = int(tw * 0.15)
                        tx_end = int(tw * 0.85)
                        torso = crop[ty_start:ty_end, tx_start:tx_end]
                        if torso.size > 0:
                            hsv = cv2.cvtColor(torso, cv2.COLOR_BGR2HSV)
                            hsv_mean = cv2.mean(hsv)[:3]  # Mean H, S, V values

                    # Update track details
                    if track_id not in track_details:
                        track_details[track_id] = {
                            "start_time": timestamp,
                            "end_time": timestamp,
                            "hsv_colors": []
                        }
                    else:
                        track_details[track_id]["end_time"] = timestamp

                    if hsv_mean is not None and not is_staff:
                        track_details[track_id]["hsv_colors"].append(hsv_mean)

                    # Accumulate detection records
                    detections_to_save.append({
                        "camera_id": camera_id,
                        "track_id": track_id,
                        "frame_idx": frame_idx,
                        "timestamp": timestamp,
                        "x1": x1,
                        "y1": y1,
                        "x2": x2,
                        "y2": y2,
                        "confidence": conf
                    })

            frame_idx += 1
            if frame_idx % 200 == 0:
                logger.info(f"Processed {frame_idx}/{total_frames} frames ({frame_idx / total_frames:.1%}) for camera {camera_id}")

        cap.release()
        logger.info(f"Video reader released. Finished frame processing for camera {camera_id}.")

        # Voted tracks processing and database persistence
        saved_tracks_count = 0
        for track_id, details in track_details.items():
            # Get majority vote label
            label = track_classifier.get_classification(camera_id, track_id)
            
            # Compute mean HSV color profile if we collected any (exclude staff tracks)
            mean_hsv = None
            if details["hsv_colors"] and label == "customer":
                mean_hsv = np.mean(details["hsv_colors"], axis=0)

            # Register in Cross Camera Tracker to assign a global_visitor_id
            global_visitor_id = cross_camera_tracker.register_track(
                camera_id=camera_id,
                track_id=track_id,
                start_time=details["start_time"],
                end_time=details["end_time"],
                mean_hsv=mean_hsv
            )

            # Write Track record
            track_model = Track(
                camera_id=camera_id,
                track_id=track_id,
                global_visitor_id=global_visitor_id,
                label=label,
                start_time=details["start_time"],
                end_time=details["end_time"]
            )
            db_session.add(track_model)
            saved_tracks_count += 1

        db_session.commit()

        # Save all frame-level detections
        for det in detections_to_save:
            det_model = Detection(
                camera_id=det["camera_id"],
                track_id=det["track_id"],
                frame_idx=det["frame_idx"],
                timestamp=det["timestamp"],
                x1=det["x1"],
                y1=det["y1"],
                x2=det["x2"],
                y2=det["y2"],
                confidence=det["confidence"]
            )
            db_session.add(det_model)

        db_session.commit()
        logger.info(f"Saved {saved_tracks_count} tracks and {len(detections_to_save)} detections for camera {camera_id}.")
        return saved_tracks_count, len(detections_to_save)

# Global video processor helper
video_processor = VideoProcessor()
