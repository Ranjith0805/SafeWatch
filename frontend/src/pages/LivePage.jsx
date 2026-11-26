import { useEffect, useRef, useState } from 'react'
import { Camera, CameraOff } from 'lucide-react'
import { Line, LineChart, ReferenceLine, ResponsiveContainer, YAxis } from 'recharts'
import { alarmUrl, analyzeFrames } from '../api'
import VerdictBanner from '../components/VerdictBanner'
import { Card } from './AnalyzePage'

const FPS = 4            // grab 4 frames a second
const SEQ = 16           // 16 frames = the last 4 seconds, same as training

export default function LivePage({ config }) {
  const video = useRef(null), canvas = useRef(null), siren = useRef(null)
  const buffer = useRef([]), streak = useRef(0), busy = useRef(false)
  const [on, setOn] = useState(false)
  const [state, setState] = useState('NORMAL')
  const [score, setScore] = useState(0)
  const [history, setHistory] = useState([])
  const [error, setError] = useState('')
  const [log, setLog] = useState([])

  const high = config?.visual_high ?? 0.8, warn = config?.warning ?? 0.5, need = config?.persist_windows ?? 3

  async function start() {
    setError('')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 }, audio: false })
      video.current.srcObject = stream
      await video.current.play()
      buffer.current = []; streak.current = 0; setHistory([]); setOn(true)
    } catch {
      setError('Camera permission was blocked. Allow the camera in your browser and try again.')
    }
  }

  function stop() {
    video.current?.srcObject?.getTracks().forEach(t => t.stop())
    if (video.current) video.current.srcObject = null
    siren.current?.pause()
    setOn(false); setState('NORMAL'); setScore(0)
  }

  useEffect(() => () => stop(), [])   // stop the camera when leaving the page

  // capture frames
  useEffect(() => {
    if (!on) return
    const id = setInterval(() => {
      const v = video.current, c = canvas.current
      if (!v || !v.videoWidth) return
      c.width = 224; c.height = 224
      c.getContext('2d').drawImage(v, 0, 0, 224, 224)
      buffer.current.push(c.toDataURL('image/jpeg', 0.8))
      if (buffer.current.length > SEQ) buffer.current.shift()
    }, 1000 / FPS)
    return () => clearInterval(id)
  }, [on])

  // ask the brain once a second
  useEffect(() => {
    if (!on) return
    const id = setInterval(async () => {
      if (busy.current || buffer.current.length < SEQ) return
      busy.current = true
      try {
        const { visual } = await analyzeFrames([...buffer.current])
        streak.current = visual >= high ? streak.current + 1 : 0
        const s = streak.current >= need ? 'ALARM' : visual >= warn ? 'WARNING' : 'NORMAL'
        setScore(visual); setState(s)
        setHistory(h => [...h.slice(-59), { v: visual }])
        if (s === 'ALARM') {
          siren.current?.play().catch(() => {})
          if (streak.current === need) {
            setLog(l => [{ time: new Date().toLocaleTimeString(), score: visual, img: buffer.current.at(-1) }, ...l].slice(0, 12))
          }
        }
      } catch (e) {
        setError(e.message.includes('fetch') ? 'Cannot reach the backend. Is it running?' : e.message)
      } finally {
        busy.current = false
      }
    }, 1000)
    return () => clearInterval(id)
  }, [on, high, warn, need])

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
      <audio ref={siren} src={alarmUrl} preload="auto" loop />
      <canvas ref={canvas} className="hidden" />
      <section className="space-y-4">
        <div className={`relative overflow-hidden rounded-2xl border-4 bg-black ${state === 'ALARM' ? 'border-red-500' : state === 'WARNING' ? 'border-amber-400' : 'border-slate-800'}`}>
          <video ref={video} muted playsInline className="aspect-video w-full object-cover" />
          {!on && <div className="absolute inset-0 flex items-center justify-center text-slate-500">Camera is off</div>}
          {on && <div className="absolute left-3 top-3 flex items-center gap-2 rounded-full bg-black/60 px-3 py-1 text-xs">
            <span className="h-2 w-2 animate-pulse rounded-full bg-red-500" /> LIVE · {(score * 100).toFixed(0)}%
          </div>}
        </div>
        <button onClick={on ? stop : start}
          className={`flex w-full items-center justify-center gap-2 rounded-xl py-3 font-semibold ${on ? 'bg-slate-700 hover:bg-slate-600' : 'bg-red-600 hover:bg-red-500'}`}>
          {on ? <><CameraOff className="h-5 w-5" /> Stop camera</> : <><Camera className="h-5 w-5" /> Start live monitoring</>}
        </button>
        {error && <p className="rounded-lg bg-red-950 p-3 text-sm text-red-300">{error}</p>}
      </section>
      <section className="space-y-4">
        <VerdictBanner verdict={state} detail={on ? `Checking the last 4 seconds, every second` : 'Start the camera to begin'} />
        <Card title="Last 60 seconds">
          <div className="h-32">
            <ResponsiveContainer>
              <LineChart data={history}>
                <YAxis domain={[0, 1]} hide />
                <ReferenceLine y={high} stroke="#ef4444" strokeDasharray="4 4" />
                <ReferenceLine y={warn} stroke="#f59e0b" strokeDasharray="4 4" />
                <Line type="monotone" dataKey="v" stroke="#f43f5e" strokeWidth={2} dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card title="Alarm log">
          {!log.length ? <p className="text-sm text-slate-400">No alarms yet.</p> :
            <div className="space-y-2">{log.map((l, i) => (
              <div key={i} className="flex items-center gap-3 text-sm">
                <img src={l.img} alt="" className="h-12 w-12 rounded object-cover" />
                <div><div className="font-medium text-red-300">{l.time}</div><div className="text-slate-400">{(l.score * 100).toFixed(1)}% confidence</div></div>
              </div>))}
            </div>}
        </Card>
      </section>
    </div>
  )
}
