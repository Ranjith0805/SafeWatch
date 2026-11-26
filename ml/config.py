"""Shared settings for the SafeWatch training pipeline."""
SEED = 42
SEQ = 16            # frames per clip the LSTM sees
IMG = 224           # MobileNetV2 input size
FEAT_DIM = 1280     # MobileNetV2 feature vector length
DATA_DIR = "data"               # RLVS videos go here (data/Violence, data/NonViolence)
CCTV_DIR = "data/cctv"          # real CCTV clips (data/cctv/fight, data/cctv/noFight)
ART_DIR = "artifacts"           # features, model, plots, metrics
MODEL_NAME = "violence_bilstm.keras"

# CCTV clips I gave you for testing the website: always kept out of training.
HELDOUT_CCTV = {"fi001.mp4", "fi010.mp4", "nofi001.mp4", "nofi010.mp4", "nofi020.mp4"}
