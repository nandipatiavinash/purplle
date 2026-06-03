import json
import math
from typing import Dict, List, Set, Tuple
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.models import Track, Detection, Event, VisitorSession
from app.logger import logger

def calculate_distance(det1: Detection, det2: Detection) -> float:
    """
    Calculates Euclidean distance between the centers of two detections.
    """
    c1_x = (det1.x1 + det1.x2) / 2.0
    c1_y = (det1.y1 + det1.y2) / 2.0
    c2_x = (det2.x1 + det2.x2) / 2.0
    c2_y = (det2.y1 + det2.y2) / 2.0
    return math.sqrt((c1_x - c2_x) ** 2 + (c1_y - c2_y) ** 2)

def generate_events(db: Session):
    """
    Analyzes tracks and detections in the database and generates events.
    Fills the events and visitor_sessions tables.
    """
    logger.info("Starting event generation from DB tracks and detections...")

    # Clear existing events and sessions to avoid duplicate records on recalculation
    db.query(Event).delete()
    db.query(VisitorSession).delete()
    db.commit()

    # Load all tracks
    tracks = db.query(Track).all()
    if not tracks:
        logger.info("No tracks found in database. Skipping event generation.")
        return

    # Map tracks by camera
    tracks_by_cam: Dict[str, List[Track]] = {}
    for track in tracks:
        tracks_by_cam.setdefault(track.camera_id, []).append(track)

    # 1. Process basic entry, exit, store room, and checkout events
    for track in tracks:
        # Standard variables
        camera_id = track.camera_id
        track_id = track.track_id
        g_id = track.global_visitor_id
        label = track.label

        # Skip events for staff, except for store room and cash counter presence log
        if label == "staff":
            # Record staff activity as events
            if camera_id == "CAM4":
                db.add(Event(
                    event_type="staff_storeroom_presence",
                    track_id=track_id,
                    global_visitor_id=g_id,
                    camera_id=camera_id,
                    timestamp=track.start_time,
                    details=json.dumps({"duration": track.end_time - track.start_time})
                ))
            elif camera_id == "CAM5":
                db.add(Event(
                    event_type="staff_checkout_presence",
                    track_id=track_id,
                    global_visitor_id=g_id,
                    camera_id=camera_id,
                    timestamp=track.start_time,
                    details=json.dumps({"duration": track.end_time - track.start_time})
                ))
            continue

        # Customer events
        # Customer Entrance & Exit
        # If customer starts in CAM3 (Outside) or CAM1/CAM2 (Entrance)
        if camera_id == "CAM3":
            db.add(Event(
                event_type="customer_arrival_outside",
                track_id=track_id,
                global_visitor_id=g_id,
                camera_id=camera_id,
                timestamp=track.start_time,
                details=json.dumps({"source": "outside_track"})
            ))
        elif camera_id in ["CAM1", "CAM2"]:
            # Entrance
            db.add(Event(
                event_type="customer_entrance",
                track_id=track_id,
                global_visitor_id=g_id,
                camera_id=camera_id,
                timestamp=track.start_time,
                details=json.dumps({"camera": camera_id})
            ))
            db.add(Event(
                event_type="customer_exit",
                track_id=track_id,
                global_visitor_id=g_id,
                camera_id=camera_id,
                timestamp=track.end_time,
                details=json.dumps({"camera": camera_id})
            ))
        elif camera_id == "CAM4":
            # Storeroom Entry / Exit
            db.add(Event(
                event_type="storeroom_entry",
                track_id=track_id,
                global_visitor_id=g_id,
                camera_id=camera_id,
                timestamp=track.start_time,
                details=json.dumps({"duration": track.end_time - track.start_time})
            ))
            db.add(Event(
                event_type="storeroom_exit",
                track_id=track_id,
                global_visitor_id=g_id,
                camera_id=camera_id,
                timestamp=track.end_time,
                details=json.dumps({"duration": track.end_time - track.start_time})
            ))
        elif camera_id == "CAM5":
            # Checkout Start / Billing / Checkout Complete
            db.add(Event(
                event_type="checkout_start",
                track_id=track_id,
                global_visitor_id=g_id,
                camera_id=camera_id,
                timestamp=track.start_time,
                details=json.dumps({"start_time": track.start_time})
            ))
            
            # If they stay for > 10 seconds, it counts as a billing interaction
            duration = track.end_time - track.start_time
            is_billed = duration >= 10.0
            if is_billed:
                # Billing event happens shortly after starting checkout
                db.add(Event(
                    event_type="checkout_billing",
                    track_id=track_id,
                    global_visitor_id=g_id,
                    camera_id=camera_id,
                    timestamp=track.start_time + 10.0,
                    details=json.dumps({"duration": duration, "billed": True})
                ))
                
            db.add(Event(
                event_type="checkout_complete",
                track_id=track_id,
                global_visitor_id=g_id,
                camera_id=camera_id,
                timestamp=track.end_time,
                details=json.dumps({"duration": duration, "billed": is_billed})
            ))

    # 2. Staff Assistance Detection: close proximity in same camera
    # We query all detections and group by frame number and camera
    logger.info("Computing staff-customer interactions...")
    detections = db.query(Detection).order_by(Detection.camera_id, Detection.frame_idx).all()
    
    # Organize detections by camera -> frame -> list of detections
    frames_map: Dict[str, Dict[int, List[Detection]]] = {}
    for det in detections:
        frames_map.setdefault(det.camera_id, {}).setdefault(det.frame_idx, []).append(det)

    # Track classification mapping for fast lookups
    track_labels = {f"{t.camera_id}_{t.track_id}": t.label for t in tracks}
    track_globals = {f"{t.camera_id}_{t.track_id}": t.global_visitor_id for t in tracks}

    # Proximity sessions tracker: maps (camera_id, customer_track_id, staff_track_id) -> list of timestamps
    interaction_frames: Dict[Tuple[str, int, int], List[float]] = {}

    # Distance threshold in pixels for interaction (approx 200px)
    PROXIMITY_THRESHOLD_PX = 200.0

    for camera_id, frames in frames_map.items():
        for frame_idx, frame_dets in frames.items():
            # Separate staff and customers
            staff_dets = []
            customer_dets = []
            for det in frame_dets:
                lbl = track_labels.get(f"{camera_id}_{det.track_id}", "customer")
                if lbl == "staff":
                    staff_dets.append(det)
                else:
                    customer_dets.append(det)
            
            # Calculate cross-distances
            for cust in customer_dets:
                for stf in staff_dets:
                    dist = calculate_distance(cust, stf)
                    if dist <= PROXIMITY_THRESHOLD_PX:
                        key = (camera_id, cust.track_id, stf.track_id)
                        interaction_frames.setdefault(key, []).append(cust.timestamp)

    # Process proximity session lists into events
    # An interaction requires >= 5 processed detections within a 15-second window
    for (camera_id, cust_id, stf_id), timestamps in interaction_frames.items():
        if len(timestamps) < 3:  # Need at least 3 detections (with frame skip, 3 frames = 15 original frames = ~0.5s to 2s)
            continue
            
        timestamps.sort()
        
        # Break into continuous blocks
        blocks = []
        current_block = [timestamps[0]]
        for t in timestamps[1:]:
            if t - current_block[-1] <= 15.0:  # within 15 seconds gap
                current_block.append(t)
            else:
                blocks.append(current_block)
                current_block = [t]
        blocks.append(current_block)

        for block in blocks:
            # Require at least 5 seconds duration or 5 frames
            duration = block[-1] - block[0]
            if len(block) >= 3 or duration >= 5.0:
                g_id = track_globals.get(f"{camera_id}_{cust_id}")
                db.add(Event(
                    event_type="staff_assist",
                    track_id=cust_id,
                    global_visitor_id=g_id,
                    camera_id=camera_id,
                    timestamp=block[0],
                    details=json.dumps({
                        "staff_track_id": stf_id,
                        "start_timestamp": block[0],
                        "end_timestamp": block[-1],
                        "interaction_seconds": duration,
                        "frame_count": len(block)
                    })
                ))

    db.commit()

    # 3. Create high-level Visitor Sessions
    # Group tracks by global_visitor_id
    logger.info("Generating customer journey visitor sessions...")
    g_visitor_tracks: Dict[str, List[Track]] = {}
    for track in tracks:
        if track.label == "customer":
            g_visitor_tracks.setdefault(track.global_visitor_id, []).append(track)

    # Video start baseline date
    baseline_time = datetime.utcnow() - timedelta(minutes=10)

    for g_id, v_tracks in g_visitor_tracks.items():
        # Get overall start and end times
        start_secs = min(t.start_time for t in v_tracks)
        end_secs = max(t.end_time for t in v_tracks)
        
        first_seen_dt = baseline_time + timedelta(seconds=start_secs)
        last_seen_dt = baseline_time + timedelta(seconds=end_secs)

        # Check milestones
        cams_visited = {t.camera_id for t in v_tracks}
        path_list = sorted(v_tracks, key=lambda x: x.start_time)
        path_str = " -> ".join([p.camera_id for p in path_list])

        # Query events related to this global visitor
        g_events = db.query(Event).filter(Event.global_visitor_id == g_id).all()
        event_types = {e.event_type for e in g_events}

        billed = "checkout_billing" in event_types
        billing_time_dt = None
        if billed:
            bill_event = next(e for e in g_events if e.event_type == "checkout_billing")
            billing_time_dt = baseline_time + timedelta(seconds=bill_event.timestamp)

        session = VisitorSession(
            global_visitor_id=g_id,
            first_seen=first_seen_dt,
            last_seen=last_seen_dt,
            entered_store=any(c in cams_visited for c in ["CAM1", "CAM2", "CAM4", "CAM5"]),
            explored_store=any(c in cams_visited for c in ["CAM1", "CAM2", "CAM4"]),
            visited_storeroom="CAM4" in cams_visited,
            visited_cash_counter="CAM5" in cams_visited,
            billed=billed,
            billing_time=billing_time_dt,
            path_taken=path_str
        )
        db.add(session)

    db.commit()
    logger.info("Event generation complete.")
