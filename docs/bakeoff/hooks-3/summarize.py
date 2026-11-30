import json, collections
r = json.load(open("results.json", encoding="utf-8"))
by = collections.defaultdict(list)
for x in r: by[x["variant"]].append(x)
out = {}
for v, rows in by.items():
    n = len(rows); j = lambda k: sum(1 for x in rows if (x.get("judge") or {}).get(k) is True)
    out[v] = {"n": n, "failed": sum(1 for x in rows if x.get("failed") or not x["hook"]),
              "rules_ok": sum(1 for x in rows if x["rules_ok"]), "quote": sum(1 for x in rows if x["quote"]),
              "risky_word": sum(1 for x in rows if x["crude_word"]), "off_topic": n - j("on_topic"), "crude_judge": j("crude"),
              "unclear": n - j("clear"), "mean_words": round(sum(x["words"] for x in rows) / n, 1),
              "mean_s": round(sum(x["seconds"] for x in rows) / n, 1)}
print(json.dumps(out, indent=1))
json.dump(out, open("summary.json", "w"), indent=1)
