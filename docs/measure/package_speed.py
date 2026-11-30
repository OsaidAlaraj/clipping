"""Package stage speed: time the model calls the stage makes (caption_lab, caption_check) at default vs low reasoning effort, on 3 real Joey segments."""
import json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from clipping import config
from clipping.adapters import vendors
config.load_dotenv(Path(r"L:\Projects\Clipping\.env"))
LLM = vendors.AzureOpenAILLM({})
segs = json.loads((ROOT / "docs/bakeoff/hooks-3/segments.json").read_text(encoding="utf-8"))["segments"][:3]
out = []
for effort in (None, "low"):
    for s in segs:
        for task, payload in (("caption_lab", {"language": "en", "dialect": None, "platform": "instagram_reels", "transcript": s["text"], "hook_text": "Backflip seven weeks after surgery", "brief_note": ""}),
                              ("caption_check", {"language": "en", "caption": "Seven weeks after spine surgery he still went for the backflip", "transcript": s["text"]})):
            LLM.cfg["effort"] = {task: effort}
            t = time.time(); r = LLM.complete_json(task, payload); dt = round(time.time() - t, 1)
            out.append({"effort": effort or "default", "task": task, "s": dt, "ok": isinstance(r, dict)})
            print(out[-1], flush=True)
json.dump(out, open(Path(__file__).with_name("package_speed.json"), "w"), indent=1)
