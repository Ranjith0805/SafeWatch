"""Copy the two TFLite model files from the Hugging Face model repo into models/ (used by Dockerfile.render)."""
import shutil
from pathlib import Path
from huggingface_hub import hf_hub_download
from app import config as C

dest = C.MODEL_PATH.parent
dest.mkdir(parents=True, exist_ok=True)
for name in ("mobilenet_features.tflite", "violence_bilstm.tflite"):
    shutil.copy(hf_hub_download(C.HF_MODEL_REPO, name), dest / name)
    print("baked", name)
