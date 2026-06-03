import type { Anomaly } from '@/types/dashboard'

type AnomalyAlertsProps = {
  anomalies: Anomaly[]
}

const severityStyles: Record<string, string> = {
  low: 'bg-emerald-500/10 text-emerald-200 border-emerald-500/20',
  medium: 'bg-amber-500/10 text-amber-200 border-amber-500/20',
  high: 'bg-rose-500/10 text-rose-200 border-rose-500/20',
}

function formatTime(timestamp: number) {
  const totalSeconds = Math.max(Math.floor(timestamp), 0)
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = totalSeconds % 60

  const formatted = [hours, minutes, seconds]
    .map((value) => String(value).padStart(2, '0'))
    .join(':')

  return hours > 0 ? formatted : formatted.slice(3)
}

export default function AnomalyAlerts({ anomalies }: AnomalyAlertsProps) {
  if (!anomalies.length) {
    return <div className="rounded-3xl border border-white/10 bg-slate-950/70 p-6 text-center text-slate-400">No active anomaly alerts.</div>
  }

  return (
    <div className="space-y-4">
      {anomalies.map((alert) => (
        <div
          key={alert.id}
          className={`rounded-3xl border px-4 py-4 shadow-sm ${severityStyles[alert.severity] ?? 'border-slate-700 bg-slate-950/70'}`}
        >
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-sm uppercase tracking-[0.2em] text-slate-400">{alert.type.replace(/_/g, ' ')}</p>
              <h3 className="mt-2 text-lg font-semibold text-white">{alert.description}</h3>
            </div>
            <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs uppercase tracking-[0.18em] text-slate-200">
              {alert.severity}
            </span>
          </div>
          <div className="mt-3 grid gap-2 sm:grid-cols-2">
            <p className="text-sm text-slate-400">Camera: <span className="text-slate-100">{alert.camera_id}</span></p>
            <p className="text-sm text-slate-400">Detected: <span className="text-slate-100">{formatTime(alert.timestamp)}</span></p>
          </div>
        </div>
      ))}
    </div>
  )
}
