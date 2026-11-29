"""YouTube Data API v3 helper (key from .env, never printed). yt_api.py search "<query>" [minutes_min] -> long videos with views."""
import json, re, sys, urllib.parse, urllib.request
from pathlib import Path
KEY = next(l.split("=", 1)[1].strip() for l in Path(r"L:\Projects\Clipping\.env").read_text(encoding="utf-8").splitlines() if l.startswith("YOUTUBE_API_KEY="))
def api(path, **q):
    q["key"] = KEY
    with urllib.request.urlopen("https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q), timeout=30) as r:
        return json.load(r)
def secs(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso); h, mi, s = (int(x or 0) for x in m.groups()); return h * 3600 + mi * 60 + s
def search(q, min_min=30, lang=None, n=15):
    p = dict(part="snippet", q=q, type="video", videoDuration="long", maxResults=n, order="viewCount")
    if lang: p["relevanceLanguage"] = lang
    ids = [i["id"]["videoId"] for i in api("search", **p)["items"]]
    out = []
    for v in api("videos", part="contentDetails,statistics,snippet", id=",".join(ids))["items"]:
        d = secs(v["contentDetails"]["duration"])
        if d >= min_min * 60:
            out.append((v["id"], d // 60, int(v["statistics"].get("viewCount", 0)), v["snippet"]["channelTitle"], v["snippet"]["title"][:60]))
    return out
if __name__ == "__main__":
    for r in search(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 30, sys.argv[3] if len(sys.argv) > 3 else None):
        print(*r, sep=" | ")
