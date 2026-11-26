import { ShieldCheck, ShieldAlert, Siren } from 'lucide-react'

const STYLES = {
  NORMAL: { cls: 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300', Icon: ShieldCheck, text: 'All normal' },
  WARNING: { cls: 'bg-amber-500/15 border-amber-500/40 text-amber-300', Icon: ShieldAlert, text: 'Suspicious activity' },
  ALARM: { cls: 'bg-red-600/20 border-red-500 text-red-300 animate-pulse', Icon: Siren, text: 'VIOLENCE DETECTED' },
}

export default function VerdictBanner({ verdict, detail }) {
  const s = STYLES[verdict] || STYLES.NORMAL
  return (
    <div className={`flex items-center gap-4 rounded-2xl border p-5 ${s.cls}`}>
      <s.Icon className="h-10 w-10 shrink-0" />
      <div>
        <div className="text-xs uppercase tracking-widest opacity-70">{verdict}</div>
        <div className="text-2xl font-bold">{s.text}</div>
        {detail && <div className="mt-1 text-sm opacity-80">{detail}</div>}
      </div>
    </div>
  )
}
