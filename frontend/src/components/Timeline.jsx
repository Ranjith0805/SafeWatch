import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

// Shows, second by second, how sure the model is (visual) and how dangerous the sound is (audio).
export default function Timeline({ windows, config }) {
  const data = windows.map(w => ({ t: w.t, Visual: w.visual, Audio: w.audio, state: w.state, sound: w.audio_label }))
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
          <CartesianGrid stroke="#1e293b" />
          <XAxis dataKey="t" stroke="#94a3b8" unit="s" />
          <YAxis domain={[0, 1]} stroke="#94a3b8" />
          <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155' }}
            formatter={(v, name) => [`${(v * 100).toFixed(1)}%`, name]} labelFormatter={t => `${t} s`} />
          <Legend />
          <ReferenceLine y={config?.visual_high ?? 0.8} stroke="#ef4444" strokeDasharray="4 4" label={{ value: 'alarm', fill: '#ef4444', fontSize: 11 }} />
          <ReferenceLine y={config?.warning ?? 0.5} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: 'warning', fill: '#f59e0b', fontSize: 11 }} />
          <Line type="monotone" dataKey="Visual" stroke="#f43f5e" strokeWidth={2.5} dot={false} />
          <Line type="monotone" dataKey="Audio" stroke="#38bdf8" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
