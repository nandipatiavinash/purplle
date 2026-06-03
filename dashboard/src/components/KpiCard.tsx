type KpiCardProps = {
  label: string
  value: string
  note: string
}

export default function KpiCard({ label, value, note }: KpiCardProps) {
  return (
    <div className="frosted-card p-6">
      <p className="text-sm font-semibold uppercase tracking-[0.24em] text-purplle-200">{label}</p>
      <p className="mt-4 text-4xl font-semibold text-white">{value}</p>
      <p className="mt-3 text-sm leading-6 text-slate-400">{note}</p>
    </div>
  )
}
