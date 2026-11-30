"""F2 framing judge (app venv). Question: at the moment of a stunt, is the action subject inside the 9:16 crop?

Truth: a short HUMAN label set, one frame per primary stunt of truth_joey.json (the middle of the stunt), the rider's horizontal position read off the
annotated 4K frames by eye (.data/f2/sheet_*.jpg, 10 % grid), +-3 %. A far stunt counts: the label is the rider, however small.
Methods, each giving the crop's centre x (0..1 of the width) at that moment; the 9:16 crop of a 16:9 source is 31.6 % of the width:
  centre        a plain centre crop
  renderer      today's reframer: clipping.faces.track over a 12 s window around the stunt (what a clip of that moment gets now)
  person_large  follow the biggest person in the frame (YOLO11m on 4K tiles, .data/f2/subjects.json): the tracker family R2 tested
  look_hint     the frame look's own tile: the centre of the tile that scored highest for the frame nearest the stunt (free, from the picture embeddings)
Output: per method, subject-in-crop out of 8 and the misses; written to .data/f2/framing_judge.json."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if not (ROOT / "backend").exists():
    ROOT = Path(r"L:\Projects\Clipping\.claude\worktrees\sad-merkle-591bb5")
DATA = Path(r"L:\Projects\Clipping\.data")
os.environ["CLIPPING_DATA_DIR"] = str(DATA)
sys.path.insert(0, str(ROOT / "backend"))
import numpy as np  # noqa: E402

from clipping import faces, frame_look  # noqa: E402

LABELS = {"G1": 0.52, "G2": 0.64, "G3": 0.58, "G4": 0.44, "G5": 0.63, "G6": 0.47, "G7": 0.44, "G8": 0.69}
CROP = 9 / 16 / (16 / 9)                      # share of a 16:9 frame's width a 9:16 crop keeps
SRC = DATA / "storage/sources/e9d5a06b72e478a3bfa2fc507a71e1b6a46a9ec1190ae4a6fbf70fc3d3b18d1e.mp4"
truth = json.load(open(Path(__file__).with_name("truth_joey.json")))
stunts = {s["id"]: s for s in truth["stunts"] if s["kind"] == "primary"}
subjects = json.load(open(DATA / "f2/subjects.json"))
emb = np.load(DATA / f"cache/frame_look/e9d5a06b72e478a3bfa2fc507a71e1b6-{frame_look.MODEL_VERSION}-2.npy")
ps = frame_look.prompts_for(None)
text = frame_look.embed_text(ps["hits"] + ps["rest"])
logits = 100 * np.einsum("nvd,td->nvt", emb, text)
p = np.exp(logits - logits.max(-1, keepdims=True))
p /= p.sum(-1, keepdims=True)
mass = p[:, :, :len(ps["hits"])].sum(-1)
TILE_X = [1 / 6, 3 / 6, 5 / 6, 1 / 6, 3 / 6, 5 / 6]    # the six tiles are (row, col) = 2 x 3; the three windows are left / middle / right
VIEW_X = TILE_X + [0.158, 0.5, 0.842]


def path_at(path, t):
    if not path:
        return None
    for (t0, c0), (t1, c1) in zip(path, path[1:]):
        if t0 <= t <= t1:
            return c0 + (c1 - c0) * (t - t0) / max(t1 - t0, 1e-9)
    return path[0][1] if t < path[0][0] else path[-1][1]


rows = {m: {} for m in ("centre", "renderer", "person_large", "look_hint")}
for sid, label in LABELS.items():
    s = stunts[sid]
    mid = (s["t0"] + s["t1"]) / 2
    rows["centre"][sid] = 0.5
    got = faces.track(SRC, {"start_s": mid - 6, "end_s": mid + 6})
    rows["renderer"][sid] = path_at(got[0], 6.0) if got else 0.5       # nobody found: the app falls back to the centre
    near = min(subjects[sid], key=lambda f: abs(f["t"] - mid))
    people = [d for d in near["dets"] if d["cls"] == "person"]
    big = max(people, key=lambda d: (d["x1"] - d["x0"]) * (d["y1"] - d["y0"])) if people else None
    rows["person_large"][sid] = (big["x0"] + big["x1"]) / 2 if big else 0.5
    k = min(int(mid // 2), len(mass) - 1)
    rows["look_hint"][sid] = VIEW_X[int(mass[k].argmax())]

result = {}
for m, xs in rows.items():
    hit = {sid: abs(xs[sid] - LABELS[sid]) <= CROP / 2 for sid in LABELS}
    result[m] = {"in_crop": sum(hit.values()), "of": len(LABELS), "misses": [s for s, ok in hit.items() if not ok], "centres": {k: round(v, 2) for k, v in xs.items()}}
    print(f"{m:13s} {result[m]['in_crop']}/8  misses {result[m]['misses']}  centres {result[m]['centres']}")
json.dump({"labels": LABELS, "crop_share": round(CROP, 3), "methods": result}, open(DATA / "f2/framing_judge.json", "w"), indent=1)
