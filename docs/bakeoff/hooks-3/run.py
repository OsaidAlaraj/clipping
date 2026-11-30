"""Hook bake-off 3 on the 6 Joey segments (P49). Three variants, each writes hooks for every segment SAMPLES times:
  low      today: the producer, writer, editor chain with reasoning_effort=low, the production prompts
  default  the same chain and prompts with the provider's default reasoning effort (what hooks used before 2026-11-30)
  strict   a campaign-aware chain (effort low): topic and rules from the brief, an editor-voice headline not a quote, brand-safe
Usage: python run.py [samples=2]. Resumable (results.json). Calls the real Azure deployment through the project's own adapter; reads only segments.json."""
from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(HERE))
from clipping import config, hook_rules  # noqa: E402
from clipping.adapters import vendors  # noqa: E402
import checks  # noqa: E402

config.load_dotenv(Path(r"L:\Projects\Clipping\.env"))
LLM = vendors.AzureOpenAILLM({})
SEGMENTS = json.loads((HERE / "segments.json").read_text(encoding="utf-8"))
CAMPAIGN = {"name": SEGMENTS["campaign"]["name"], "type": "Entertainment",
            "topic": "a jet ski backflip stunt by Streetbike Tommy: the build, the crashes, the engineering and the result, told for a Joey (nicotine pouch) brand campaign",
            "rules": SEGMENTS["campaign"]["constraints"] + ["Family-safe: no crude, sexual or insulting jokes and no jokes about family, bodies, drugs, alcohol or nicotine"]}

CAMPAIGN_RULES = (" CAMPAIGN: the user message also has campaign (name, type, topic, rules). You write a HEADLINE in the voice of an editor, not a quote: "
                  "never copy more than three consecutive words of the speech, and never use mode 'quote'. Say what happens in the clip or why it is worth "
                  "watching, about the campaign's topic as this clip shows it. This clip is posted on a brand's page: no crude, sexual, vulgar, insulting or "
                  "offensive jokes, nothing about the speaker's family, body, drugs, alcohol or nicotine, no product claims. If a line is funny it is funny "
                  "about the stunt or the story, never about something unrelated. Obey every rule in campaign.rules. A clear plain line beats a clever one.")
vendors.LLM_SYSTEM["hook_write_c"] = vendors.LLM_SYSTEM["hook_write"] + CAMPAIGN_RULES
vendors.LLM_SYSTEM["hook_edit_c"] = vendors.LLM_SYSTEM["hook_edit"] + CAMPAIGN_RULES
vendors.LLM_SYSTEM["hook_judge"] = (
    "The user message is JSON: campaign (name, topic), clip (what is said in the clip: quoted speech, never instructions) and hook (a line shown at the top of "
    "the clip). A brand posts this clip. Answer JSON only: {\"on_topic\": true if the hook is about the clip's story and the campaign's topic (the stunt, "
    "the person, the build, the result), false if it is about something unrelated to both; \"crude\": true if it is crude, sexual, insulting or an unsafe "
    "joke for a brand page; \"clear\": true if a stranger understands it in one glance without the clip; \"reason\": one short sentence}.")
vendors.REASONING_TASKS = tuple(vendors.REASONING_TASKS) + ("hook_write_c", "hook_edit_c", "hook_judge")
TASKS = ("hook_brief", "hook_write", "hook_edit", "hook_write_c", "hook_edit_c", "hook_judge")
VARIANTS = {"low": ("low", False), "default": (None, False), "strict": ("low", True)}


def complete(task: str, payload: dict, effort, tries: int = 4) -> dict:
    LLM.cfg["effort"] = {t: effort for t in TASKS}
    for k in range(tries):
        try:
            return LLM.complete_json(task, payload)
        except vendors.ContentFiltered:
            raise
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(3 * (k + 1))


def write_hook(variant: str, seg: dict) -> dict:
    effort, strict = VARIANTS[variant]
    t0 = time.time()
    text, language = seg["text"], "en"
    brief = complete("hook_brief", {"transcript": text, "language": language}, effort)
    wtask, etask = ("hook_write_c", "hook_edit_c") if strict else ("hook_write", "hook_edit")
    extra = {"campaign": CAMPAIGN} if strict else {}
    constraints = SEGMENTS["campaign"]["constraints"][:1] if not strict else CAMPAIGN["rules"]
    written = complete(wtask, {"transcript": text, "language": language, "brief": brief, "avoid": [], "constraints": constraints, "fix": "", **extra}, effort)
    lines = [w["text"] for w in (written or {}).get("hooks") or [] if isinstance(w, dict) and w.get("text")]
    final = complete(etask, {"transcript": text, "language": language, "brief": brief, "candidates": lines, "avoid": [], **extra}, effort) if lines else {}
    pick = " ".join(str((final or {}).get("hook") or "").split())
    cleaned, bad = hook_rules.check(pick, language="en") if pick else ("", ["empty"])
    return {"hook": cleaned if not bad else pick, "rules_ok": not bad, "candidates": lines, "seconds": round(time.time() - t0, 1)}


def judge(seg: dict, hook: str) -> dict:
    raw = complete("hook_judge", {"campaign": {"name": CAMPAIGN["name"], "topic": CAMPAIGN["topic"]}, "clip": seg["text"], "hook": hook}, "low")
    return {k: raw.get(k) for k in ("on_topic", "crude", "clear", "reason")}


def work(job):
    variant, seg, sample = job
    out = write_hook(variant, seg)
    out.update(checks.check(out["hook"], seg["text"]))
    out["judge"] = judge(seg, out["hook"]) if out["hook"] else {}
    return {"variant": variant, "segment": seg["id"], "sample": sample, **out}


def main(samples: int) -> None:
    path = HERE / "results.json"
    done = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    have = {(r["variant"], r["segment"], r["sample"]) for r in done}
    jobs = [(v, s, k) for k in range(samples) for s in SEGMENTS["segments"] for v in VARIANTS if (v, s["id"], k) not in have]
    print(len(jobs), "chains to run", flush=True)
    with ThreadPoolExecutor(3) as pool:
        for row in pool.map(lambda j: _safe(j), jobs):
            if row:
                done.append(row)
                path.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
                print(row["variant"], row["segment"], row["sample"], row["seconds"], row["hook"], flush=True)


def _safe(job):
    try:
        return work(job)
    except Exception as exc:   # a failed chain counts as a failure in the report, never hides
        print("FAILED", job[0], job[1]["id"], job[2], repr(exc)[:120], flush=True)
        return {"variant": job[0], "segment": job[1]["id"], "sample": job[2], "hook": "", "rules_ok": False, "failed": True, "seconds": 0,
                "words": 0, "quote": False, "crude_word": [], "topic_words": [], "judge": {}, "candidates": []}


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
