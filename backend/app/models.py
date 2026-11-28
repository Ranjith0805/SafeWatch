"""Loads the 'brain' once at startup: MobileNetV2 (eyes), our Bi-LSTM, and YAMNet (ears).

Two modes:
  full (default)  TensorFlow + Keras model + YAMNet audio. Used on your laptop.
  lite (USE_LITE=1)  two small TFLite files run by LiteRT, no TensorFlow, video only.
                     Fits free hosting with 512 MB memory (Render).
"""
import csv
import logging
import numpy as np
from . import config as C

log = logging.getLogger("safewatch")

DANGER_SOUNDS = ["Screaming", "Shout", "Yell", "Battle cry", "Children shouting", "Crying, sobbing", "Wail, moan",
                 "Glass", "Shatter", "Smash, crash", "Breaking", "Slap, smack", "Whack, thwack",
                 "Gunshot, gunfire", "Machine gun", "Explosion", "Siren"]


class Brain:
    def __init__(self):
        self.cnn = None
        self.lstm = None
        self.yamnet = None
        self.danger_idx, self.class_names = [], []
        self.model_source = None
        self.mode = "full"

    # ---------- loading ----------
    def _fetch(self, name):
        """Local file in models/, else download it from the Hugging Face model repo."""
        local = C.MODEL_PATH.parent / name
        if local.exists():
            self.model_source = "local"
            return str(local)
        if not C.HF_MODEL_REPO:
            raise FileNotFoundError(f"{local} missing and HF_MODEL_REPO not set")
        from huggingface_hub import hf_hub_download
        log.info("Downloading %s from Hugging Face repo %s", name, C.HF_MODEL_REPO)
        self.model_source = f"huggingface:{C.HF_MODEL_REPO}"
        return hf_hub_download(C.HF_MODEL_REPO, name)

    def load(self):
        if C.USE_LITE:
            return self._load_lite()
        import tensorflow as tf
        cnn = tf.keras.applications.MobileNetV2(include_top=False, weights="imagenet",
                                                pooling="avg", input_shape=(C.IMG, C.IMG, 3))
        cnn.trainable = False
        prep = tf.keras.applications.mobilenet_v2.preprocess_input

        @tf.function(reduce_retracing=True)
        def embed(batch):
            return cnn(prep(tf.cast(batch, tf.float32)), training=False)
        self.cnn = embed

        path = C.MODEL_PATH
        if not path.exists() and C.HF_MODEL_REPO:
            from huggingface_hub import hf_hub_download
            log.info("Downloading model from Hugging Face repo %s", C.HF_MODEL_REPO)
            path = hf_hub_download(C.HF_MODEL_REPO, "violence_bilstm.keras")
            self.model_source = f"huggingface:{C.HF_MODEL_REPO}"
        else:
            self.model_source = "local"
        self.lstm = tf.keras.models.load_model(path)
        log.info("Bi-LSTM loaded from %s", path)

        if C.ENABLE_AUDIO:
            try:
                import tensorflow_hub as hub
                self.yamnet = hub.load("https://tfhub.dev/google/yamnet/1")
                cmap = self.yamnet.class_map_path().numpy().decode()
                self.class_names = [r["display_name"] for r in csv.DictReader(tf.io.gfile.GFile(cmap))]
                self.danger_idx = [i for i, n in enumerate(self.class_names) if n in DANGER_SOUNDS]
                log.info("YAMNet loaded, watching %d danger sounds", len(self.danger_idx))
            except Exception as e:  # audio is a bonus: keep running on video only
                log.warning("YAMNet unavailable (%s). Running video-only.", e)
                self.yamnet = None

    def _load_lite(self):
        from ai_edge_litert.interpreter import Interpreter
        self.mode = "lite"

        def interp(name):
            it = Interpreter(model_path=self._fetch(name), num_threads=C.LITE_THREADS)
            it.allocate_tensors()
            return it, it.get_input_details()[0]["index"], it.get_output_details()[0]["index"]

        eyes, e_in, e_out = interp("mobilenet_features.tflite")
        mem, m_in, m_out = interp("violence_bilstm.tflite")

        def run(it, i, o, x):
            it.set_tensor(i, x[None].astype(np.float32))
            it.invoke()
            return it.get_tensor(o)[0]

        self.cnn = lambda batch: np.stack([run(eyes, e_in, e_out, img) for img in batch])
        self.lstm = lambda seqs: np.array([run(mem, m_in, m_out, s) for s in seqs]).ravel()
        self.yamnet = None
        log.info("Lite brain loaded (TFLite, video only)")

    @property
    def ready(self):
        return self.lstm is not None

    # ---------- inference ----------
    def embed_frames(self, rgb: np.ndarray) -> np.ndarray:
        """(N, 224, 224, 3) uint8 -> (N, 1280) features, in batches of 64."""
        if self.mode == "lite":
            return self.cnn(rgb)
        return np.concatenate([self.cnn(rgb[b:b + 64]).numpy() for b in range(0, len(rgb), 64)])

    def predict_sequences(self, seqs: np.ndarray) -> np.ndarray:
        """(W, 16, 1280) -> (W,) violence probability."""
        if self.mode == "lite":
            return self.lstm(seqs)
        return self.lstm.predict(seqs, verbose=0).ravel()

    def audio_danger(self, wave: np.ndarray):
        """16 kHz mono wave -> (per-second danger score, per-second top danger label)."""
        scores, _, _ = self.yamnet(wave)            # one row every 0.48 s
        s = scores.numpy()[:, self.danger_idx]
        per_frame = s.max(1)
        names = [self.class_names[self.danger_idx[j]] for j in s.argmax(1)]
        secs = int(np.ceil(len(wave) / 16000))
        out, lab = np.zeros(secs), [""] * secs
        for k, v in enumerate(per_frame):
            t = min(int(k * 0.48), secs - 1)
            if v > out[t]:
                out[t], lab[t] = v, names[k]
        return out, lab


brain = Brain()
