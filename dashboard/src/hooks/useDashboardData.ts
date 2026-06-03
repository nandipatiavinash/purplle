'use client'

import { useEffect, useMemo, useState } from 'react'
import {
  fetchAnomalies,
  fetchCameras,
  fetchEvents,
  fetchFunnel,
  fetchStats,
  runPipeline,
} from '@/lib/api'
import type {
  Anomaly,
  Camera,
  DashboardStats,
  EventRow,
  FunnelResponse,
  PipelineRunResponse,
} from '@/types/dashboard'

const POLL_INTERVAL_MS = 10000

export function useDashboardData() {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [funnel, setFunnel] = useState<FunnelResponse | null>(null)
  const [anomalies, setAnomalies] = useState<Anomaly[]>([])
  const [events, setEvents] = useState<EventRow[]>([])
  const [cameras, setCameras] = useState<Camera[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [pipelineResponse, setPipelineResponse] = useState<PipelineRunResponse | null>(null)
  const [pipelineLoading, setPipelineLoading] = useState(false)
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null)

  const loadDashboard = async () => {
    setLoading(true)
    setError(null)

    try {
      const [statsRes, funnelRes, anomaliesRes, eventsRes, camerasRes] = await Promise.all([
        fetchStats(),
        fetchFunnel(),
        fetchAnomalies(),
        fetchEvents(),
        fetchCameras(),
      ])

      setStats(statsRes)
      setFunnel(funnelRes)
      setAnomalies(anomaliesRes)
      setEvents([...eventsRes].reverse())
      setCameras(camerasRes)
      setLastUpdated(new Date())
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Unable to load dashboard data.'
      setError(message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadDashboard()
    const interval = window.setInterval(loadDashboard, POLL_INTERVAL_MS)
    return () => window.clearInterval(interval)
  }, [])

  const refresh = async () => {
    await loadDashboard()
  }

  const triggerPipeline = async (cameraId: string) => {
    setPipelineLoading(true)
    setError(null)

    try {
      const response = await runPipeline(cameraId)
      setPipelineResponse(response)
      await loadDashboard()
      return response
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Pipeline trigger failed.'
      setError(message)
      throw new Error(message)
    } finally {
      setPipelineLoading(false)
    }
  }

  const summary = useMemo(
    () => ({
      stats,
      funnel,
      anomalies,
      events,
      cameras,
      pipelineResponse,
      loading,
      error,
      pipelineLoading,
      lastUpdated,
    }),
    [stats, funnel, anomalies, events, cameras, pipelineResponse, loading, error, pipelineLoading, lastUpdated],
  )

  return {
    ...summary,
    refresh,
    triggerPipeline,
  }
}
