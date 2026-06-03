from pydantic import BaseModel, ConfigDict, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# ----------------------------------------------------
# DB Entity Schemas
# ----------------------------------------------------

class CameraBase(BaseModel):
    id: str
    name: str
    description: Optional[str] = None

class CameraCreate(CameraBase):
    pass

class CameraSchema(CameraBase):
    model_config = ConfigDict(from_attributes=True)

class TrackBase(BaseModel):
    camera_id: str
    track_id: int
    global_visitor_id: str
    label: str  # "staff" or "customer"
    start_time: float
    end_time: float

class TrackCreate(TrackBase):
    pass

class TrackSchema(TrackBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class DetectionBase(BaseModel):
    camera_id: str
    track_id: int
    frame_idx: int
    timestamp: float
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float

class DetectionCreate(DetectionBase):
    pass

class DetectionSchema(DetectionBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class EventBase(BaseModel):
    event_type: str
    track_id: Optional[int] = None
    global_visitor_id: Optional[str] = None
    camera_id: Optional[str] = None
    timestamp: float
    details: Optional[str] = None  # JSON string

class EventCreate(EventBase):
    pass

class EventSchema(EventBase):
    id: int
    created_at: datetime
    parsed_details: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)

class VisitorSessionBase(BaseModel):
    global_visitor_id: str
    entered_store: bool = False
    explored_store: bool = False
    visited_storeroom: bool = False
    visited_cash_counter: bool = False
    billed: bool = False
    path_taken: str = ""

class VisitorSessionCreate(VisitorSessionBase):
    first_seen: datetime
    last_seen: datetime
    billing_time: Optional[datetime] = None

class VisitorSessionSchema(VisitorSessionBase):
    id: int
    first_seen: datetime
    last_seen: datetime
    billing_time: Optional[datetime] = None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# ----------------------------------------------------
# Analytics & API Response Schemas
# ----------------------------------------------------

class FunnelStage(BaseModel):
    stage_name: str
    count: int
    conversion_rate: float  # Percentage of initial stage

class FunnelResponse(BaseModel):
    stages: List[FunnelStage]
    total_visitors: int
    total_billed: int
    overall_conversion_rate: float

class AnomalyResponse(BaseModel):
    id: str  # Unique generated string
    type: str  # "unaccompanied_storeroom_entry", "unauthorized_cash_access", "waiting_time_exceeded"
    severity: str  # "low", "medium", "high"
    camera_id: str
    timestamp: float
    description: str
    details: Dict[str, Any]

class DashboardStats(BaseModel):
    total_visitors: int
    total_staff: int
    conversion_rate: float
    avg_dwell_time_seconds: float
    active_alerts_count: int

class PipelineRunResponse(BaseModel):
    status: str
    camera_id: str
    tracks_processed: int
    detections_processed: int
    message: str
