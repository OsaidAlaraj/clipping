"""Reframe trial: baselines (centre crop, MediaPipe-face follow, YOLO-person follow) + judge for any 9:16 output.
Judge = yolo11m (independent of verthor's yolo11n-seg), every 3rd frame.
Metrics per output: empty_frame_rate (no person/vehicle/boat >=0.2% of frame), tiny_rate (subject present but largest <1% of frame),
subject_ok_rate (largest subject >=1%). Usage: t3_reframe_judge.py make   |  t3_reframe_judge.py judge
"""
import sys, json, time, numpy as np, cv2, urllib.request
sys.path.insert(0, __import__("pathlib").Path(__file__).parent.as_posix())
from common import *
env_on_L()
WIN = WORK / "win"; OUT = WORK / "out"; MOD = R2 / "models"
SUBJ = {0, 1, 2, 3, 4, 5, 6, 7, 8, 32, 37, 38}   # person bicycle car motorcycle airplane bus train truck boat, sports ball, surfboard, tennis racket (COCO ids)

def smooth_path(xs, alpha=0.08):
    o = []; c = xs[0]
    for x in xs: c += alpha * (x - c); o.append(c)
    return o

def write_crops(src, dst, centres, w=540, h=960):
    cap = cv2.VideoCapture(str(src)); fps = cap.get(5); W = int(cap.get(3)); H = int(cap.get(4)); cw = int(H * 9 / 16)
    vw = cv2.VideoWriter(str(dst), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h)); i = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        cx = centres[min(i, len(centres) - 1)]; x0 = int(np.clip(cx - cw / 2, 0, W - cw))
        vw.write(cv2.resize(f[:, x0:x0 + cw], (w, h))); i += 1
    vw.release()

def centres_yolo(src, model, stride=3):
    from ultralytics import YOLO
    m = YOLO(str(MOD / model)); cap = cv2.VideoCapture(str(src)); W = cap.get(3); n = int(cap.get(7)); cs = []; last = W / 2; i = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        if i % stride == 0:
            r = m.predict(f, classes=[0], conf=0.3, verbose=False, imgsz=640)[0]
            if len(r.boxes): b = r.boxes.xyxy.cpu().numpy(); a = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1]); k = a.argmax(); last = (b[k, 0] + b[k, 2]) / 2
        cs.append(last); i += 1
    return smooth_path(cs)

def centres_mp(src, stride=3):
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    mp_model = MOD / "blaze_face_short_range.tflite"
    if not mp_model.exists(): urllib.request.urlretrieve("https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite", mp_model)
    det = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(base_options=mpt.BaseOptions(model_asset_path=str(mp_model)), min_detection_confidence=0.4))
    cap = cv2.VideoCapture(str(src)); W = cap.get(3); cs = []; last = W / 2; i = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        if i % stride == 0:
            r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(cv2.resize(f, (960, 540)), cv2.COLOR_BGR2RGB)))
            if r.detections:
                bb = max(r.detections, key=lambda d: d.bounding_box.width * d.bounding_box.height).bounding_box; last = (bb.origin_x + bb.width / 2) * (W / 960)
        cs.append(last); i += 1
    return smooth_path(cs)

def make():
    for w in "ABCD":
        src = WIN / f"win_{w}.mp4"; cap = cv2.VideoCapture(str(src)); W = cap.get(3); cap.release()
        t = time.time(); write_crops(src, OUT / f"{w}_center.mp4", [W / 2]); 
        t = time.time(); write_crops(src, OUT / f"{w}_personfollow.mp4", centres_yolo(src, "yolo11n.pt")); print(w, "personfollow s", round(time.time() - t, 1))
        t = time.time()
        try: write_crops(src, OUT / f"{w}_mpface.mp4", centres_mp(src)); print(w, "mpface s", round(time.time() - t, 1))
        except Exception as e: print("mediapipe failed", repr(e)[:200])

def judge():
    from ultralytics import YOLO
    m = YOLO(str(MOD / "yolo11m.pt")); res = {}
    for f in sorted(OUT.glob("*.mp4")):
        cap = cv2.VideoCapture(str(f)); n = 0; empty = 0; tiny = 0; ok_ = 0; i = 0
        while True:
            ok, fr = cap.read()
            if not ok: break
            if i % 3 == 0:
                r = m.predict(fr, conf=0.25, verbose=False, imgsz=640)[0]; H, W = fr.shape[:2]; amax = 0
                for b, c in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.cls.cpu().numpy()):
                    if int(c) in SUBJ: amax = max(amax, (b[2] - b[0]) * (b[3] - b[1]) / (W * H))
                n += 1; empty += amax < 0.002; tiny += (0.002 <= amax < 0.01); ok_ += amax >= 0.01
            i += 1
        res[f.stem] = dict(frames=n, empty=round(empty / n, 3), tiny=round(tiny / n, 3), subject_ok=round(ok_ / n, 3))
        print(f.stem, res[f.stem])
    json.dump(res, open(WORK / "reframe_judge.json", "w"), indent=1)

if __name__ == "__main__": {"make": make, "judge": judge}[sys.argv[1]]()
