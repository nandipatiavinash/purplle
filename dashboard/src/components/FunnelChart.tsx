import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { FunnelResponse } from '@/types/dashboard'

type FunnelChartProps = {
  funnel: FunnelResponse | null
}

export default function FunnelChart({ funnel }: FunnelChartProps) {
  if (!funnel) {
    return <div className="rounded-3xl border border-white/10 bg-slate-900/70 p-10 text-center text-slate-400">Loading funnel metrics...</div>
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-3xl border border-white/10 bg-slate-950/70 p-4">
          <p className="text-sm text-slate-400">Total visitors</p>
          <p className="mt-2 text-3xl font-semibold text-white">{funnel.total_visitors.toLocaleString()}</p>
        </div>
        <div className="rounded-3xl border border-white/10 bg-slate-950/70 p-4">
          <p className="text-sm text-slate-400">Overall conversion</p>
          <p className="mt-2 text-3xl font-semibold text-white">{funnel.overall_conversion_rate.toFixed(1)}%</p>
        </div>
      </div>

      <div className="h-[340px] rounded-3xl border border-white/10 bg-slate-900/70 p-4">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={funnel.stages} margin={{ top: 16, right: 12, left: 0, bottom: 0 }}>
            <CartesianGrid stroke="rgba(148,163,184,0.15)" vertical={false} />
            <XAxis dataKey="stage_name" tick={{ fill: '#94A3B8', fontSize: 12 }} />
            <YAxis tick={{ fill: '#94A3B8', fontSize: 12 }} />
            <Tooltip formatter={(value: number) => value.toLocaleString()} labelStyle={{ color: '#fff' }} contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
            <Bar dataKey="count" fill="rgb(163 80 255)" radius={[10, 10, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        {funnel.stages.map((stage) => (
          <div key={stage.stage_name} className="rounded-3xl border border-white/10 bg-slate-950/70 p-4">
            <p className="text-sm text-slate-400">{stage.stage_name}</p>
            <p className="mt-2 text-2xl font-semibold text-white">{stage.count.toLocaleString()}</p>
            <p className="mt-1 text-sm text-slate-400">{stage.conversion_rate.toFixed(1)}% of funnel</p>
          </div>
        ))}
      </div>
    </div>
  )
}
