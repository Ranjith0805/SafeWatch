import sys, glob, os, tensorflow as tf
from video_utils import read_frames, build_extractor
embed = build_extractor()
m = tf.keras.models.load_model("../backend/models/violence_bilstm.keras")
for p in sorted(glob.glob(os.path.join(sys.argv[1], "*.mp4"))):
    print(os.path.basename(p), round(float(m.predict(embed(read_frames(p)).numpy()[None], verbose=0)[0][0]) * 100, 1), "%")
