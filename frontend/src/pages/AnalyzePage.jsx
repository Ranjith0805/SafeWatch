import { useEffect, useRef, useState } from 'react'
import { Loader2, Upload, Volume2, VolumeX } from 'lucide-react'
import { alarmUrl, analyzeVideo } from '../api'
import VerdictBanner from '../components/VerdictBanner'
import Timeline from '../components/Timeline'
import IncidentList from '../components/IncidentList'
import { saveResult } from '../supabase'

export default function AnalyzePage({ config, health, session }) {
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [useAudio, setUseAudio] = useState(true)
  const [sound, setSound] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [saved, setSaved] = useState('')
  const audioOn = health ? health.audio_enabled : true
  const siren = useRef(null)

  useEffect(() => () => preview && URL.revokeObjectURL(preview), [preview])

  function pick(f) {
    if (!f) return
    setFile(f); setResult(null); setError('')
    setPreview(URL.createObjectURL(f))
  }

  async function run() {
    setBusy(true); setError(''); setResult(null); setSaved('')
    try {
      const r = await analyzeVideo(file, useAudio && audioOn)
      setResult(r)
      if (session) saveResult(r, file.name).then(() => setSaved('Saved to your history.')).catch(e => setSaved(`Not saved: ${e.message}`))
      else setSaved('Sign in to keep a history of your results.')
      if (r.verdict === 'ALARM' && sound) siren.current?.play().catch(() => {})
    } catch (e) {
      setError(e.message.includes('fetch') ? 'Cannot reach the AI brain. It may be waking up, try again in a minute.' : e.message)
    } finally {
      setBusy(false)
    }
  }

  const detail = result && (result.verdict === 'ALARM'
    ? `First alarm at ${result.first_alarm}s · peak confidence ${(result.peak_visual * 100).toFixed(1)}%`
    : `Peak confidence ${(result.peak_visual * 100).toFixed(1)}% · ${result.duration}s video`)

  return (
    <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
      <audio ref={siren} src={alarmUrl} preload="auto" />
      <section className="space-y-4">
        <label
          onDragOver={e => e.preventDefault()}
          onDrop={e => { e.preventDefault(); pick(e.dataTransfer.files[0]) }}
          className="flex cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-slate-700 bg-slate-900 p-8 text-center hover:border-red-500/60">
          <Upload className="h-8 w-8 text-slate-400" />
          <span className="font-medium">{file ? file.name : 'Drop a CCTV video or click to choose'}</span>
          <span className="text-xs text-slate-500">mp4, avi, mov, mkv, webm · {audioOn ? 'up to 100 MB' : 'up to 30 MB, first 60 seconds'}</span>
          <input type="file" accept="video/*" className="hidden" onChange={e => pick(e.target.files[0])} />
        </label>
        {preview && <video src={preview} controls className="w-full rounded-xl border border-slate-800" />}
        <div className="flex items-center justify-between text-sm">
          {audioOn ? <label className="flex items-center gap-2">
            <input type="checkbox" checked={useAudio} onChange={e => setUseAudio(e.target.checked)} />
            Listen to audio too
          </label> : <span className="text-xs text-slate-500">Video only on the free server</span>}
          <button onClick={() => setSound(!sound)} className="flex items-center gap-1 text-slate-400 hover:text-slate-200">
            {sound ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />} Siren {sound ? 'on' : 'off'}
          </button>
        </div>
        <button disabled={!file || busy} onClick={run}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-red-600 py-3 font-semibold hover:bg-red-500 disabled:opacity-40">
          {busy ? <><Loader2 className="h-5 w-5 animate-spin" /> Analysing…</> : 'Analyse video'}
        </button>
        {error && <p className="rounded-lg bg-red-950 p-3 text-sm text-red-300">{error}</p>}
        {saved && <p className="text-xs text-slate-400">{saved}</p>}
      </section>

      <section className="space-y-6">
        {!result && !busy && (
          <div className="flex h-full min-h-64 items-center justify-center rounded-2xl border border-slate-800 text-slate-500">
            Results will appear here
          </div>
        )}
        {result && <>
          <VerdictBanner verdict={result.verdict} detail={detail} />
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <Stat label="Peak confidence" value={`${(result.peak_visual * 100).toFixed(1)}%`} />
            <Stat label="Video length" value={`${result.duration}s`} />
            <Stat label="Audio track" value={result.has_audio ? 'Yes' : 'None'} />
            <Stat label="Processed in" value={`${result.processing_sec}s`} />
          </div>
          <Card title="Second-by-second timeline">
            <Timeline windows={result.windows} config={config} />
            {result.windows.length < 3 && <p className="mt-2 text-xs text-slate-500">
              Clip is shorter than the 3 checks the alarm needs in a row, so it can reach WARNING at most.</p>}
          </Card>
          <Card title="Incident log"><IncidentList incidents={result.incidents} /></Card>
        </>}
      </section>
    </div>
  )
}

function Stat({ label, value }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-3">
      <div className="text-xs text-slate-400">{label}</div>
      <div className="text-lg font-semibold">{value}</div>
    </div>
  )
}

export function Card({ title, children }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
      <h3 className="mb-3 font-semibold text-slate-300">{title}</h3>
      {children}
    </div>
  )
}
