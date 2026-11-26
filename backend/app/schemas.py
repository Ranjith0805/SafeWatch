"""Response shapes: FastAPI uses these to validate output and to draw the /docs page."""
from typing import List, Optional
from pydantic import BaseModel


class Window(BaseModel):
    t: float               # end time of this 4-second window (seconds)
    visual: float          # Bi-LSTM violence probability 0-1
    audio: float           # YAMNet danger-sound score 0-1
    audio_label: str       # loudest danger sound in the window
    state: str             # NORMAL | WARNING | ALARM


class Incident(BaseModel):
    start: float
    end: float
    peak_visual: float
    peak_audio: float
    audio_label: str
    snapshot: Optional[str]   # base64 JPEG of the worst moment


class AnalysisResult(BaseModel):
    verdict: str
    first_alarm: Optional[float]
    peak_visual: float
    duration: float
    fps: float
    frames: int
    has_audio: bool
    windows: List[Window]
    incidents: List[Incident]
    processing_sec: float


class Health(BaseModel):
    status: str
    model_loaded: bool
    audio_enabled: bool
    model_source: Optional[str]


class LiveRequest(BaseModel):
    frames: List[str]      # 16 base64 JPEG frames from the webcam, oldest first (data URLs are fine)


class LiveResult(BaseModel):
    visual: float          # violence probability for these 16 frames
    processing_sec: float
