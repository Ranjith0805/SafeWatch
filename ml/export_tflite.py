"""Export the trained brain to small TFLite files for free hosting (Render, 512 MB).

Makes two files in artifacts/:
  mobilenet_features.tflite  photo -> 1280 numbers (MobileNetV2, preprocessing built in)
  violence_bilstm.tflite     16 x 1280 numbers -> violence probability
Then checks that TFLite gives the same answers as the full Keras model.
Run from the ml folder:  .\\venv\\Scripts\\python.exe export_tflite.py
"""
import sys
from pathlib import Path
import numpy as np
import tensorflow as tf

ART = Path(__file__).resolve().parent / "artifacts"
KERAS = Path(sys.argv[1]) if len(sys.argv) > 1 else ART / "violence_bilstm.keras"
IMG, SEQ = 224, 16


def convert(model, path, quant=False):
    conv = tf.lite.TFLiteConverter.from_keras_model(model)
    if quant:
        conv.optimizations = [tf.lite.Optimize.DEFAULT]
    path.write_bytes(conv.convert())
    print(f"saved {path.name}: {path.stat().st_size / 1e6:.1f} MB")


def run(path, x):
    from ai_edge_litert.interpreter import Interpreter
    it = Interpreter(model_path=str(path))
    it.allocate_tensors()
    inp, out = it.get_input_details()[0], it.get_output_details()[0]
    res = []
    for row in x:
        it.set_tensor(inp["index"], row[None].astype(np.float32))
        it.invoke()
        res.append(it.get_tensor(out["index"])[0])
    return np.array(res)


# 1) eyes: MobileNetV2 with its preprocessing (x/127.5 - 1) inside the model
inp = tf.keras.Input((IMG, IMG, 3), batch_size=1)
x = tf.keras.layers.Rescaling(1 / 127.5, offset=-1)(inp)
cnn = tf.keras.applications.MobileNetV2(include_top=False, weights="imagenet", pooling="avg", input_shape=(IMG, IMG, 3))
eyes = tf.keras.Model(inp, cnn(x, training=False))
convert(eyes, ART / "mobilenet_features.tflite")

# 2) memory: our Bi-LSTM
lstm = tf.keras.models.load_model(KERAS)
seq_in = tf.keras.Input((SEQ, 1280), batch_size=1)
convert(tf.keras.Model(seq_in, lstm(seq_in)), ART / "violence_bilstm.tflite")

# 3) check: same answers?
rng = np.random.default_rng(0)
imgs = rng.integers(0, 256, (4, IMG, IMG, 3)).astype(np.float32)
ref = cnn(tf.keras.applications.mobilenet_v2.preprocess_input(imgs.copy()), training=False).numpy()
got = run(ART / "mobilenet_features.tflite", imgs)
print("eyes max difference:", float(np.abs(ref - got).max()))
seqs = np.repeat(got[None, :1], SEQ, 1).astype(np.float32)
seqs = np.concatenate([seqs, rng.random((3, SEQ, 1280), dtype=np.float32)])
ref = lstm.predict(seqs, verbose=0).ravel()
got = run(ART / "violence_bilstm.tflite", seqs).ravel()
print("bilstm keras:", np.round(ref, 4), "tflite:", np.round(got, 4))
print("DONE" if np.abs(ref - got).max() < 0.01 else "MISMATCH")
