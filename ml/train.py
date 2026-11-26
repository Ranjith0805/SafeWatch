"""Step 3: train the CNN-only baseline and our CNN + Bi-LSTM model, evaluate on the test set,
save the model, plots and metrics.json.
Run:  python train.py
"""
import json, os, random
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tensorflow as tf
from tensorflow.keras import layers, models, callbacks
from sklearn.model_selection import train_test_split
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score, roc_auc_score,
                             roc_curve, confusion_matrix, ConfusionMatrixDisplay, classification_report)
from config import SEED, SEQ, FEAT_DIM, ART_DIR, MODEL_NAME, HELDOUT_CCTV

random.seed(SEED); np.random.seed(SEED); tf.random.set_seed(SEED)
X = np.load(os.path.join(ART_DIR, "features.npy"))
y = np.load(os.path.join(ART_DIR, "labels.npy"))
src_path, file_path = os.path.join(ART_DIR, "sources.npy"), os.path.join(ART_DIR, "files.npy")
src = np.load(src_path) if os.path.exists(src_path) else np.array(["rlvs"] * len(y))
files = np.load(file_path) if os.path.exists(file_path) else np.array([str(i) for i in range(len(y))])

# Optional: RWF-2000 (2,000 real CCTV clips), features pre-extracted with the same MobileNetV2 (rwf_features.npz)
rwf_path = os.path.join(ART_DIR, "rwf_features.npz")
if os.path.exists(rwf_path):
    r = np.load(rwf_path)
    X = np.concatenate([X, r["X"].astype(np.float32)])
    y = np.concatenate([y, r["y"]])
    src = np.concatenate([src, np.array(["rwf"] * len(r["y"]))])
    files = np.concatenate([files, r["files"]])
    print(f"Added RWF-2000: {len(r['y'])} CCTV clips")

# Split by VIDEO, not by sample: a video and its CCTV-look copy always land in the same split,
# otherwise the test set would contain near-copies of training videos.
group = np.array([("cctv/" if s == "cctv" else "rwf/" if s == "rwf" else "rlvs/") + f for s, f in zip(src, files)])
uniq = np.unique(group[src != "rwf"])          # RWF-2000 uses its own official split (below)
g_label = np.array([y[group == g][0] for g in uniq])
g_tr, g_te = train_test_split(uniq, test_size=0.30, stratify=g_label, random_state=SEED)
g_va, g_te = train_test_split(g_te, test_size=0.50, stratify=g_label[np.isin(uniq, g_te)], random_state=SEED)
# the CCTV clips given out for testing the website never go into training
held = [g for g in uniq if g.startswith("cctv/") and g[5:] in HELDOUT_CCTV]
g_tr = np.setdiff1d(g_tr, held); g_va = np.setdiff1d(g_va, held); g_te = np.union1d(g_te, held)

