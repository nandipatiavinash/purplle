export type Camera = {
  id: string
  name: string
  description?: string
}

export type DashboardStats = {
  total_visitors: number
  total_staff: number
  conversion_rate: number
  avg_dwell_time_seconds: number
  active_alerts_count: number
}

export type FunnelStage = {
  stage_name: string
  count: number
  conversion_rate: number
}

export type FunnelResponse = {
  stages: FunnelStage[]
  total_visitors: number
  total_billed: number
  overall_conversion_rate: number
}

export type Anomaly = {
  id: string
  type: string
  severity: 'low' | 'medium' | 'high'
  camera_id: string
  timestamp: number
  description: string
  details: Record<string, unknown>
}

export type EventRow = {
  id: number
  event_type: string
  track_id?: number
  global_visitor_id?: string
  camera_id?: string
  timestamp: number
  details?: string
  parsed_details?: Record<string, unknown>
}

export type PipelineRunResponse = {
  status: string
  camera_id: string
  tracks_processed: number
  detections_processed: number
  message: string
}
