"""Step 1b: download real CCTV clips (Surveillance Camera Fight Dataset, MIT licence):
150 fight + 150 normal clips from real security cameras.
Why: RLVS fights are mostly CCTV while its normal clips are mostly phone videos, so a model trained
on RLVS alone learns "grainy CCTV look = violence". Real CCTV normal clips break that shortcut.
Run:  python download_cctv.py
"""
import io, os, shutil, time, urllib.request, zipfile
from config import CCTV_DIR

URLS = ["https://codeload.github.com/seymanurakti/fight-detection-surv-dataset/zip/refs/heads/master",
        "https://codeload.github.com/seymanurakti/fight-detection-surv-dataset/zip/refs/heads/main"]

for attempt in range(1, 6):
    for url in URLS:
        try:
            print(f"Downloading CCTV clips (~90 MB, try {attempt}) ...")
            data = urllib.request.urlopen(url, timeout=120).read()
            break
        except Exception as e:
            print(f"  failed: {e}")
            data = None
    if data:
        break
    time.sleep(10)
else:
    raise SystemExit("Download kept failing. Check your internet and run the script again.")

z = zipfile.ZipFile(io.BytesIO(data))
for sub, label in [("fight", "fight"), ("noFight", "noFight")]:
    out = os.path.join(CCTV_DIR, label)
    os.makedirs(out, exist_ok=True)
    for name in z.namelist():
        parts = name.split("/")
        if len(parts) == 3 and parts[1] == sub and parts[2].endswith(".mp4"):
            with z.open(name) as src, open(os.path.join(out, parts[2]), "wb") as dst:
                shutil.copyfileobj(src, dst)

n_f = len(os.listdir(os.path.join(CCTV_DIR, "fight")))
n_n = len(os.listdir(os.path.join(CCTV_DIR, "noFight")))
print(f"CCTV fight: {n_f} | CCTV normal: {n_n}")
