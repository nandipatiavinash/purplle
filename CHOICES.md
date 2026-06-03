# Engineering Choices and Trade-offs

## 1. Why SQLite?
SQLite keeps the setup lightweight and easy for reviewers to run without a dedicated database service. It is sufficient for a demo and evaluation pipeline.

## 2. Why YOLO11 nano?
The nano variant provides a strong balance between speed and accuracy for a local hackathon environment, especially when processing long clips.

## 3. Why ByteTrack?
ByteTrack improves track continuity across frames, which is important for session and conversion metrics.

## 4. Why a simple staff classifier?
The classifier uses black-shirt heuristics to approximate staff behavior quickly and keep the pipeline deterministic. It is not perfect, but it gives useful, explainable signals.

## 5. Why FastAPI + Next.js?
This combination offers a production-like stack, clear API contracts, and a polished dashboard with minimal setup overhead.

## 6. Trade-offs accepted
- We favor working end-to-end behavior over exhaustive model tuning.
- We prioritize reproducible local execution and reviewer clarity over heavy cloud dependencies.
- We use simple analytics rules rather than complex streaming infrastructure to keep the system stable during evaluation.
