"""Offline hybrid variant: union of the base and scout candidate pools, ranked by consensus.
  hybrid.py label...   writes .data/shots-run/out/hybrid/<label>.json in the same shape as run_engine.py output.
Each pool candidate keeps its own final `score`; the hybrid rank is the mean of its rank inside each variant's pool
(a candidate missing from one variant gets that pool's size + 1), so a moment both engines like wins. Overlapping windows
(>= 0.5 of the shorter) are merged to the better-ranked one. No heatmap prior is used: the heatmap is also the metric."""
import json, sys
from pathlib import Path

OUT = Path(r"L:\Projects\Clipping\.data\shots-run\out")


def load(v, label):
    return json.loads((OUT / v / f"{label}.json").read_text(encoding="utf-8"))


def share(a, b):
    inter = max(0.0, min(a["end_s"], b["end_s"]) - max(a["start_s"], b["start_s"]))
    return inter / max(min(a["end_s"] - a["start_s"], b["end_s"] - b["start_s"]), 1e-6)


def build(label):
    pools = {v: sorted([c for c in load(v, label)["pool"] if c.get("kept")], key=lambda c: -c["score"]) for v in ("base", "scout")}
    items = [dict(c, _v=v) for v, p in pools.items() for c in p]
    def rank_in(c, v):
        for i, x in enumerate(pools[v]):
            if share(x, c) >= 0.5:
                return i + 1
        return len(pools[v]) + 1
    for c in items:
        c["_r"] = (rank_in(c, "base") + rank_in(c, "scout")) / 2
    items.sort(key=lambda c: (c["_r"], -c["score"]))
    kept = []
    for c in items:
        if all(share(c, k) < 0.5 for k in kept):
            kept.append(c)
    n = max(len(pools["base"]), len(pools["scout"]))
    kept = [dict(c, rank=i + 1) for i, c in enumerate(kept[:n])]
    d = {"label": label, "variant": "hybrid", "kept": kept, "pool": kept}
    (OUT / "hybrid").mkdir(exist_ok=True)
    (OUT / "hybrid" / f"{label}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return len(kept)


for lb in sys.argv[1:]:
    print(lb, build(lb))
