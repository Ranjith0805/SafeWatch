import { useEffect, useState } from 'react'
import { Shield } from 'lucide-react'
import { getConfig, getHealth } from './api'
import AnalyzePage from './pages/AnalyzePage'
import LivePage from './pages/LivePage'
import HowItWorks from './pages/HowItWorks'

const TABS = [['analyze', 'Analyse video'], ['live', 'Live camera'], ['how', 'How it works']]

export default function App() {
  const [tab, setTab] = useState('analyze')
  const [health, setHealth] = useState(null)
  const [config, setConfig] = useState(null)

  useEffect(() => {
    getHealth().then(setHealth).catch(() => setHealth(null))
    getConfig().then(setConfig).catch(() => {})
  }, [])

  const online = health?.model_loaded
  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-800 bg-slate-950/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-4 px-4 py-4">
          <div className="flex items-center gap-2 text-xl font-bold"><Shield className="h-6 w-6 text-red-500" /> SafeWatch</div>
          <nav className="flex gap-1">
            {TABS.map(([id, label]) => (
              <button key={id} onClick={() => setTab(id)}
                className={`rounded-lg px-3 py-1.5 text-sm ${tab === id ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-white'}`}>{label}</button>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2 text-xs text-slate-400">
            <span className={`h-2 w-2 rounded-full ${online ? 'bg-emerald-500' : 'bg-red-500'}`} />
            {online ? 'AI brain online' : 'AI brain offline'}
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8">
        {tab === 'analyze' && <AnalyzePage config={config} />}
        {tab === 'live' && <LivePage config={config} />}
        {tab === 'how' && <HowItWorks config={config} health={health} />}
      </main>
      <footer className="pb-8 text-center text-xs text-slate-600">SafeWatch · AI violence detection for CCTV · MobileNetV2 + Bi-LSTM + YAMNet</footer>
    </div>
  )
}
