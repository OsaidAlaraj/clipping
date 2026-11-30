"""Contact sheet of a 9:16 output: one frame every 1.5 s, 8 per row. Usage: t3_sheet.py out_name [more names]"""
import sys, cv2, numpy as np
sys.path.insert(0, __import__("pathlib").Path(__file__).parent.as_posix())
from common import *
rows = []
for name in sys.argv[1:]:
    cap = cv2.VideoCapture(str(WORK / "out" / f"{name}.mp4")); fps = cap.get(5); n = int(cap.get(7)); tl = []
    for k in range(8):
        cap.set(1, min(int(k * 1.5 * fps), n - 1)); ok, f = cap.read()
        f = cv2.resize(f if ok else np.zeros((960, 540, 3), np.uint8), (180, 320)); cv2.putText(f, f"{name[:12]} {k*1.5:.1f}s", (4, 16), 0, 0.4, (0, 255, 255), 1); tl.append(f)
    rows.append(np.hstack(tl))
cv2.imwrite(str(WORK / "sheet_out.jpg"), np.vstack(rows))
