"""SafeWatch API: the brain of the system, served over HTTP.

GET  /health          is the API up and the model loaded?
GET  /api/config      the alarm thresholds (the frontend shows them)
POST /api/analyze     upload a video -> violence timeline, alarm, incidents
GET  /api/alarm.wav   the siren sound the frontend plays
POST /api/live        16 webcam frames -> violence probability (live mode)
Interactive docs: /docs
"""
import logging
import os
import shutil
import tempfile
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse

from . import config as C
from .models import brain
from .pipeline import analyse_frames, analyse_video
from .schemas import AnalysisResult, Health, LiveRequest, LiveResult

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
ALLOWED = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    brain.load()          # load models once, not on every request
    yield


app = FastAPI(title="SafeWatch API", version="1.0.0",
              description="AI violence detection for CCTV: MobileNetV2 + Bi-LSTM (video) and YAMNet (audio).",
              lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=C.ALLOWED_ORIGINS, allow_methods=["*"], allow_headers=["*"])


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.get("/health", response_model=Health)
def health():
    return Health(status="ok" if brain.ready else "loading", model_loaded=brain.ready,
                  audio_enabled=brain.yamnet is not None, model_source=brain.model_source)


@app.get("/api/config")
def get_config():
    return {"window_sec": C.WIN_SEC, "stride_sec": C.STRIDE_SEC, "visual_high": C.V_HI, "visual_mid": C.V_MID,
            "audio_high": C.A_HI, "persist_windows": C.PERSIST, "persist_av_windows": C.PERSIST_AV, "warning": C.WARN}


@app.get("/api/alarm.wav")
def alarm_sound():
    return FileResponse(os.path.join(os.path.dirname(__file__), "alarm.wav"), media_type="audio/wav")


@app.post("/api/analyze", response_model=AnalysisResult)
async def analyze(file: UploadFile = File(...), use_audio: bool = Query(True)):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED:
        raise HTTPException(400, f"Unsupported file type '{ext}'. Use one of {sorted(ALLOWED)}.")
    fd, tmp = tempfile.mkstemp(suffix=ext)
    try:
        with os.fdopen(fd, "wb") as out:
            shutil.copyfileobj(file.file, out)
        if os.path.getsize(tmp) > C.MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(413, f"Video too large (max {C.MAX_UPLOAD_MB} MB).")
        try:
            return await run_in_threadpool(analyse_video, tmp, use_audio)   # heavy work off the event loop
        except ValueError as e:
            raise HTTPException(422, str(e))
    finally:
        os.remove(tmp)


@app.post("/api/live", response_model=LiveResult)
async def live(req: LiveRequest):
    if len(req.frames) > 64:
        raise HTTPException(413, "Send at most 64 frames.")
    try:
        return await run_in_threadpool(analyse_frames, req.frames)
    except ValueError as e:
        raise HTTPException(422, str(e))
