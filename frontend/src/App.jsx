import { useEffect, useState } from 'react'
import { LogOut, Shield } from 'lucide-react'
import { getConfig, getHealth } from './api'
import { supabase } from './supabase'
import AnalyzePage from './pages/AnalyzePage'
import LivePage from './pages/LivePage'
import HowItWorks from './pages/HowItWorks'
import HistoryPage from './pages/HistoryPage'

const TABS = [['analyze', 'Analyse video'], ['live', 'Live camera'], ['history', 'History'], ['how', 'How it works']]

export default function App() {
  const [tab, setTab] = useState('analyze')
  const [health, setHealth] = useState(null)
  const [config, setConfig] = useState(null)
  const [session, setSession] = useState(null)

  // The free server sleeps when idle and takes about a minute to wake, so keep checking until it answers.
  useEffect(() => {
    let stop = false, timer
    const check = () => getHealth()
      .then(h => { if (stop) return; setHealth(h); getConfig().then(setConfig).catch(() => {}) })
      .catch(() => { if (!stop) timer = setTimeout(check, 8000) })
    check()
    return () => { stop = true; clearTimeout(timer) }
  }, [])

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session))
    const { data } = supabase.auth.onAuthStateChange((_e, s) => setSession(s))
    return () => data.subscription.unsubscribe()
  }, [])

  const online = health?.model_loaded
  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-800 bg-slate-950/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-4 px-4 py-4">
          <div className="flex items-center gap-2 text-xl font-bold"><Shield className="h-6 w-6 text-red-500" /> SafeWatch</div>
          <nav className="flex flex-wrap gap-1">
            {TABS.map(([id, label]) => (
              <button key={id} onClick={() => setTab(id)}
                className={`rounded-lg px-3 py-1.5 text-sm ${tab === id ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-white'}`}>{label}</button>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-4 text-xs text-slate-400">
            <span className="flex items-center gap-2">
              <span className={`h-2 w-2 rounded-full ${online ? 'bg-emerald-500' : 'bg-amber-500 animate-pulse'}`} />
              {online ? 'AI brain online' : 'AI brain waking up…'}
            </span>
            {session
              ? <button onClick={() => supabase.auth.signOut()} className="flex items-center gap-1 hover:text-white">
                  {session.user.email} <LogOut className="h-3.5 w-3.5" /></button>
              : <button onClick={() => setTab('history')} className="hover:text-white">Sign in</button>}
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8">
        {tab === 'analyze' && <AnalyzePage config={config} health={health} session={session} />}
        {tab === 'live' && <LivePage config={config} />}
        {tab === 'history' && <HistoryPage session={session} />}
        {tab === 'how' && <HowItWorks config={config} health={health} />}
      </main>
      <footer className="pb-8 text-center text-xs text-slate-600">SafeWatch · AI violence detection for CCTV · MobileNetV2 + Bi-LSTM + YAMNet</footer>
    </div>
  )
}
