# Store Intelligence System - Design Notes

## 1. Goal
Build an end-to-end AI + analytics system that turns raw CCTV footage into business insights such as customer flow, visitor sessions, staff/customer classification, and anomaly signals.

## 2. Architecture
- Backend: FastAPI + SQLAlchemy + SQLite
- Computer vision: YOLO11 + ByteTrack for person detection and tracking
- Analytics: event generation, funnel summaries, anomaly rules, dashboard KPIs
- Frontend: Next.js dashboard for live monitoring and summary cards

## 3. Pipeline
1. Load the YOLO11 tracking model from `yolo11n.pt`.
2. Process each video clip frame-by-frame and extract detections.
3. Classify tracks as staff or customer using upper-body black-shirt heuristics.
4. Generate session and event records in the database.
5. Expose analytics through REST endpoints used by the dashboard.

## 4. Why this design works
- Fast setup for hackathon conditions with SQLite and simple API endpoints.
- Clear separation between detection, analytics, and presentation layers.
- Easy extension to more cameras, event rules, and real-time streaming.

## 5. Submission readiness
- Backend and dashboard are both runnable locally and via Docker Compose.
- The system exposes health, metrics, funnel, anomalies, stats, and pipeline endpoints.
- The project includes documentation to help reviewers understand decisions quickly.