rwf_tr = [g for g in np.unique(group[src == "rwf"]) if g.startswith("rwf/train__")]
rwf_va = [g for g in np.unique(group[src == "rwf"]) if g.startswith("rwf/val__")]
rng = np.random.default_rng(SEED); rwf_va = list(rng.permutation(rwf_va))
g_tr = np.union1d(g_tr, rwf_tr)                                    # official RWF train -> train
g_va = np.union1d(g_va, rwf_va[:len(rwf_va) // 2])                 # official RWF val -> half val, half test
g_te = np.union1d(g_te, rwf_va[len(rwf_va) // 2:])
tr = np.where(np.isin(group, g_tr))[0]
va = np.where(np.isin(group, g_va))[0]
te = np.where(np.isin(group, g_te))[0]
tr = np.concatenate([tr] + [tr[np.isin(src[tr], ["cctv", "rwf"])]] * 3)    # SCFD CCTV is rare: show it 4x in training
X_tr, y_tr, X_va, y_va, X_te, y_te = X[tr], y[tr], X[va], y[va], X[te], y[te]
print(f"Train {len(tr)} | Val {len(va)} | Test {len(te)}")


def model_baseline():
    """Averages the 16 frame features: sees WHAT is in the scene, not HOW it moves."""
    inp = layers.Input((SEQ, FEAT_DIM))
    x = layers.GlobalAveragePooling1D()(inp)
    x = layers.Dropout(0.4)(x)
    x = layers.Dense(64, activation="relu")(x)
    return models.Model(inp, layers.Dense(1, activation="sigmoid")(x), name="CNN_only")


def model_bilstm():
    """Reads the 16 frames in order, forwards and backwards: learns motion (punch, push, fall)."""
    inp = layers.Input((SEQ, FEAT_DIM))
    x = layers.Dropout(0.3)(inp)
    x = layers.Bidirectional(layers.LSTM(128, return_sequences=True))(x)
    x = layers.Bidirectional(layers.LSTM(64))(x)
    x = layers.Dropout(0.4)(x)
    x = layers.Dense(64, activation="relu")(x)
    x = layers.Dropout(0.3)(x)
    return models.Model(inp, layers.Dense(1, activation="sigmoid")(x), name="CNN_BiLSTM")


def fit(m, epochs=40):
    m.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="binary_crossentropy",
              metrics=["accuracy", tf.keras.metrics.AUC(name="auc")])
    cbs = [callbacks.EarlyStopping(monitor="val_auc", mode="max", patience=8, restore_best_weights=True),
           callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=3)]
    return m.fit(X_tr, y_tr, validation_data=(X_va, y_va), epochs=epochs, batch_size=32,
                 callbacks=cbs, verbose=2).history


base = model_baseline(); fit(base)
model = model_bilstm(); model.summary(); hist = fit(model)

metrics = {}
for name, m in [("cnn_only", base), ("cnn_bilstm", model)]:
    p = m.predict(X_te, verbose=0).ravel(); yh = (p >= 0.5).astype(int)
    metrics[name] = {"accuracy": accuracy_score(y_te, yh), "precision": precision_score(y_te, yh, zero_division=0),
                     "recall": recall_score(y_te, yh, zero_division=0), "f1": f1_score(y_te, yh, zero_division=0),
                     "auc": roc_auc_score(y_te, p)}
metrics = {k: {m: round(float(v), 4) for m, v in d.items()} for k, d in metrics.items()}
metrics["split"] = {"train": len(tr), "val": len(va), "test": len(te)}

# accuracy per kind of footage: the number that matters for a CCTV product is "cctv"
p_all = model.predict(X_te, verbose=0).ravel()
for s_name in np.unique(src[te]):
    m_ = src[te] == s_name
    yh_ = (p_all[m_] >= 0.5).astype(int)
    metrics[f"test_{s_name}"] = {"videos": int(m_.sum()), "accuracy": round(float(accuracy_score(y_te[m_], yh_)), 4),
                                 "false_alarms": int(((yh_ == 1) & (y_te[m_] == 0)).sum()),
                                 "missed_fights": int(((yh_ == 0) & (y_te[m_] == 1)).sum())}
print(json.dumps(metrics, indent=2))

p_te = model.predict(X_te, verbose=0).ravel(); yh = (p_te >= 0.5).astype(int)
print(classification_report(y_te, yh, target_names=["Normal", "Violence"], digits=3, zero_division=0))

fig, ax = plt.subplots(1, 2, figsize=(12, 4))
ax[0].plot(hist["accuracy"], label="train"); ax[0].plot(hist["val_accuracy"], label="validation")
ax[0].set_title("CNN + Bi-LSTM accuracy"); ax[0].set_xlabel("epoch"); ax[0].legend()
ax[1].plot(hist["loss"], label="train"); ax[1].plot(hist["val_loss"], label="validation")
ax[1].set_title("CNN + Bi-LSTM loss"); ax[1].set_xlabel("epoch"); ax[1].legend()
plt.tight_layout(); plt.savefig(os.path.join(ART_DIR, "training_curves.png"), dpi=120); plt.close()

fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
ConfusionMatrixDisplay(confusion_matrix(y_te, yh), display_labels=["Normal", "Violence"]).plot(
    ax=ax[0], cmap="Reds", colorbar=False)
ax[0].set_title("Confusion matrix (test)")
fpr, tpr, _ = roc_curve(y_te, p_te)
ax[1].plot(fpr, tpr, label=f"AUC = {metrics['cnn_bilstm']['auc']:.3f}"); ax[1].plot([0, 1], [0, 1], "--", c="gray")
ax[1].set_xlabel("False positive rate"); ax[1].set_ylabel("True positive rate"); ax[1].set_title("ROC curve"); ax[1].legend()
plt.tight_layout(); plt.savefig(os.path.join(ART_DIR, "results.png"), dpi=120); plt.close()

model.save(os.path.join(ART_DIR, MODEL_NAME))
json.dump(metrics, open(os.path.join(ART_DIR, "metrics.json"), "w"), indent=2)
print(f"\nSaved {ART_DIR}/{MODEL_NAME}. Copy it to backend/models/ to use it in the API.")
