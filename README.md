# Purplle Store Intelligence System

A full-stack AI analytics solution for CCTV footage that detects people, classifies staff vs customer, generates events, and shows retail insights through a dashboard.

## What it includes
- YOLO11 + ByteTrack person detection and tracking
- Staff/customer classification heuristics
- Event generation and funnel analytics
- FastAPI backend with REST endpoints
- Next.js dashboard for KPI and anomaly monitoring

## Quick start

### Option 1: Local
1. Activate the Python environment.
2. Run the backend:
   - `cd backend`
   - `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
3. Run the dashboard:
   - `cd dashboard`
   - `npm install`
   - `npm run dev`

### Option 2: Docker Compose
1. `docker compose up --build`
2. Open:
   - Backend: http://localhost:8000/docs
   - Frontend: http://localhost:3000

## Key endpoints
- `/api/health`
- `/api/metrics`
- `/api/stats`
- `/api/funnel`
- `/api/anomalies`
- `/api/events`
- `/api/pipeline/run`

## Submission notes
This project is designed to satisfy the acceptance gate for the hackathon evaluation: it runs end to end, serves API metrics, generates events, and includes design reasoning docs.
