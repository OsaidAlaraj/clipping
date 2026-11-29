"""Find the channel's own Shorts that were cut from each benchmark episode: list the channel's short videos (search by episode keywords), fetch
each short's audio slowly and anonymously, transcribe it with the system's own transcription adapter, and locate it inside the episode's
transcript by word n-gram overlap. Writes official_shorts (start_s, end_s, views) into truth.json. Shorts audio is deleted after.
usage: shorts_truth.py <label>..."""
import json, os, re, shutil, sys, time, unicodedata, urllib.parse
from pathlib import Path
ROOT = Path(r"L:\Projects\Clipping"); WT = Path(__file__).resolve().parents[2]; RUN = ROOT / ".data" / "shots-run"; BM = ROOT / ".data/benchmark/shots"
os.environ.update(CLIPPING_DATA_DIR=str(RUN), TMP=str(ROOT / ".data/tmp"), TEMP=str(ROOT / ".data/tmp"), PYTHONIOENCODING="utf-8")
sys.path.insert(0, str(WT / "backend")); sys.path.insert(0, str(WT / "tools" / "shots_eval"))
from clipping import config
config.load_dotenv(Path("L:/Projects/Clipping/.env")); os.environ.pop("DATABASE_URL", None)
from clipping import ffmpeg, ops
from clipping.alerts import registry
from clipping.db import Actor, get_db
import yt_dlp

QUERIES = {"en_podcast": ["Druski", "Theo Von Druski"], "ar_podcast": ["التشتت", "التركيز"], "en_gaming": ["Happy Game"], "en_business": ["Hormozi", "Ed Mylett"], "en_stream": ["Avengers", "Kai Cenat"]}
Q = {"quiet": True, "no_warnings": True, "js_runtimes": {"node": {}}, "sleep_interval": 3, "max_sleep_interval": 6, "retries": 2}
db = get_db(); db.migrate(); owner = ops.ensure_owner(db); ops.configure_adapters(db)
K = 4

def norm(w):
    w = unicodedata.normalize("NFKD", w.lower())
    return re.sub(r"[^\w]", "", "".join(c for c in w if not unicodedata.combining(c)))

for label in sys.argv[1:]:
    truth = json.load(open(BM / label / "truth.json", encoding="utf-8"))
    ep = [(s, norm(t)) for s, e, t in json.load(open(RUN / "words" / f"{label}.json", encoding="utf-8")) if norm(t)]
    lang = truth["lang"]
    index = {}
    for i in range(len(ep) - K):
        index.setdefault(tuple(w for _, w in ep[i:i + K]), []).append(i)
    shorts, seen = [], set()
    import yt_api   # Data API: the channel's most-viewed short videos (<= 60 s), with real view counts
    try:
        ids = [i["id"]["videoId"] for i in yt_api.api("search", part="snippet", channelId=truth["channel_id"], type="video", videoDuration="short", order="viewCount", maxResults=50)["items"]]
        for v in yt_api.api("videos", part="contentDetails,statistics", id=",".join(ids))["items"]:
            d = yt_api.secs(v["contentDetails"]["duration"])
            if 0 < d <= 65 and v["id"] != truth["id"]:
                seen.add(v["id"]); shorts.append({"id": v["id"], "view_count": int(v["statistics"].get("viewCount", 0))})
    except Exception as exc:
        print(label, "api list failed", str(exc)[:80], flush=True)
    shorts = shorts[:40]
    print(label, "short candidates", len(shorts), flush=True)
    found, tmp = [], ROOT / ".data/tmp" / f"shorts_{label}"
    tmp.mkdir(exist_ok=True)
    for e in shorts:
        try:
            with yt_dlp.YoutubeDL({**Q, "format": "bestaudio[ext=m4a]/bestaudio", "outtmpl": str(tmp / "%(id)s.%(ext)s")}) as y:
                info = y.extract_info(f"https://www.youtube.com/watch?v={e['id']}", download=True)
            audio = ffmpeg.extract_audio(Path(y.prepare_filename(info)), tmp / f"{e['id']}.wav")
            with db.session(Actor.worker()) as conn:
                res = registry.call(conn, "transcription", "transcribe", {"language": lang, "dialect_hint": None, "duration_s": float(info["duration"]), "keyterms": [], "audio_path": str(audio)}, owner.operator_id)
            sw = [norm(w["text"]) for w in res[0].get("words") or [] if norm(w["text"])]
        except Exception as exc:
            print("  skip", e["id"], str(exc)[:70], flush=True); continue
        votes = {}
        for j in range(len(sw) - K):
            for i in index.get(tuple(sw[j:j + K]), []):
                votes.setdefault(i - j, []).append(j)
        best = None
        for off in votes:
            near = sum(len(js) for o, js in votes.items() if abs(o - off) <= 12)
            if best is None or near > best[0]:
                best = (near, off)
        need = 0.3 * max(len(sw) - K, 1)
        if best and best[0] >= need and len(sw) > 12:
            a, b = ep[max(best[1], 0)][0], ep[min(best[1] + len(sw), len(ep) - 1)][0]
            found.append({"id": info["id"], "title": info["title"], "views": e.get("view_count") or info.get("view_count"), "start_s": round(a, 2), "end_s": round(b, 2), "dur": info["duration"], "cover": round(best[0] / max(len(sw) - K, 1), 2)})
            print("  match", e["id"], round(a), round(b), info.get("view_count"), flush=True)
    truth["official_shorts"] = sorted(found, key=lambda r: r["start_s"])
    json.dump(truth, open(BM / label / "truth.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    shutil.rmtree(tmp, ignore_errors=True)
    print(label, "official shorts matched", len(found), flush=True)
