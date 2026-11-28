import { useState } from 'react'
import { Loader2 } from 'lucide-react'
import { supabase } from '../supabase'

export default function AuthBox({ onDone }) {
  const [mode, setMode] = useState('in')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')

  async function submit(e) {
    e.preventDefault()
    setBusy(true); setMsg('')
    const fn = mode === 'in' ? supabase.auth.signInWithPassword : supabase.auth.signUp
    const { data, error } = await fn.call(supabase.auth, { email, password })
    setBusy(false)
    if (error) return setMsg(error.message)
    if (mode === 'up' && !data.session) return setMsg('Account made. Check your email and click the link, then sign in.')
    onDone?.()
  }

  return (
    <form onSubmit={submit} className="mx-auto max-w-sm space-y-3 rounded-2xl border border-slate-800 bg-slate-900 p-6">
      <h2 className="text-lg font-semibold">{mode === 'in' ? 'Sign in' : 'Create account'}</h2>
      <p className="text-sm text-slate-400">Signed-in users get every analysis saved to their alarm history.</p>
      <input type="email" required placeholder="Email" value={email} onChange={e => setEmail(e.target.value)}
        className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2" />
      <input type="password" required minLength={6} placeholder="Password (6+ characters)" value={password}
        onChange={e => setPassword(e.target.value)}
        className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2" />
      <button disabled={busy} className="flex w-full items-center justify-center gap-2 rounded-lg bg-red-600 py-2 font-semibold hover:bg-red-500 disabled:opacity-40">
        {busy && <Loader2 className="h-4 w-4 animate-spin" />}{mode === 'in' ? 'Sign in' : 'Sign up'}
      </button>
      {msg && <p className="text-sm text-amber-300">{msg}</p>}
      <button type="button" onClick={() => { setMode(mode === 'in' ? 'up' : 'in'); setMsg('') }}
        className="text-sm text-slate-400 hover:text-white">
        {mode === 'in' ? 'No account? Create one' : 'Have an account? Sign in'}
      </button>
    </form>
  )
}
