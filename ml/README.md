# ml/ – training the brain

| Step | Command | What it does | Time (laptop CPU) |
|---|---|---|---|
| 1 | `python download_data.py` | Downloads RLVS: 1,000 fight + 1,000 normal videos (~1.9 GB) | 5–15 min |
| 1b | `python download_cctv.py` | Downloads 300 real CCTV clips (150 fight, 150 normal) | 1 min |
| 2 | `python extract_features.py` | Each video → 16 frames → MobileNetV2 → 16 × 1280 numbers | 1–2 hours (once) |
| 3 | `python train.py` | Trains CNN-only baseline and CNN + Bi-LSTM, tests, saves model + plots | 2–5 min |

Quick test first: `python extract_features.py --limit 20` then `python train.py` (accuracy will be meaningless, it just proves everything runs). Then run step 2 again without `--limit`.

Outputs in `artifacts/`: `violence_bilstm.keras`, `metrics.json`, `training_curves.png`, `results.png`.
Copy `violence_bilstm.keras` into `backend/models/`.

**Why features first?** MobileNetV2 is frozen (transfer learning), so its output never changes. Computing it once makes training the LSTM take minutes instead of hours.

**Why the CCTV fix (Nov 26, 2026)?** Trained on RLVS alone, the model scored 99% "violent" on a calm CCTV clip. RLVS fights are mostly grainy CCTV while its normal clips are mostly clean phone videos, so the model learned "CCTV look = violence" (a dataset shortcut). The fix: add real CCTV normal and fight clips, and train on CCTV-looking copies of every RLVS video (grey, low-res, noisy) for both classes, so picture quality is no longer a clue. `metrics.json` now reports accuracy on real CCTV separately (`test_cctv`).
