"""Mechanical score per variant (and per language) from results.json. The judge columns are an LLM's reading (gpt-5-mini, low effort), labelled as such."""
import collections
import json
from pathlib import Path

HERE = Path(__file__).parent
rows = json.loads((HERE / "results.json").read_text(encoding="utf-8"))


def cell(rs):
    n = len(rs)
    if not n:
        return {}
    j = lambda k, want=True: sum(1 for x in rs if (x.get("judge") or {}).get(k) is want)
    return {"n": n, "failed_or_empty": sum(1 for x in rs if x.get("failed") or not x["hook"]),
            "rules_ok": sum(1 for x in rs if x["rules_ok"]), "quote": sum(1 for x in rs if x["quote"]), "copy4plus": sum(1 for x in rs if x["copy4"]),
            "first_person": sum(1 for x in rs if x["first_person"]), "risky_word": sum(1 for x in rs if x["risky_word"]),
            "ungrounded_name_or_number": sum(1 for x in rs if x["ungrounded"]),
            "judge_narrated": j("narrated"), "judge_invented": j("invented"), "judge_off_topic": j("on_topic", False), "judge_unclear": j("clear", False),
            "judge_crude": j("crude"), "mean_words": round(sum(x["words"] for x in rs) / n, 1), "mean_s": round(sum(x["seconds"] for x in rs) / n, 1)}


out = {}
for v in dict.fromkeys(r["variant"] for r in rows):
    sel = [r for r in rows if r["variant"] == v]
    out[v] = {"all": cell(sel), "en": cell([r for r in sel if r["lang"] == "en"]), "ar": cell([r for r in sel if r["lang"] == "ar"]),
              "joey": cell([r for r in sel if r["segment"] in {s["id"] for s in json.loads((HERE / "segments.json").read_text(encoding="utf-8"))["segments"][:6]}])}
(HERE / "summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
cols = ["n", "rules_ok", "quote", "copy4plus", "first_person", "risky_word", "ungrounded_name_or_number", "judge_narrated", "judge_invented", "judge_off_topic", "judge_unclear", "mean_words", "mean_s"]
print("| variant | set | " + " | ".join(cols) + " |")
print("|" + "---|" * (len(cols) + 2))
for v, d in out.items():
    for s in ("all", "en", "ar", "joey"):
        if d[s]:
            print(f"| {v} | {s} | " + " | ".join(str(d[s][c]) for c in cols) + " |")
