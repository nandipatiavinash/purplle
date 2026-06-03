import type { EventRow } from '@/types/dashboard'

type EventStreamTableProps = {
  events: EventRow[]
  loading: boolean
}

function formatDetails(details?: string, parsed?: Record<string, unknown>) {
  if (parsed && Object.keys(parsed).length) {
    return JSON.stringify(parsed, null, 0)
  }
  return details ?? 'No details'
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

export default function EventStreamTable({ events, loading }: EventStreamTableProps) {
  if (loading) {
    return <div className="rounded-3xl border border-white/10 bg-slate-950/70 p-12 text-center text-slate-400">Loading events...</div>
  }

  if (!events.length) {
    return <div className="rounded-3xl border border-white/10 bg-slate-950/70 p-12 text-center text-slate-400">No event history found.</div>
  }

  return (
    <div className="overflow-hidden rounded-3xl border border-white/10 bg-slate-950/70">
      <div className="overflow-x-auto">
        <table className="min-w-full border-separate border-spacing-0 text-left text-sm">
          <thead className="bg-slate-900/80 text-slate-400">
            <tr>
              <th className="px-4 py-3">Time</th>
              <th className="px-4 py-3">Camera</th>
              <th className="px-4 py-3">Event</th>
              <th className="px-4 py-3">Details</th>
            </tr>
          </thead>
          <tbody>
            {events.slice(0, 14).map((event) => (
              <tr key={event.id} className="border-t border-white/10 hover:bg-slate-900/70">
                <td className="whitespace-nowrap px-4 py-4 text-slate-300">{formatTime(event.timestamp)}</td>
                <td className="whitespace-nowrap px-4 py-4 text-slate-300">{event.camera_id ?? 'N/A'}</td>
                <td className="px-4 py-4 text-slate-100">{event.event_type.replace(/_/g, ' ')}</td>
                <td className="max-w-xl px-4 py-4 text-slate-400">{formatDetails(event.details, event.parsed_details)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
