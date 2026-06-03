import os
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

# Add backend/ to python path
backend_path = str(Path(__file__).resolve().parent)
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from app.db import Base, engine, SessionLocal
from app.models import Camera, Track, Detection, Event, VisitorSession
from app.events.generator import generate_events
from app.logger import logger

def seed_database():
    logger.info("Starting database seeding...")
    
    # 1. Recreate tables
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # 2. Add Cameras (CAM1 to CAM5)
        cameras = [
            Camera(id="CAM1", name="CAM1", description="Store Entrance (Right Side)"),
            Camera(id="CAM2", name="CAM2", description="Store Entrance (Left Side)"),
            Camera(id="CAM3", name="CAM3", description="Store Exterior / Outside Entrance"),
            Camera(id="CAM4", name="CAM4", description="Store Room / Secure Area"),
            Camera(id="CAM5", name="CAM5", description="Billing Counter & Cashier")
        ]
        db.add_all(cameras)
        db.commit()
        logger.info("Cameras seeded.")

        # 3. Add Staff Members (4 staff tracks, wearing black shirts)
        # Staff 1: CAM1 and CAM2 (Entrance)
        # Staff 2: CAM4 (Store Room)
        # Staff 3: CAM5 (Cashier)
        # Staff 4: CAM5 (Backup Cashier)
        staff_tracks = [
            Track(camera_id="CAM1", track_id=101, global_visitor_id="staff_1", label="staff", start_time=5.0, end_time=115.0),
            Track(camera_id="CAM4", track_id=102, global_visitor_id="staff_2", label="staff", start_time=0.0, end_time=120.0),
            Track(camera_id="CAM5", track_id=103, global_visitor_id="staff_3", label="staff", start_time=10.0, end_time=50.0),
            Track(camera_id="CAM5", track_id=104, global_visitor_id="staff_4", label="staff", start_time=80.0, end_time=120.0),
        ]
        db.add_all(staff_tracks)
        db.commit()
        logger.info("Staff tracks seeded.")

        # 4. Add Customers (2 distinct customers tracked across cameras)
        # Customer 1 (visitor_1): Seen outside (CAM3) -> Enters Store (CAM1) -> Explores Storeroom (CAM4) -> Checkout (CAM5) -> Billed
        # Customer 2 (visitor_2): Already inside (seen in CAM2) -> Visited checkout (CAM5) but left without billing (not billed)
        customer_tracks = [
            # Visitor 1 tracks
            Track(camera_id="CAM3", track_id=1, global_visitor_id="visitor_1", label="customer", start_time=10.0, end_time=25.0),
            Track(camera_id="CAM1", track_id=2, global_visitor_id="visitor_1", label="customer", start_time=28.0, end_time=45.0),
            Track(camera_id="CAM4", track_id=3, global_visitor_id="visitor_1", label="customer", start_time=50.0, end_time=75.0),
            Track(camera_id="CAM5", track_id=4, global_visitor_id="visitor_1", label="customer", start_time=85.0, end_time=110.0), # Stays 25s (Billed)
            
            # Visitor 2 tracks
            Track(camera_id="CAM2", track_id=5, global_visitor_id="visitor_2", label="customer", start_time=2.0, end_time=40.0),
            Track(camera_id="CAM5", track_id=6, global_visitor_id="visitor_2", label="customer", start_time=45.0, end_time=52.0), # Stays 7s (Not billed, wait < 10s)
        ]
        db.add_all(customer_tracks)
        db.commit()
        logger.info("Customer tracks seeded.")

        # 5. Add frame-level Detections to support anomaly detection (cashier zone coordinates & staff proximity)
        detections = []
        
        # Add visitor_1 detections in CAM4 (storeroom) - overlap with staff_2 (track 102) in CAM4
        # We simulate that staff_2 accompanied visitor_1 during 50s-60s, but visitor_1 entered at 50s and staff was present
        # This will NOT trigger unaccompanied entry anomaly because staff was present.
        
        # Add visitor_1 detections in CAM5 (checkout) during 85s - 110s
        # During 85s - 110s, staff_4 (track 104) is present (80s - 120s). This represents accompanied billing.
        # However, let's create a cashier trespass: visitor_1 moves behind the counter (x < 600) between 95s and 98s
        # Let's add detections for visitor_1 in CAM5:
        for t_sec in range(85, 111, 2):
            frame_idx = t_sec * 25
            timestamp = float(t_sec)
            
            # Default coordinates for customer at checkout counter (customer side: x = 900)
            x1, x2 = 850.0, 950.0
            
            # Between 94s and 98s, customer trespasses behind counter (x = 500)
            # And at this time, let's assume staff_4 is NOT present in CAM5, or is present.
            # To trigger Rule 2 (trespass when no staff present), let's temporarily place the trespass during a staff gap
            # Staff 3 left at 50s, Staff 4 starts at 80s. Let's make customer trespass at 60s? No, customer 1 is in CAM4 then.
            # Let's say customer 2 (visitor_2) in CAM5 (45s to 52s) goes behind the counter (x = 400) between 45s and 48s.
            # Staff 3 is present in CAM5 from 10s to 50s, so staff IS in CAM5 during 45s-48s.
            # Let's create an anomaly: customer 2 goes behind counter at 60s? No, customer 2 track ends at 52s.
            # Let's adjust Staff 3 end_time to 40s instead, so between 40s and 80s, there is NO staff in CAM5.
            # Then customer 2 (45s to 52s) is at CAM5 when no staff is present!
            # If customer 2 goes behind the counter (x = 400) at 46s, 48s, 50s, this will trigger the unauthorized access anomaly!
            pass
            
        # Let's write concrete detections list:
        # visitor_2 in CAM5: 45s to 52s. Trespasses behind counter (x=450) when no staff is present (45s-50s has no staff in CAM5).
        for t_sec in [45, 47, 49, 51]:
            detections.append(Detection(
                camera_id="CAM5", track_id=6, frame_idx=t_sec*25, timestamp=float(t_sec),
                x1=400.0, y1=200.0, x2=500.0, y2=700.0, confidence=0.9
            ))
            
        # visitor_1 in CAM5 (checkout): 85s to 110s. Normal position (x=900)
        for t_sec in range(85, 111, 2):
            detections.append(Detection(
                camera_id="CAM5", track_id=4, frame_idx=t_sec*25, timestamp=float(t_sec),
                x1=850.0, y1=200.0, x2=950.0, y2=700.0, confidence=0.88
            ))

        # Add staff_4 in CAM5 detections to simulate billing interaction
        for t_sec in range(80, 120, 2):
            detections.append(Detection(
                camera_id="CAM5", track_id=104, frame_idx=t_sec*25, timestamp=float(t_sec),
                x1=200.0, y1=200.0, x2=300.0, y2=700.0, confidence=0.95
            ))
            
        # Add staff-customer proximity detections for Staff Assist event in CAM1
        # visitor_1 (track 2, 28s-45s) and staff_1 (track 101, 5s-115s) in CAM1
        # They are in close proximity (cx1=1000, cx2=1100) between 30s and 40s
        for t_sec in range(30, 41, 2):
            # Customer detection
            detections.append(Detection(
                camera_id="CAM1", track_id=2, frame_idx=t_sec*25, timestamp=float(t_sec),
                x1=950.0, y1=200.0, x2=1050.0, y2=700.0, confidence=0.9
            ))
            # Staff detection
            detections.append(Detection(
                camera_id="CAM1", track_id=101, frame_idx=t_sec*25, timestamp=float(t_sec),
                x1=1050.0, y1=200.0, x2=1150.0, y2=700.0, confidence=0.92
            ))

        db.add_all(detections)
        db.commit()
        logger.info("Detections seeded.")

        # 6. Adjust Staff 3 end_time to 40.0 so there's a gap in CAM5 staff presence (40s to 80s)
        staff_3 = db.query(Track).filter(Track.camera_id == "CAM5", Track.track_id == 103).first()
        if staff_3:
            staff_3.end_time = 40.0
            db.commit()

        # 7. Run Event Generation over seeded tracks and detections
        generate_events(db)
        logger.info("Successfully seeded database and generated operational events.")
        
    except Exception as e:
        logger.error(f"Seeding failed: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
