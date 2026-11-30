"""Score the action signals against truth_joey.json. Top-K non-overlapping peaks (min 10 s apart) per method; hit = peak 2 s bin within a primary stunt window +-2 s.
Reports recall of the 8 primary stunts, precision@K, whether the backflip G8 was found, and the same for a random baseline (200 draws) and for our 6 clips."""
import sys, json, numpy as np
sys.path.insert(0, __import__("pathlib").Path(__file__).parent.as_posix())
from common import *
T = json.load(open(Path(__file__).parent / "truth_joey.json")); S = np.load(WORK / "signals.npz"); N = 259
prim = [s for s in T["stunts"] if s["kind"] == "primary"]
def peaks(x, K, sep=5):
    x = np.asarray(x, float).copy(); out = []
    while len(out) < K:
        i = int(x.argmax())
        if x[i] <= -1e8: break
        out.append(i); x[max(0, i - sep):i + sep + 1] = -1e9
    return out
def score(pk):
    t = [i * 2 for i in pk]; found = set(); hits = 0
    for tt in t:
        h = [s["id"] for s in prim if s["t0"] - 2 <= tt <= s["t1"] + 2]
        hits += bool(h); found.update(h)
    return len(found), hits
def z(x): x = np.asarray(x, float); return (x - np.median(x)) / (x.std() + 1e-9)
methods = {"audio_rms": S["audio_rms"], "motion": S["motion"], "local_motion": S["local_motion"], "scene_cut_density": S["cuts"], "clip_zero_shot": S["clip_stunt"],
           "local_motion+clip": z(S["local_motion"]) + z(S["clip_stunt"])}
rng = np.random.default_rng(0); K = 10
res = {}
for n, x in methods.items():
    f, h = score(peaks(x, K)); res[n] = dict(stunts_found_of_8=f, precision_at_10=h / K, backflip_G8=bool(any(s["id"] == "G8" and s["t0"] - 2 <= i * 2 <= s["t1"] + 2 for i in peaks(x, K) for s in prim)))
rr = [score(list(rng.choice(N, K, replace=False))) for _ in range(300)]
res["random_10"] = dict(stunts_found_of_8=round(float(np.mean([a for a, _ in rr])), 2), precision_at_10=round(float(np.mean([b for _, b in rr])) / K, 2))
cl = [(a + b) / 2 for a, b in CLIPS.values()]; got = {s["id"] for s in prim for a, b in CLIPS.values() if a <= s["t1"] and b >= s["t0"]}
res["our_6_clips_overlap"] = dict(stunts_touched_of_8=len(got), ids=sorted(got))
print(json.dumps(res, indent=1)); json.dump(res, open(WORK / "action_scores.json", "w"), indent=1)
