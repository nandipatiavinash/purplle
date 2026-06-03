import json
from typing import List, Dict, Any
from sqlalchemy.orm import Session
import uuid

from app.models import Track, Detection, Event
from app.schemas import AnomalyResponse
from app.logger import logger

def detect_anomalies(db: Session) -> List[AnomalyResponse]:
    """
    Analyzes database tracks, detections, and events to identify operational anomalies.
    """
    anomalies: List[AnomalyResponse] = []

    # Load all tracks for context
    tracks = db.query(Track).all()
    if not tracks:
        return []

    # Map tracks for easy lookups
    # key: f"{camera_id}_{track_id}"
    track_map: Dict[str, Track] = {f"{t.camera_id}_{t.track_id}": t for t in tracks}
    
    # Group tracks by camera and label
    staff_tracks_by_cam: Dict[str, List[Track]] = {}
    customer_tracks_by_cam: Dict[str, List[Track]] = {}
    for t in tracks:
        if t.label == "staff":
            staff_tracks_by_cam.setdefault(t.camera_id, []).append(t)
        else:
            customer_tracks_by_cam.setdefault(t.camera_id, []).append(t)

    # Load all events
    events = db.query(Event).all()

    # -------------------------------------------------------------------------
    # Rule 1: Unaccompanied Storeroom Entry (CAM4)
    # Customer enters storeroom (CAM4) and no staff is in CAM4 within 5 seconds
    # -------------------------------------------------------------------------
    storeroom_entries = [e for e in events if e.event_type == "storeroom_entry"]
    staff_cam4_tracks = staff_tracks_by_cam.get("CAM4", [])

    for entry in storeroom_entries:
        entry_time = entry.timestamp
        visitor_id = entry.global_visitor_id

        # Check if any staff member was in the storeroom at that time
        staff_present = False
        for staff in staff_cam4_tracks:
            # Check overlap with a 5 second grace window
            if (staff.start_time - 5.0) <= entry_time <= (staff.end_time + 5.0):
                staff_present = True
                break

        if not staff_present:
            anomalies.append(AnomalyResponse(
                id=f"anomaly_sr_{entry.id}_{uuid.uuid4().hex[:6]}",
                type="unaccompanied_storeroom_entry",
                severity="high",
                camera_id="CAM4",
                timestamp=entry_time,
                description=f"Customer ({visitor_id}) entered the storeroom (CAM4) without staff accompaniment.",
                details={"visitor_id": visitor_id, "track_id": entry.track_id, "entry_timestamp": entry_time}
            ))

    # -------------------------------------------------------------------------
    # Rule 2: Unauthorized Cash Counter Access (CAM5)
    # Customer crosses into the cashier-only zone behind the counter (defined by X coordinate)
    # Frame width: 1920. Left side (x < 650) is behind the counter (cashier area).
    # -------------------------------------------------------------------------
    cam5_customer_tracks = customer_tracks_by_cam.get("CAM5", [])
    cam5_staff_tracks = staff_tracks_by_cam.get("CAM5", [])

    for track in cam5_customer_tracks:
        # Load detections for this track in CAM5
        detections = db.query(Detection).filter(
            Detection.camera_id == "CAM5",
            Detection.track_id == track.track_id
        ).order_by(Detection.timestamp).all()

        unauthorized_segments = []
        current_segment = []

        for det in detections:
            # Bounding box center
            x_center = (det.x1 + det.x2) / 2.0
            
            # Cashier side boundary check: center of bounding box < 650
            if x_center < 650.0:
                # Check if any staff was present in CAM5 at that frame/timestamp
                staff_near = False
                for staff in cam5_staff_tracks:
                    if staff.start_time <= det.timestamp <= staff.end_time:
                        staff_near = True
                        break
                
                # If no staff was in CAM5, customer is trespassing behind the counter
                if not staff_near:
                    current_segment.append(det)
            else:
                if current_segment:
                    unauthorized_segments.append(current_segment)
                    current_segment = []
        if current_segment:
            unauthorized_segments.append(current_segment)

        # Flag an anomaly if the customer stayed behind the counter for more than 2 seconds (e.g. 2 processed frames)
        for segment in unauthorized_segments:
            duration = segment[-1].timestamp - segment[0].timestamp
            if len(segment) >= 2 or duration > 2.0:
                anomalies.append(AnomalyResponse(
                    id=f"anomaly_cash_{track.id}_{int(segment[0].timestamp)}",
                    type="unauthorized_cash_access",
                    severity="high",
                    camera_id="CAM5",
                    timestamp=segment[0].timestamp,
                    description=f"Customer ({track.global_visitor_id}) entered the secure cashier-only zone behind the counter.",
                    details={
                        "visitor_id": track.global_visitor_id,
                        "start_time": segment[0].timestamp,
                        "end_time": segment[-1].timestamp,
                        "duration_seconds": round(duration, 2),
                        "x_center_sample": (segment[0].x1 + segment[0].x2) / 2.0
                    }
                ))

    # -------------------------------------------------------------------------
    # Rule 3: Abnormally Long Wait / Unattended Queue (CAM5)
    # Customer spends > 45 seconds in CAM5 checkout, but staff presence overlap is < 5 seconds
    # -------------------------------------------------------------------------
    for track in cam5_customer_tracks:
        duration = track.end_time - track.start_time
        if duration > 45.0:
            # Check staff presence overlap in CAM5 during this track's window
            staff_overlap_time = 0.0
            for staff in cam5_staff_tracks:
                # Calculate overlap interval
                overlap_start = max(track.start_time, staff.start_time)
                overlap_end = min(track.end_time, staff.end_time)
                if overlap_start < overlap_end:
                    staff_overlap_time += (overlap_end - overlap_start)

            # If staff was present for less than 10% of the customer's stay, flag as unattended
            if staff_overlap_time < 5.0:
                anomalies.append(AnomalyResponse(
                    id=f"anomaly_wait_{track.id}",
                    type="waiting_time_exceeded",
                    severity="medium",
                    camera_id="CAM5",
                    timestamp=track.start_time + 45.0,
                    description=f"Customer ({track.global_visitor_id}) waited at cash counter for >45s without staff assistance.",
                    details={
                        "visitor_id": track.global_visitor_id,
                        "dwell_time_seconds": round(duration, 2),
                        "staff_overlap_seconds": round(staff_overlap_time, 2)
                    }
                ))

    # -------------------------------------------------------------------------
    # Rule 4: After-Hours Store Presence
    # Simulate closing hours: any person detected past 100 seconds in the videos
    # (Since clips are 120s, this is a clean visual representation of closing time)
    # -------------------------------------------------------------------------
    CLOSING_TIME_SECS = 90.0
    after_hours_tracks_flagged = set()

    for track in tracks:
        if track.end_time > CLOSING_TIME_SECS:
            # Flag once per global visitor/staff member to avoid spamming
            g_id = track.global_visitor_id
            if g_id not in after_hours_tracks_flagged:
                after_hours_tracks_flagged.add(g_id)
                anomalies.append(AnomalyResponse(
                    id=f"anomaly_hours_{track.camera_id}_{track.track_id}",
                    type="after_hours_presence",
                    severity="medium",
                    camera_id=track.camera_id,
                    timestamp=max(CLOSING_TIME_SECS, track.start_time),
                    description=f"{track.label.capitalize()} ({g_id}) detected in store after closing hours (10:00 PM).",
                    details={
                        "visitor_id": g_id,
                        "label": track.label,
                        "camera_id": track.camera_id,
                        "timestamp_secs": track.end_time
                    }
                ))

    # -------------------------------------------------------------------------
    # Rule 5: Staff Slacking / Long Stay in Storeroom
    # Staff member stays in CAM4 storeroom for > 45 seconds
    # -------------------------------------------------------------------------
    for track in staff_cam4_tracks:
        duration = track.end_time - track.start_time
        if duration > 45.0:
            anomalies.append(AnomalyResponse(
                id=f"anomaly_slacking_{track.id}",
                type="staff_slacking",
                severity="low",
                camera_id="CAM4",
                timestamp=track.start_time + 45.0,
                description=f"Staff member ({track.global_visitor_id}) stayed in storeroom for over 45 seconds.",
                details={"staff_id": track.global_visitor_id, "duration_seconds": round(duration, 2)}
            ))

    # Sort anomalies chronologically
    anomalies.sort(key=lambda x: x.timestamp)
    logger.info(f"Anomaly check run: detected {len(anomalies)} operational issues.")
    return anomalies
