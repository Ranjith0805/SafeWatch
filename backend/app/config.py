"""All tunable settings in one place. Override any of them with environment variables."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = Path(os.getenv("MODEL_PATH", BASE_DIR / "models" / "violence_bilstm.keras"))
HF_MODEL_REPO = os.getenv("HF_MODEL_REPO", "")        # e.g. "ranjith/safewatch-model" (used if MODEL_PATH missing)
ENABLE_AUDIO = os.getenv("ENABLE_AUDIO", "1") == "1"  # YAMNet audio danger detector
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "100"))

# Model input
SEQ, IMG = 16, 224
# Sliding window: each look = 16 frames spread over 4 s, checked every 1 s
WIN_SEC, STRIDE_SEC = 4.0, 1.0
# Alarm rule
V_HI, V_MID, A_HI = 0.80, 0.60, 0.30   # visual high, visual medium, audio danger
PERSIST, PERSIST_AV = 3, 2             # windows in a row needed
WARN = 0.50
