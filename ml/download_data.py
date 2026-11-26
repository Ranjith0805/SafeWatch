"""Step 1: download the RLVS dataset (2,000 videos, ~1.9 GB) from Hugging Face.
Run:  python download_data.py   (safe to re-run: finished parts come from cache)
"""
import glob, os, time, zipfile
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")          # plain HTTP download, more reliable on home Wi-Fi
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
from huggingface_hub import hf_hub_download
from config import DATA_DIR

os.makedirs(DATA_DIR, exist_ok=True)
for i in range(1, 5):
    for attempt in range(1, 6):
        try:
            print(f"Part {i}/4 (try {attempt}) ...")
            z = hf_hub_download("34data/real-life-violence", f"real-life-violence_000{i}.zip", repo_type="dataset")
            zipfile.ZipFile(z).extractall(DATA_DIR)
            break
        except Exception as e:
            print(f"  failed: {e}. Retrying in 10 s ...")
            time.sleep(10)
    else:
        raise SystemExit(f"Part {i} kept failing. Check your internet and run the script again.")

vio = glob.glob(os.path.join(DATA_DIR, "Violence", "*.mp4"))
non = glob.glob(os.path.join(DATA_DIR, "NonViolence", "*.mp4"))
print(f"Violence: {len(vio)} | Non-violence: {len(non)} | Total: {len(vio) + len(non)}")
