"""IoU of Opus clips vs our candidates for one source: opus_overlap.py <opus.csv> <cands.json> > report.md"""
import csv, json, sys
def sec(t):
    p = [int(x) for x in t.split(":")]
    return p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]
op = [(int(r["n"]), int(r["score"]), sec(r["start"]), sec(r["end"])) for r in csv.DictReader(open(sys.argv[1]))]
cs = json.load(open(sys.argv[2], encoding="utf-8"))
for c in cs:
    c["start_s"], c["end_s"] = float(c["start_s"]), float(c["end_s"])
def iou(a, b):
    i = max(0, min(a[1], b[1]) - max(a[0], b[0])); u = (a[1] - a[0]) + (b[1] - b[0]) - i
    return i / u if u else 0
def cov(o, c):   # share of the Opus clip that our candidate covers
    return max(0, min(o[1], c[1]) - max(o[0], c[0])) / max(o[1] - o[0], 1e-6)
print("| Opus # | score | window | best ours | IoU | covered | ours: status / reason |\n|---|---|---|---|---|---|---|")
hit_k = hit_any = 0
for n, sc, a, b in op:
    best = max(cs, key=lambda c: cov((a, b), (c["start_s"], c["end_s"])))
    cv = cov((a, b), (best["start_s"], best["end_s"])); io = iou((a, b), (best["start_s"], best["end_s"]))
    kept = best.get("filtered_layer") is None
    hit_any += cv >= 0.5; hit_k += cv >= 0.5 and kept
    st = "KEPT" if kept else f"filtered: {best.get('filtered_layer')} - {(best.get('filtered_reason') or '')[:70]}"
    print(f"| {n} | {sc} | {a//60}:{a%60:02d}-{b//60}:{b%60:02d} | {int(best['start_s'])//60}:{int(best['start_s'])%60:02d}-{int(best['end_s'])//60}:{int(best['end_s'])%60:02d} | {io:.2f} | {cv:.2f} | {st if cv >= 0.3 else 'none near'} |")
kept = [c for c in cs if c.get("filtered_layer") is None]
print(f"\nOpus clips (31): covered >=50% by any of our candidates: {hit_any}; by a KEPT clip: {hit_k}. Ours kept {len(kept)} of {len(cs)} candidates.")
print("Our kept clips matching an Opus pick (cover>=0.5 of the shorter):", sum(any(min(1, max(0, min(c['end_s'], o[3]) - max(c['start_s'], o[2])) / min(c['end_s'] - c['start_s'], o[3] - o[2])) >= .5 for o in op) for c in kept), "of", len(kept))
