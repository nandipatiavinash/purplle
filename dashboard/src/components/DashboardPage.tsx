'use client'

import { useMemo } from 'react'
import { useDashboardData } from '@/hooks/useDashboardData'
import KpiCard from '@/components/KpiCard'
import FunnelChart from '@/components/FunnelChart'
import AnomalyAlerts from '@/components/AnomalyAlerts'
import EventStreamTable from '@/components/EventStreamTable'
import CameraStatusGrid from '@/components/CameraStatusGrid'
import PipelineControls from '@/components/PipelineControls'

export default function DashboardPage() {
  const {
    stats,
    funnel,
    anomalies,
    events,
    cameras,
    loading,
    error,
    pipelineLoading,
    pipelineResponse,
    lastUpdated,
    refresh,
    triggerPipeline,
  } = useDashboardData()

  const summary = useMemo(
    () => [
      { label: 'Visitors', value: stats?.total_visitors.toLocaleString() ?? '-', note: 'Total visitor sessions' },
      { label: 'Staff Seen', value: stats?.total_staff.toLocaleString() ?? '-', note: 'Staff tracks identified' },
      { label: 'Conversion', value: stats ? `${stats.conversion_rate.toFixed(1)}%` : '-', note: 'Store checkout conversion' },
      { label: 'Avg. Dwell', value: stats ? `${stats.avg_dwell_time_seconds.toFixed(1)}s` : '-', note: 'Average customer dwell time' },
      { label: 'Active Alerts', value: stats?.active_alerts_count.toString() ?? '-', note: 'Open anomalies detected' },
    ],
    [stats],
  )

  return (
    <main className="min-h-screen px-4 py-6 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <div className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-sm uppercase tracking-[0.24em] text-purplle-300">Retail CCTV Operations</p>
            <h1 className="mt-2 text-3xl font-semibold text-white sm:text-4xl">Pipeline monitoring dashboard</h1>
            <p className="mt-2 max-w-2xl text-sm text-slate-300 sm:text-base">
              Live insights from the backend analytics API, with funnel metrics, anomaly detection, event stream, camera health, and trigger controls.
            </p>
          </div>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <button
              type="button"
              onClick={refresh}
              className="inline-flex items-center justify-center rounded-full border border-white/10 bg-white/5 px-4 py-2 text-sm font-medium text-white transition hover:bg-white/10"
            >
              Refresh data
            </button>
            <span className="text-sm text-slate-400">
              {lastUpdated ? `Updated ${lastUpdated.toLocaleTimeString()}` : 'Loading latest data...'}
            </span>
          </div>
        </div>

        {error ? (
          <div className="rounded-3xl border border-rose-500/30 bg-rose-500/10 p-6 text-rose-100">
            <h2 className="text-lg font-semibold">Dashboard error</h2>
            <p className="mt-2 text-sm text-rose-100/90">{error}</p>
          </div>
        ) : null}

        <section className="grid gap-4 xl:grid-cols-[repeat(5,minmax(0,1fr))]">
          {summary.map((item) => (
            <KpiCard key={item.label} label={item.label} value={item.value} note={item.note} />
          ))}
        </section>

        <section className="mt-8 grid gap-6 xl:grid-cols-[1.4fr_0.6fr]">
          <div className="frosted-card overflow-hidden px-6 py-6">
            <div className="mb-5 flex items-center justify-between gap-4">
              <div>
                <h2 className="text-xl font-semibold text-white">Conversion funnel</h2>
                <p className="mt-1 text-sm text-slate-400">Track customer progress through the checkout funnel.</p>
              </div>
            </div>
            <FunnelChart funnel={funnel} />
          </div>

          <div className="space-y-6">
            <PipelineControls
              cameras={cameras}
              onRun={triggerPipeline}
              loading={pipelineLoading}
              statusMessage={pipelineResponse?.message}
            />
            <CameraStatusGrid cameras={cameras} anomalies={anomalies} />
          </div>
        </section>

        <section className="mt-6 grid gap-6 xl:grid-cols-[0.65fr_0.35fr]">
          <div className="frosted-card overflow-hidden px-6 py-6">
            <div className="mb-5">
              <h2 className="text-xl font-semibold text-white">Event stream</h2>
              <p className="mt-1 text-sm text-slate-400">Recent semantic events from the CCTV pipeline.</p>
            </div>
            <EventStreamTable events={events} loading={loading} />
          </div>

          <div className="frosted-card overflow-hidden px-6 py-6">
            <div className="mb-5">
              <h2 className="text-xl font-semibold text-white">Anomaly alerts</h2>
              <p className="mt-1 text-sm text-slate-400">Current warnings that need operational attention.</p>
            </div>
            <AnomalyAlerts anomalies={anomalies} />
          </div>
        </section>
      </div>
    </main>
  )
}
