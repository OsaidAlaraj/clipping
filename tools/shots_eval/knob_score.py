"""Score variants against the Opus picks: knob_score.py <opus.csv> <label> <variant>...  (reads .data/shots-run/out/<variant>/<label>.json)
precision = share of kept clips that cover >= 0.5 of the shorter window of some Opus pick; recall = share of Opus picks covered by a kept clip;
recall90 = same for the picks scored >= 90; pool recall = Opus picks covered by ANY candidate that reached the layers (kept or filtered)."""
import csv, json, sys
from pathlib import Path
def sec(t):
    p = [int(x) for x in t.split(":")]; return p[0] * 60 + p[1]
op = [(int(r["score"]), sec(r["start"]), sec(r["end"])) for r in csv.DictReader(open(sys.argv[1]))]
def hit(c, o):
    return max(0, min(c[1], o[2]) - max(c[0], o[1])) / min(c[1] - c[0], o[2] - o[1]) >= 0.5
print("| variant | kept | pool | precision | recall | recall(>=90) | pool recall | cost |\n|---|---|---|---|---|---|---|---|")
for v in sys.argv[3:]:
    d = json.loads(Path(rf"L:\Projects\Clipping\.data\shots-run\out\{v}\{sys.argv[2]}.json").read_text(encoding="utf-8"))
    k = [(c["start_s"], c["end_s"]) for c in d["kept"]]; allc = k + [(f["start_s"], f["end_s"]) for f in d["filtered"]]
    prec = sum(any(hit(c, o) for o in op) for c in k) / max(len(k), 1)
    rec = sum(any(hit(c, o) for c in k) for o in op) / len(op)
    top = [o for o in op if o[0] >= 90]; rec90 = sum(any(hit(c, o) for c in k) for o in top) / len(top)
    prec_pool = sum(any(hit(c, o) for c in allc) for o in op) / len(op)
    print(f"| {v} | {len(k)} | {len(allc)} | {prec:.2f} | {rec:.2f} | {rec90:.2f} | {prec_pool:.2f} | ${d['cost']:.3f} |")
