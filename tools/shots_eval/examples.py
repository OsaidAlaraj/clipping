"""10 side-by-side examples from a judge file (old route A vs scout B): examples.py <judge.json> > examples.md. Picks scout wins, losses and ties across episodes."""
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8")); P = [p for p in d["pairs"] if "A" in p]
def pick(cond, n):
    out, seen = [], {}
    for p in sorted(P, key=lambda p: p["rank"]):
        if cond(p["B_score"]) and seen.get(p["label"], 0) < 2 and p not in out:
            out.append(p); seen[p["label"]] = seen.get(p["label"], 0) + 1
        if len(out) == n: break
    return out
ex = pick(lambda s: s == 1, 4) + pick(lambda s: s == 0, 3) + pick(lambda s: 0 < s < 1, 3)
ex += [p for p in P if p not in ex][:10 - len(ex)]
def t(w): return f"{int(w[0]) // 60}:{int(w[0]) % 60:02d}-{int(w[1]) // 60}:{int(w[1]) % 60:02d}"
print(f"# 10 side-by-side examples: old route (A) vs scout route (B), rank-matched, blind judge both orders\n\nResult column: scout wins = B, old route wins = A, tie = half. Failures are included.\n")
for i, p in enumerate(ex[:10], 1):
    r = {1: "**scout wins**", 0: "**old route wins (a failure for scout)**"}.get(p["B_score"], "tie / mixed")
    print(f"## {i}. {p['label']} rank {p['rank']}: {r}\n\n| | old route (A) {t(p['A'])} | scout (B) {t(p['B'])} |\n|---|---|---|\n| text | {p['A_text'][:260].replace('|', '/')} | {p['B_text'][:260].replace('|', '/')} |\n")
