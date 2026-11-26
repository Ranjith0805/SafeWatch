# SafeWatch – AI Violence Detection for CCTV

Full-stack AI system that watches CCTV footage and raises an alarm when violence happens, using **video** (what people are doing) and **audio** (screams, glass breaking, gunshots).

> Deep Learning project · B.Tech CSE · Amity University Rajasthan

## Architecture
```
 ┌──────────────┐   video / webcam    ┌──────────────────────────┐
 │  Frontend    │ ──────────────────▶ │  Backend API (FastAPI)   │
 │  React       │ ◀────────────────── │  the "brain"             │
 │  (Vercel)    │  scores + alarm     │  (Hugging Face Spaces)   │
 └──────────────┘                     └────────────┬─────────────┘
                                                   │
                     ┌─────────────────────────────┼─────────────────────────┐
                     ▼                             ▼                         ▼
           MobileNetV2 (frames →         Bi-LSTM (16 frames →        YAMNet (audio →
           1280 features each)           violence probability)       danger-sound score)
                                                   │
                                          Alarm rule (fusion over time)
```

## How the AI works
1. **Eyes:** 16 frames from every 4-second window → **MobileNetV2** (pretrained on ImageNet, frozen) → 1,280 features per frame.
2. **Motion:** a **Bidirectional LSTM** reads the 16 feature vectors in order and learns motion patterns (punch, push, fall) → violence probability.
3. **Ears:** **YAMNet** (trained on 2M AudioSet clips) scores danger sounds: screaming, shouting, glass breaking, gunshots.
4. **Alarm rule:** visual ≥ 0.80 for 3 windows in a row, **or** visual ≥ 0.60 + audio ≥ 0.30 for 2 windows → ALARM. One noisy second can't trigger it.

**Dataset:** Real Life Violence Situations (RLVS), 2,000 videos (Soliman et al., 2019). Split 70/15/15.
**Results:** see `ml/artifacts/metrics.json` (CNN-only baseline vs CNN + Bi-LSTM).

## Project structure
```
safewatch/
├── ml/          training pipeline (download → features → train)
├── backend/     FastAPI API that serves the model
├── frontend/    React web app (step 3)
├── notebooks/   original Google Colab notebook
└── samples/     test video
```

## Run locally (Windows, VS Code)
```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
# open http://127.0.0.1:8000/docs
```

## API
| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | API and model status |
| GET | `/api/config` | Alarm thresholds |
| POST | `/api/analyze` | Upload a video → timeline, verdict, incidents with snapshots |
| GET | `/api/alarm.wav` | Siren sound |

## Tech stack
TensorFlow · Keras · MobileNetV2 · Bi-LSTM · YAMNet · OpenCV · FastAPI · Docker · React · Vercel · Hugging Face Spaces

## Roadmap
- [x] Training pipeline as scripts
- [x] REST API
- [ ] React frontend (upload + live webcam)
- [ ] Incident database + login (Supabase)
- [ ] Grad-CAM explainability heatmaps
- [ ] CI/CD with GitHub Actions
