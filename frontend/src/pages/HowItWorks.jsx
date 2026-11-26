import { Card } from './AnalyzePage'

const STEPS = [
  ['1. Eyes: MobileNetV2', 'Every video is cut into 4-second windows. From each window we take 16 frames. A MobileNetV2 network (pre-trained on ImageNet) turns each frame into 1,280 numbers that describe what is in it.'],
  ['2. Memory: Bi-LSTM', 'The 16 frame descriptions go into a Bidirectional LSTM, which reads them forwards and backwards in time. It learns motion: a punch looks different from a hug because of how it moves. It outputs one number: how likely the window is violent (0 to 1).'],
  ['3. Ears: YAMNet', 'If the video has sound, Google\'s YAMNet listens for 16 danger sounds such as screaming, glass breaking and gunshots.'],
  ['4. Decision: alarm rule', 'One suspicious second is not enough. The alarm fires only when visual confidence is at least 80% for 3 windows in a row, or at least 60% with a danger sound for 2 windows in a row. This cuts false alarms.'],
]

export default function HowItWorks({ config, health }) {
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <Card title="How SafeWatch decides">
        <div className="space-y-4">
          {STEPS.map(([h, p]) => <div key={h}><div className="font-semibold text-red-300">{h}</div><p className="text-sm text-slate-300">{p}</p></div>)}
        </div>
      </Card>
      <Card title="Model results">
        <ul className="space-y-1 text-sm text-slate-300">
          <li>Data: 1,951 RLVS videos + 2,000 RWF-2000 CCTV clips + 300 SCFD CCTV clips, with CCTV-style copies of RLVS</li>
          <li>Test accuracy: <b>84.6%</b> overall on 857 unseen videos (71.6% on real CCTV, 95.4% on RLVS)</li>
          <li>Training: features from MobileNetV2, then the Bi-LSTM trained on a laptop CPU</li>
        </ul>
      </Card>
      <Card title="System">
        <ul className="space-y-1 text-sm text-slate-300">
          <li>Frontend: React + Vite + Tailwind (this page)</li>
          <li>Backend: FastAPI (Python) serving TensorFlow models</li>
          <li>Backend status: <b>{health ? (health.model_loaded ? 'online, model loaded' : 'loading') : 'offline'}</b>{health && `, audio ${health.audio_enabled ? 'on' : 'off'}`}</li>
          {config && <li>Thresholds: warning {config.warning}, alarm {config.visual_high} for {config.persist_windows} windows</li>}
        </ul>
      </Card>
    </div>
  )
}

