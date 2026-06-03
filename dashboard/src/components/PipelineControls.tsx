import type { Camera, PipelineRunResponse } from '@/types/dashboard'

type PipelineControlsProps = {
  cameras: Camera[]
  onRun: (cameraId: string) => Promise<PipelineRunResponse>
  loading: boolean
  statusMessage?: string
}

export default function PipelineControls({ cameras, onRun, loading, statusMessage }: PipelineControlsProps) {
  return (
    <div className="frosted-card p-6">
      <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-white">Pipeline controls</h2>
          <p className="mt-1 text-sm text-slate-400">Trigger batch processing per camera feed on demand.</p>
        </div>
        {statusMessage ? <p className="text-sm text-slate-300">{statusMessage}</p> : null}
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        {cameras.map((camera) => (
          <button
            key={camera.id}
            type="button"
            disabled={loading}
            onClick={() => onRun(camera.id)}
            className="inline-flex h-14 items-center justify-between rounded-3xl border border-white/10 bg-slate-900/80 px-4 text-left text-sm font-medium text-white transition hover:border-purplle-400 hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <span>
              <span className="block text-xs text-slate-400">{camera.id}</span>
              <span className="text-base font-semibold">Run processing</span>
            </span>
            <span className="rounded-full bg-white/5 px-3 py-1 text-xs uppercase tracking-[0.18em] text-slate-200">{loading ? 'Triggering' : 'Start'}</span>
          </button>
        ))}
      </div>
    </div>
  )
}
