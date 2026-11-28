import { useEffect, useState } from 'react'
import { Loader2, Trash2 } from 'lucide-react'
import { deleteResult, listResults } from '../supabase'
import AuthBox from '../components/AuthBox'

const COLORS = { ALARM: 'bg-red-600', WARNING: 'bg-amber-500', NORMAL: 'bg-emerald-600' }

export default function HistoryPage({ session }) {
  const [rows, setRows] = useState(null)
  const [error, setError] = useState('')

  async function load() {
    setError('')
    try { setRows(await listResults()) } catch (e) { setError(e.message) }
  }
  useEffect(() => { if (session) load() }, [session])

  if (!session) return <AuthBox />
  if (error) return <p className="rounded-lg bg-red-950 p-3 text-sm text-red-300">{error}</p>
  if (!rows) return <Loader2 className="mx-auto h-6 w-6 animate-spin text-slate-400" />
  if (!rows.length) return <p className="text-center text-slate-500">No analyses saved yet. Analyse a video and it will show up here.</p>

  return (
    <div className="overflow-x-auto rounded-2xl border border-slate-800">
      <table className="w-full text-left text-sm">
        <thead className="bg-slate-900 text-slate-400">
          <tr><th className="p-3">When</th><th className="p-3">Video</th><th className="p-3">Verdict</th>
            <th className="p-3">Peak</th><th className="p-3">First alarm</th><th className="p-3">Length</th><th className="p-3" /></tr>
        </thead>
        <tbody>
          {rows.map(r => (
            <tr key={r.id} className="border-t border-slate-800">
              <td className="p-3 text-slate-400">{new Date(r.created_at).toLocaleString()}</td>
              <td className="p-3">{r.file_name || r.source}</td>
              <td className="p-3"><span className={`rounded px-2 py-0.5 text-xs font-semibold ${COLORS[r.verdict] || 'bg-slate-700'}`}>{r.verdict}</span></td>
              <td className="p-3">{r.peak_visual != null ? `${(r.peak_visual * 100).toFixed(1)}%` : '-'}</td>
              <td className="p-3">{r.first_alarm != null ? `${r.first_alarm}s` : '-'}</td>
              <td className="p-3">{r.duration != null ? `${r.duration}s` : '-'}</td>
              <td className="p-3">
                <button onClick={async () => { await deleteResult(r.id); load() }} className="text-slate-500 hover:text-red-400">
                  <Trash2 className="h-4 w-4" />
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
