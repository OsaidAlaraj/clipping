"""F2 framing judge, step 1 (trial venv, GPU): where is the action subject on the 4K SOURCE frame, at stunt times?
Frames every 0.5 s inside each primary stunt of truth_joey.json (+-1 s). YOLO11m on 6 overlapping tiles of the 4K frame (imgsz 960, so a small far rider
is seen at about 4x the resolution of a whole-frame pass). Subject = most confident box of person/boat/surfboard/vehicle classes.
Writes .data/f2/subjects.json and one annotated frame per stunt (.data/f2/sheet_<id>.jpg, 10 % grid) for the human labels."""
import json, os, subprocess, sys
from pathlib import Path
ROOT = Path(r"L:\Projects\Clipping"); OUT = ROOT / ".data/f2"; OUT.mkdir(exist_ok=True)
os.environ["TEMP"] = os.environ["TMP"] = str(ROOT / ".data/r2/tmp"); os.environ["YOLO_CONFIG_DIR"] = str(ROOT / ".data/r2/cache/yolo")
import numpy as np, cv2
from ultralytics import YOLO
FF = str(ROOT / ".venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe")
SRC = str(ROOT / ".data/storage/sources/e9d5a06b72e478a3bfa2fc507a71e1b6a46a9ec1190ae4a6fbf70fc3d3b18d1e.mp4")
T = json.load(open(ROOT / "tools/engine_trials/truth_joey.json")); stunts = [s for s in T["stunts"] if s["kind"] == "primary"]
model = YOLO(str(ROOT / ".data/r2/models/yolo11m.pt"))
KEEP = {0: "person", 1: "bicycle", 2: "car", 3: "motorcycle", 8: "boat", 37: "surfboard", 5: "bus", 7: "truck"}
def frame(t):
    p = subprocess.run([FF, "-v", "error", "-ss", f"{t:.2f}", "-i", SRC, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "bmp", "-"], capture_output=True)
    return cv2.imdecode(np.frombuffer(p.stdout, np.uint8), cv2.IMREAD_COLOR)
def detect(img):
    H, W = img.shape[:2]; out = []
    for r in range(2):
        for c in range(3):
            x0, y0 = int(c * W / 3 - (W / 12 if c else 0)), int(r * H / 2 - (H / 8 if r else 0)); x1, y1 = min(int((c + 1) * W / 3 + W / 12), W), min(int((r + 1) * H / 2 + H / 8), H)
            res = model.predict(img[y0:y1, x0:x1], imgsz=960, conf=0.15, verbose=False, classes=list(KEEP))[0]
            for b, cl, cf in zip(res.boxes.xyxy.cpu().numpy(), res.boxes.cls.cpu().numpy(), res.boxes.conf.cpu().numpy()):
                out.append(dict(cls=KEEP[int(cl)], conf=float(cf), x0=float((b[0] + x0) / W), y0=float((b[1] + y0) / H), x1=float((b[2] + x0) / W), y1=float((b[3] + y0) / H)))
    return out
res = {}
for s in stunts:
    ts = list(np.arange(s["t0"] - 1, s["t1"] + 1.01, 0.5)); res[s["id"]] = []
    for t in ts:
        img = frame(t)
        if img is None: continue
        d = detect(img); res[s["id"]].append(dict(t=float(t), dets=d))
        if abs(t - (s["t0"] + s["t1"]) / 2) < 0.26:
            v = cv2.resize(img, (1280, 720))
            for k in range(1, 10): cv2.line(v, (k * 128, 0), (k * 128, 720), (0, 255, 255), 1); cv2.putText(v, str(k * 10), (k * 128 + 3, 14), 0, 0.5, (0, 255, 255), 1)
            for b in d: cv2.rectangle(v, (int(b["x0"] * 1280), int(b["y0"] * 720)), (int(b["x1"] * 1280), int(b["y1"] * 720)), (0, 0, 255), 2)
            cv2.imwrite(str(OUT / f"sheet_{s['id']}.jpg"), v)
    print(s["id"], len(res[s["id"]]), flush=True)
json.dump(res, open(OUT / "subjects.json", "w"))
