"""Analyse a whole video: frames -> features -> sliding windows -> violence score per second
-> audio danger per second -> alarm logic -> JSON result with snapshots."""
import base64
import os
import subprocess
import tempfile
import time
import cv2
import numpy as np
from . import config as C
from .alarm import AlarmLogic
from .models import brain


def _read_video(path):
    """Read frames, keeping at most READ_FPS per second, shrunk to READ_WIDTH (saves memory)."""
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    step = max(1, int(round(fps / C.READ_FPS)))
    limit = int(C.MAX_SECONDS * fps) if C.MAX_SECONDS > 0 else None
    frames, i = [], 0
    while True:
        ok, f = cap.read()
        if not ok or (limit and i >= limit):
            break
        if i % step == 0:
            h, w = f.shape[:2]
            if w > C.READ_WIDTH:
                f = cv2.resize(f, (C.READ_WIDTH, int(h * C.READ_WIDTH / w)), interpolation=cv2.INTER_AREA)
            frames.append(f)
        i += 1
    cap.release()
    if not frames:
        raise ValueError("Could not read any frames from this video.")
    return frames, float(fps) / step


def _audio_wave(path):
    """Extract 16 kHz mono audio with ffmpeg (bundled by imageio-ffmpeg). None if no audio track."""
    try:
        import imageio_ffmpeg
        import soundfile as sf
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None
    fd, wav = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        r = subprocess.run([ffmpeg, "-y", "-loglevel", "quiet", "-i", path, "-vn", "-ac", "1", "-ar", "16000", wav])
        if r.returncode != 0 or os.path.getsize(wav) < 1000:
            return None
        a, _ = sf.read(wav, dtype="float32")
        return a if len(a) > 8000 else None
    finally:
        if os.path.exists(wav):
            os.remove(wav)


def _jpeg_b64(bgr, width=480):
    h, w = bgr.shape[:2]
    if w > width:
        bgr = cv2.resize(bgr, (width, int(h * width / w)))
    ok, buf = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 80])
    return "data:image/jpeg;base64," + base64.b64encode(buf).decode() if ok else None


def analyse_video(path: str, use_audio: bool = True) -> dict:
    t0 = time.time()
    frames, fps = _read_video(path)
    n, dur = len(frames), len(frames) / fps

    # 1) window start times (one window every second)
    starts = np.arange(0, dur - C.WIN_SEC + 1e-6, C.STRIDE_SEC) if dur > C.WIN_SEC else np.array([0.0])

    def window_idx(s):
        e = min(s + C.WIN_SEC, dur)
        return [min(i, n - 1) for i in np.linspace(s * fps, max(e * fps - 1, s * fps), C.SEQ).astype(int)]

    # 2) CNN features, only for the frames the windows need
    needed = sorted({i for s in starts for i in window_idx(s)})
    rgb = np.stack([cv2.resize(cv2.cvtColor(frames[i], cv2.COLOR_BGR2RGB), (C.IMG, C.IMG)) for i in needed])
    feat = dict(zip(needed, brain.embed_frames(rgb)))

    # 3) Bi-LSTM violence probability per window
    seqs = np.stack([np.stack([feat[i] for i in window_idx(s)]) for s in starts])
    vprob = brain.predict_sequences(seqs)

    # 4) YAMNet audio danger per window
    aprob, alab, has_audio = np.zeros(len(starts)), [""] * len(starts), False
    if use_audio and brain.yamnet is not None:
        wave = _audio_wave(path)
        if wave is not None:
            has_audio = True
            sec, lab = brain.audio_danger(wave)
            for j, s in enumerate(starts):
                a, b = int(s), max(int(np.ceil(min(s + C.WIN_SEC, dur))), int(s) + 1)
                seg = sec[a:b]
                if len(seg):
                    k = int(seg.argmax())
                    aprob[j], alab[j] = float(seg[k]), lab[a + k]

    # 5) alarm logic over time
    logic = AlarmLogic()
    states = [logic.update(float(v), float(a)) for v, a in zip(vprob, aprob)]

    windows = []
    for j, s in enumerate(starts):
        windows.append({"t": round(float(min(s + C.WIN_SEC, dur)), 2), "visual": round(float(vprob[j]), 4),
                        "audio": round(float(aprob[j]), 4), "audio_label": alab[j], "state": states[j]})

    # 6) incidents = continuous ALARM stretches, with a snapshot of the worst frame
    incidents, j = [], 0
    while j < len(states):
        if states[j] == "ALARM":
            k = j
            while k + 1 < len(states) and states[k + 1] == "ALARM":
                k += 1
            peak = j + int(np.argmax(vprob[j:k + 1]))
            mid = int(min((starts[peak] + C.WIN_SEC / 2) * fps, n - 1))
            incidents.append({"start": windows[j]["t"], "end": windows[k]["t"],
                              "peak_visual": windows[peak]["visual"], "peak_audio": float(aprob[j:k + 1].max()),
                              "audio_label": alab[peak], "snapshot": _jpeg_b64(frames[mid])})
            j = k + 1
        else:
            j += 1

    worst = "ALARM" if "ALARM" in states else ("WARNING" if "WARNING" in states else "NORMAL")
    return {
        "verdict": worst,
        "first_alarm": incidents[0]["start"] if incidents else None,
        "peak_visual": round(float(vprob.max()), 4),
        "duration": round(dur, 2), "fps": round(fps, 2), "frames": n,
        "has_audio": has_audio,
        "windows": windows,
        "incidents": incidents,
        "processing_sec": round(time.time() - t0, 2),
    }


def analyse_frames(frames_b64: list) -> dict:
    """Live mode: 16 webcam JPEGs -> one violence probability."""
    t0 = time.time()
    if len(frames_b64) < 2:
        raise ValueError("Send at least 2 frames.")
    imgs = []
    for f in frames_b64:
        raw = base64.b64decode(f.split(",", 1)[-1])
        bgr = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
        if bgr is None:
            raise ValueError("A frame could not be decoded as an image.")
        imgs.append(cv2.resize(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), (C.IMG, C.IMG)))
    idx = np.linspace(0, len(imgs) - 1, C.SEQ).astype(int)        # always 16 frames for the Bi-LSTM
    feats = brain.embed_frames(np.stack([imgs[i] for i in idx]))
    v = float(brain.predict_sequences(feats[None])[0])
    return {"visual": round(v, 4), "processing_sec": round(time.time() - t0, 3)}
