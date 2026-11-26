export default function IncidentList({ incidents }) {
  if (!incidents.length) return <p className="text-sm text-slate-400">No incidents. The alarm never fired.</p>
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {incidents.map((inc, i) => (
        <div key={i} className="overflow-hidden rounded-xl border border-red-500/40 bg-slate-900">
          {inc.snapshot && <img src={inc.snapshot} alt={`Incident ${i + 1}`} className="w-full" />}
          <div className="space-y-1 p-3 text-sm">
            <div className="font-semibold text-red-300">Incident {i + 1}: {inc.start}s to {inc.end}s</div>
            <div>Visual confidence: <b>{(inc.peak_visual * 100).toFixed(1)}%</b></div>
            <div>Audio: {inc.audio_label ? `${inc.audio_label} (${(inc.peak_audio * 100).toFixed(0)}%)` : 'no danger sound'}</div>
          </div>
        </div>
      ))}
    </div>
  )
}
