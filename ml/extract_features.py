"""Step 2: run every video through MobileNetV2 once and save the features.
Three kinds of samples:
  rlvs   the RLVS videos as they are
  rlvs_cctv  the same RLVS videos made to look like cheap CCTV (both classes)
  cctv   real CCTV clips (download_cctv.py)
Run:  python extract_features.py            (add --limit 20 for a quick test)
"""
import argparse, glob, os, time, zlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from config import DATA_DIR, CCTV_DIR, ART_DIR, SEQ, FEAT_DIM
from video_utils import read_frames, build_extractor, cctv_look

ap = argparse.ArgumentParser()
ap.add_argument("--limit", type=int, default=0, help="use only N videos per class (quick test)")
ap.add_argument("--workers", type=int, default=4)
args = ap.parse_args()


def listing(folder):
    files = sorted(glob.glob(os.path.join(folder, "*.mp4")) + glob.glob(os.path.join(folder, "*.avi")))
    return files[:args.limit] if args.limit else files


rlvs = [(p, 1) for p in listing(os.path.join(DATA_DIR, "Violence"))] + \
       [(p, 0) for p in listing(os.path.join(DATA_DIR, "NonViolence"))]
cctv = [(p, 1) for p in listing(os.path.join(CCTV_DIR, "fight"))] + \
       [(p, 0) for p in listing(os.path.join(CCTV_DIR, "noFight"))]
if not rlvs:
    raise SystemExit("No RLVS videos found. Run download_data.py first.")
if not cctv:
    print("WARNING: no CCTV clips found. Run download_cctv.py for a model that works on real CCTV.")

# (path, label, source, augment?)
jobs = [(p, y, "rlvs", False) for p, y in rlvs] + [(p, y, "rlvs_cctv", True) for p, y in rlvs] + \
       [(p, y, "cctv", False) for p, y in cctv]
print(f"RLVS {len(rlvs)} + RLVS made CCTV-like {len(rlvs)} + real CCTV {len(cctv)} = {len(jobs)} samples")

def load(job):
    p, _, _, aug = job
    f = read_frames(p)
    return cctv_look(f, seed=zlib.crc32(os.path.basename(p).encode())) if aug else f


os.makedirs(ART_DIR, exist_ok=True)
embed = build_extractor()
X = np.zeros((len(jobs), SEQ, FEAT_DIM), np.float32)
t0 = time.time()
with ThreadPoolExecutor(args.workers) as ex:
    for i, frames in enumerate(ex.map(load, jobs)):
        X[i] = embed(frames).numpy()
        if (i + 1) % 100 == 0 or i + 1 == len(jobs):
            el = time.time() - t0
            print(f"  {i + 1}/{len(jobs)} samples  ({el:.0f}s, ~{el / (i + 1) * (len(jobs) - i - 1) / 60:.0f} min left)")

np.save(os.path.join(ART_DIR, "features.npy"), X)
np.save(os.path.join(ART_DIR, "labels.npy"), np.array([j[1] for j in jobs], np.int64))
np.save(os.path.join(ART_DIR, "sources.npy"), np.array([j[2] for j in jobs]))
np.save(os.path.join(ART_DIR, "files.npy"), np.array([os.path.basename(j[0]) for j in jobs]))
print("Saved features:", X.shape, "-> (samples, 16 frames, 1280 features)")
