import type { Anomaly, Camera } from '@/types/dashboard'

type CameraStatusGridProps = {
  cameras: Camera[]
  anomalies: Anomaly[]
}

const statusClass = {
  healthy: 'bg-emerald-500/10 text-emerald-200 border-emerald-500/20',
  warning: 'bg-amber-500/10 text-amber-200 border-amber-500/20',
  offline: 'bg-slate-700/70 text-slate-200 border-slate-600',
}

export default function CameraStatusGrid({ cameras, anomalies }: CameraStatusGridProps) {
  if (!cameras.length) {
    return <div className="rounded-3xl border border-white/10 bg-slate-950/70 p-8 text-center text-slate-400">No camera units available.</div>
  }

  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {cameras.map((camera) => {
        const issues = anomalies.filter((item) => item.camera_id === camera.id)
        const severity = issues.length > 0 ? 'warning' : 'healthy'

        return (
          <div key={camera.id} className="rounded-3xl border border-white/10 bg-slate-950/70 p-5 shadow-sm">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-sm font-semibold uppercase tracking-[0.18em] text-slate-400">{camera.id}</p>
                <p className="mt-2 text-lg font-semibold text-white">{camera.name}</p>
                <p className="mt-2 text-sm text-slate-400">{camera.description ?? 'Retail floor camera feed'}</p>
              </div>
              <span className={`rounded-full border px-3 py-1 text-xs uppercase tracking-[0.18em] ${statusClass[severity]}`}>
                {issues.length > 0 ? `${issues.length} alert${issues.length > 1 ? 's' : ''}` : 'Healthy'}
              </span>
            </div>
            <div className="mt-5 flex flex-wrap gap-2 text-sm text-slate-300">
              <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1">Video feed ready</span>
              <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1">Active model connection</span>
            </div>
          </div>
        )
      })}
    </div>
  )
}
