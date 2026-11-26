"""Turn a video into 16 evenly spaced RGB frames, and frames into MobileNetV2 features."""
import cv2
import numpy as np
from config import SEQ, IMG


def read_frames(path, n=SEQ):
    """Return (n, 224, 224, 3) uint8 RGB frames spread evenly across the clip."""
    cap = cv2.VideoCapture(path)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frames = []
    if total <= 0:                       # some files don't report length: read everything
        while True:
            ok, f = cap.read()
            if not ok:
                break
            frames.append(f)
        if frames:
            idx = np.linspace(0, len(frames) - 1, n).astype(int)
            frames = [frames[i] for i in idx]
    else:
        want = set(np.linspace(0, total - 1, n).astype(int).tolist())
        last = None
        for i in range(total):
            if not cap.grab():
                break
            if i in want:
                ok, f = cap.retrieve()
                if ok:
                    last = f
                if last is not None:
                    frames.append(last)
    cap.release()
    if not frames:
        return np.zeros((n, IMG, IMG, 3), np.uint8)
    while len(frames) < n:
        frames.append(frames[-1])
    frames = frames[:n]
    return np.stack([cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2RGB), (IMG, IMG)) for f in frames])


def cctv_look(frames, seed):
    """Make a clip look like cheap CCTV: grey, low resolution, blurry, noisy, darker.
    Applied to copies of BOTH fight and normal RLVS clips, so picture quality stops being a clue
    and the model has to learn the movement itself."""
    rng = np.random.default_rng(seed)
    small = int(rng.integers(64, 128))
    gain, noise = rng.uniform(0.55, 1.0), rng.uniform(4, 14)
    out = []
    for f in frames:
        g = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
        g = cv2.resize(cv2.resize(g, (small, small), interpolation=cv2.INTER_AREA), (IMG, IMG))
        g = cv2.GaussianBlur(g, (3, 3), 0).astype(np.float32) * gain
        g = np.clip(g + rng.normal(0, noise, g.shape), 0, 255).astype(np.uint8)
        out.append(cv2.cvtColor(g, cv2.COLOR_GRAY2RGB))
    return np.stack(out)


def build_extractor():
    """Frozen MobileNetV2 (ImageNet) -> 1280-number vector per frame."""
    import tensorflow as tf
    cnn = tf.keras.applications.MobileNetV2(include_top=False, weights="imagenet",
                                            pooling="avg", input_shape=(IMG, IMG, 3))
    cnn.trainable = False
    prep = tf.keras.applications.mobilenet_v2.preprocess_input

    @tf.function
    def embed(batch):
        return cnn(prep(tf.cast(batch, tf.float32)), training=False)
    return embed
