# SafeWatch – AI Violence Detection for CCTV

Full-stack deep learning system that watches CCTV footage and flags violence. Upload a clip or use a live camera; the AI scores every second of video and raises an alarm only when the violence is sustained.

**Live demo:** https://safe-watch-sigma.vercel.app
**API docs:** https://safewatch-api-5ztz.onrender.com/docs
**Model weights:** https://huggingface.co/ranjith9676/safewatch-model

> Deep Learning project · B.Tech CSE · Amity University Rajasthan
> The free API server sleeps after 15 idle minutes; the first request takes about a minute to wake it.

## Features
- Analyse an uploaded video: verdict (NORMAL / WARNING / ALARM), second-by-second timeline, incident log, siren
- Live camera mode (browser webcam, scored every few seconds)
- Sign up / sign in, with every analysis saved to a personal History (Supabase, row-level security)
- Full model (TensorFlow + YAMNet audio) for local use, lite TFLite model for free cloud hosting

## Architecture
```
 ┌──────────────────┐   video / frames   ┌───────────────────────────┐
 │  Frontend        │ ─────────────────▶ │  Backend API (FastAPI)    │
 │  React + Vite    │ ◀───────────────── │  Docker on Render         │
 │  Tailwind        │   scores, verdict  │  loads model from HF Hub  │
 │  (Vercel)        │                    └─────────────┬─────────────┘
 └────────┬─────────┘                                  │
          │ login + history                            ▼
          ▼                          MobileNetV2 → Bi-LSTM → alarm rule
 ┌──────────────────┐                (+ YAMNet audio in full mode)
 │  Supabase        │
 │  Auth + Postgres │
 └──────────────────┘
```

## How the AI works
1. **Eyes:** 16 frames from every 4-second window → **MobileNetV2** (ImageNet, frozen) → 1,280 features per frame.
2. **Motion:** a **Bidirectional LSTM** reads the 16 feature vectors in order and learns motion patterns (punch, push, fall) → violence probability.
3. **Ears (full mode):** **YAMNet** scores danger sounds such as screaming, glass breaking and gunshots.
4. **Alarm rule:** visual ≥ 0.80 for 3 windows in a row, **or** visual ≥ 0.60 with audio ≥ 0.30 for 2 windows → ALARM. Visual ≥ 0.50 → WARNING. One noisy second can't trigger it.

## Data and results
| Dataset | What it is |
|---|---|
| RLVS (Soliman et al., 2019) | 2,000 clips, mostly phone/YouTube video |
| SCFD (surveillance fight dataset) | real CCTV clips |
| RWF-2000 | 2,000 real-world surveillance clips |

**Model v4** (real CCTV oversampled 4× during training), tested on 857 unseen videos:

| Test set | Accuracy |
|---|---|
| Overall | **84.6%** |
| RLVS | 95.4% |
| Real CCTV (pooled) | 71.6% |

**Lesson learned:** the first model scored well on RLVS but failed on real CCTV. It had learned a shortcut (RLVS fights look like grainy CCTV, RLVS normal clips look like phone video). Adding real surveillance data fixed most of it, and the honest CCTV number is reported separately.

## Tech stack
TensorFlow / Keras · TFLite (ai-edge-litert) · OpenCV · FastAPI · Docker · React · Vite · Tailwind · Recharts · Supabase · Hugging Face Hub · Render · Vercel

## Project structure
```
safewatch/
├── ml/          data download, feature extraction, training, TFLite export
├── backend/     FastAPI API (full and lite modes), Dockerfile.render, tests
├── frontend/    React web app
├── notebooks/   original Colab notebook
└── render.yaml  one-click Render deploy
```

## Run locally (Windows)
```powershell
# backend (full model, needs Python 3.10–3.13)
cd ml;  python -m venv venv;  .\venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..\backend;  ..\ml\venv\Scripts\python.exe -m pip install -r requirements.txt
..\ml\venv\Scripts\python.exe -m uvicorn app.main:app --port 8000

# frontend (new terminal)
cd frontend;  npm.cmd install;  npm.cmd run dev
```

## API
| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | model status |
| GET | `/api/config` | thresholds used by the alarm rule |
| POST | `/api/analyze` | upload a video, get verdict + timeline |
| POST | `/api/live` | send 2–64 webcam frames, get a score |

## Limitations
- Real CCTV accuracy (71.6%) is lower than on the RLVS benchmark; crowded night scenes can cause false alarms.
- The free cloud server runs video only (no audio), clips up to 30 MB / 60 seconds.

## Author
Erkichedu Ranjith Kumar · [GitHub](https://github.com/Ranjith0805)
