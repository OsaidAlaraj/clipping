"""Step 0: one frame per 2 s of the Joey source + numbered contact sheets for hand-labelling the ground truth."""
import sys, cv2, numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from common import *
out = WORK / "frames2s"; out.mkdir(parents=True, exist_ok=True)
cap = cv2.VideoCapture(str(SOURCE)); fps = cap.get(cv2.CAP_PROP_FPS); n = cap.get(cv2.CAP_PROP_FRAME_COUNT)
print("fps", fps, "frames", n, "size", cap.get(3), cap.get(4), "dur", n / fps)
tiles = []
t = 0.0
while t < n / fps:
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = cap.read()
    if not ok: break
    cv2.imwrite(str(out / f"{int(t):04d}.jpg"), cv2.resize(f, (640, 360)), [cv2.IMWRITE_JPEG_QUALITY, 85])
    tl = cv2.resize(f, (384, 216)); cv2.putText(tl, f"{int(t)}s", (6, 24), 0, 0.8, (0, 255, 255), 2); tiles.append(tl); t += 2
per = 20
for i in range(0, len(tiles), per):
    chunk = tiles[i:i + per]; chunk += [np.zeros_like(tiles[0])] * (per - len(chunk))
    rows = [np.hstack(chunk[r * 5:(r + 1) * 5]) for r in range(4)]
    cv2.imwrite(str(WORK / f"sheet_{i // per:02d}.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 80])
print("sheets", (len(tiles) + per - 1) // per)
