"""Cheap sponsor/ad-card detector on the 2 s frames (640x360). Rules: WARNING strip = top band near-white; URL bar = bottom band near-black;
logo/title card = either bar present, or whole frame low colour variety. Scores 2 s bins against truth_joey.json sponsor_spans."""
import sys, json, numpy as np, cv2
sys.path.insert(0, __import__("pathlib").Path(__file__).parent.as_posix())
from common import *
T = json.load(open(Path(__file__).parent / "truth_joey.json")); N = 259
gt = np.zeros(N, bool)
for s in T["sponsor_spans"]: gt[int(s["t0"] // 2):int(np.ceil(s["t1"] / 2))] = True
def flags(k):
    f = cv2.imread(str(WORK / "frames2s" / f"{k*2:04d}.jpg"), 0)
    if f is None: return False, False, False
    H = f.shape[0]; top = f[:int(.12 * H)]; bot = f[int(.88 * H):]
    warn = (top > 225).mean() > .85 and (top < 90).mean() > .01      # white strip with dark text
    bar = (bot < 25).mean() > .8 and (bot > 200).mean() > .02          # black bar with white text
    endcard = (f < 25).mean() > .75                                    # mostly black frame (end card)
    return warn, bar, endcard
F = np.array([flags(k) for k in range(N)]); pred = F.any(1)
tp = (pred & gt).sum(); fp = (pred & ~gt).sum(); fn = (~pred & gt).sum()
print(dict(gt_bins=int(gt.sum()), pred_bins=int(pred.sum()), precision=round(tp / max(tp + fp, 1), 3), recall=round(tp / max(tp + fn, 1), 3), fp_bins=[int(i * 2) for i in np.where(pred & ~gt)[0]], fn_bins=[int(i * 2) for i in np.where(~pred & gt)[0]]))
# the 6 delivered clips: how many of their source seconds are in a flagged/true sponsor bin
for cid, (a, b) in CLIPS.items():
    bins = range(int(a // 2), int(np.ceil(b / 2))); print(cid[:8], f"{a}-{b}", "sponsor bins in clip (truth/pred):", sum(gt[i] for i in bins), sum(pred[i] for i in bins), "of", len(bins))
