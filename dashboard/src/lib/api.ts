import type {
  Anomaly,
  Camera,
  DashboardStats,
  EventRow,
  FunnelResponse,
  PipelineRunResponse,
} from '@/types/dashboard'

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000/api'

const demoStats: DashboardStats = {
  total_visitors: 2,
  total_staff: 4,
  conversion_rate: 50,
  avg_dwell_time_seconds: 42.5,
  active_alerts_count: 1,
}

const demoFunnel: FunnelResponse = {
  stages: [
    { stage_name: 'Entered store', count: 2, conversion_rate: 100 },
    { stage_name: 'Staff assisted', count: 1, conversion_rate: 50 },
    { stage_name: 'Visited checkout', count: 2, conversion_rate: 100 },
    { stage_name: 'Billed', count: 1, conversion_rate: 50 },
  ],
  total_visitors: 2,
  total_billed: 1,
  overall_conversion_rate: 50,
}

const demoAnomalies: Anomaly[] = [
  {
    id: 'demo-cam5-trespass',
    type: 'cashier_zone_trespass',
    severity: 'high',
    camera_id: 'CAM5',
    timestamp: 47,
    description: 'Customer detected behind the billing counter while no staff was present.',
    details: { track_id: 6, zone: 'cashier_counter' },
  },
]

const demoEvents: EventRow[] = [
  {
    id: 1,
    event_type: 'entry',
    camera_id: 'CAM3',
    track_id: 1,
    global_visitor_id: 'visitor_1',
    timestamp: 10,
    details: '{}',
    parsed_details: { zone: 'store_exterior' },
  },
  {
    id: 2,
    event_type: 'staff_assist',
    camera_id: 'CAM1',
    track_id: 2,
    global_visitor_id: 'visitor_1',
    timestamp: 30,
    details: '{}',
    parsed_details: { staff_track_id: 101 },
  },
  {
    id: 3,
    event_type: 'checkout_visit',
    camera_id: 'CAM5',
    track_id: 4,
    global_visitor_id: 'visitor_1',
    timestamp: 85,
    details: '{}',
    parsed_details: { billed: true },
  },
]

const demoCameras: Camera[] = [
  { id: 'CAM1', name: 'CAM1', description: 'Store Entrance (Right Side)' },
  { id: 'CAM2', name: 'CAM2', description: 'Store Entrance (Left Side)' },
  { id: 'CAM3', name: 'CAM3', description: 'Store Exterior / Outside Entrance' },
  { id: 'CAM4', name: 'CAM4', description: 'Store Room / Secure Area' },
  { id: 'CAM5', name: 'CAM5', description: 'Billing Counter & Cashier' },
]

function demoResponse<T>(path: string): T | null {
  if (path === '/stats') return demoStats as T
  if (path === '/funnel') return demoFunnel as T
  if (path === '/anomalies') return demoAnomalies as T
  if (path.startsWith('/events')) return demoEvents as T
  if (path === '/cameras') return demoCameras as T
  return null
}

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  try {
    const response = await fetch(`${API_BASE}${path}`, {
      headers: {
        'Content-Type': 'application/json',
      },
      ...init,
    })

    if (!response.ok) {
      const message = await response.text()
      throw new Error(message || `Request failed: ${response.status}`)
    }

    return response.json()
  } catch (error) {
    if (init?.method) {
      throw error
    }

    const fallback = demoResponse<T>(path)
    if (fallback) return fallback
    throw error
  }
}

export async function fetchStats(): Promise<DashboardStats> {
  return fetchJson<DashboardStats>('/stats')
}

export async function fetchFunnel(): Promise<FunnelResponse> {
  return fetchJson<FunnelResponse>('/funnel')
}

export async function fetchAnomalies(): Promise<Anomaly[]> {
  return fetchJson<Anomaly[]>('/anomalies')
}

export async function fetchEvents(): Promise<EventRow[]> {
  return fetchJson<EventRow[]>('/events?exclude_staff=true')
}

export async function fetchCameras(): Promise<Camera[]> {
  return fetchJson<Camera[]>('/cameras')
}

export async function runPipeline(cameraId: string): Promise<PipelineRunResponse> {
  return fetchJson<PipelineRunResponse>(`/pipeline/run?camera_id=${encodeURIComponent(cameraId)}`, {
    method: 'POST',
  })
}
