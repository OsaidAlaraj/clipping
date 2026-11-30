"""Per-2s-bin action scores over the whole Joey source from cheap signals. Saves .data/r2/work/signals.npz.
Signals: audio RMS, motion (global optical flow), local motion (flow minus the median flow = camera shake removed),
scene-cut density (PySceneDetect), and a CLIP zero-shot 'stunt' vs 'talking' look at 1 frame / 2 s."""
import sys, subprocess, numpy as np, cv2
sys.path.insert(0, __import__("pathlib").Path(__file__).parent.as_posix())
from common import *
env_on_L()
N = 259  # 2 s bins over 517.8 s
out = {}
# --- audio rms
wav = WORK / "audio.wav"
ff("-y", "-i", SOURCE, "-vn", "-ac", "1", "-ar", "16000", wav)
import soundfile as sf
a, sr = sf.read(wav); out["audio_rms"] = np.array([np.sqrt(np.mean(a[int(i*2*sr):int((i+1)*2*sr)]**2) + 1e-12) for i in range(N)])
# --- motion: 4 fps, 192x108 gray via ffmpeg pipe
p = subprocess.Popen([FFMPEG, "-loglevel", "error", "-i", str(SOURCE), "-vf", "fps=4,scale=192:108,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
prev = None; mot = np.zeros(N); loc = np.zeros(N); cnt = np.zeros(N); i = 0
while True:
    b = p.stdout.read(192 * 108)
    if len(b) < 192 * 108: break
    g = np.frombuffer(b, np.uint8).reshape(108, 192)
    if prev is not None:
        fl = cv2.calcOpticalFlowFarneback(prev, g, None, 0.5, 2, 15, 2, 5, 1.1, 0)
        mag = np.linalg.norm(fl - np.median(fl.reshape(-1, 2), 0), axis=2)   # residual after removing global (camera) motion
        raw = np.linalg.norm(fl, axis=2)
        k = min(int(i / 4 / 2), N - 1); mot[k] += raw.mean(); loc[k] += np.percentile(mag, 99); cnt[k] += 1
    prev = g; i += 1
out["motion"] = mot / np.maximum(cnt, 1); out["local_motion"] = loc / np.maximum(cnt, 1)
# --- scene cuts
from scenedetect import detect, ContentDetector
sc = detect(str(SOURCE), ContentDetector(threshold=27), show_progress=False)
cuts = np.zeros(N)
for s, e in sc: cuts[min(int(s.get_seconds() / 2), N - 1)] += 1
out["cuts"] = cuts; out["n_scenes"] = np.array(len(sc))
# --- CLIP zero-shot
import torch
from transformers import CLIPModel, CLIPProcessor
from PIL import Image
m = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to("cuda").eval(); pr = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
pos = ["a jet ski flipping in the air above the water", "a rider doing a backflip on a jet ski", "a jet ski jumping with a big splash", "extreme sports stunt in mid air"]
neg = ["a man talking to the camera", "close up of a face", "people standing on a beach", "a text card with a logo", "a person standing in the water", "close up of a boat engine"]
ti = pr(text=pos + neg, return_tensors="pt", padding=True).to("cuda")
with torch.no_grad(): tf = m.get_text_features(**ti); tf = tf if torch.is_tensor(tf) else tf.pooler_output
tf = tf / tf.norm(dim=-1, keepdim=True)
sc_clip = np.zeros(N)
for k in range(N):
    f = cv2.imread(str(WORK / "frames2s" / f"{k*2:04d}.jpg"))
    if f is None: continue
    ii = pr(images=Image.fromarray(f[:, :, ::-1]), return_tensors="pt").to("cuda")
    with torch.no_grad(): v = m.get_image_features(**ii); v = v if torch.is_tensor(v) else v.pooler_output
    v = v / v.norm(dim=-1, keepdim=True); pb = (100 * v @ tf.T).softmax(-1)[0].cpu().numpy()
    sc_clip[k] = pb[:len(pos)].sum()
out["clip_stunt"] = sc_clip
np.savez(WORK / "signals.npz", **out); print({k: (v.shape if v.ndim else int(v)) for k, v in out.items()})
