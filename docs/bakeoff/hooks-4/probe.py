"""Which Azure deployments does the resource answer? Prints name -> status only (never keys)."""
import sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend"))
from clipping import config
from clipping.adapters import vendors
config.load_dotenv(Path(r"L:\Projects\Clipping\.env"))
import os
for name in sys.argv[1:]:
    os.environ["AZURE_OPENAI_DEPLOYMENT"] = name
    try:
        r = vendors.AzureOpenAILLM({}).complete_json("hook_edit", {"transcript": "I tried to backflip a jet ski", "language": "en", "brief": {}, "candidates": ["a b c"]})
        print(name, "ok", str(r)[:60])
    except Exception as e:
        print(name, "no", repr(e)[:110])
