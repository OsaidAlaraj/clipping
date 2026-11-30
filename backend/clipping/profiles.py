"""Content profiles: what a good moment is for each type of video. One row per type in `content_profiles` (data, not code,
so a new type needs no release). A profile sets the clip count and length, the signal weights, what counts as a moment,
the crop, audio and edit style and the engine route.

Every field has a default here, so a row with missing or broken fields still works, and an unknown niche uses the
`general` profile. The owner's per-video choice (`source_assets.profile`) wins over the campaign niche."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

FEATURES = ("hook", "standalone", "payoff", "emotion", "value", "energy", "peaks", "laughter", "length_fit", "action")
GENERAL = "general"
MIN_LENGTH_S, MAX_LENGTH_S = 5.0, 180.0
FLOOR_CLIPS = 3              # a video always gives at least this many (when it has that many usable moments)
CEILING_PER_MIN = 1.5        # the most clips per source minute; the score cut-off, not this, decides the usual count
SHORT_FLOOR_S = 8.0          # a short source never shrinks a window below this

DEFAULTS: dict = {
    "label": "General", "clips": 10, "min_clips": 4, "max_clips": 20, "full_episode_min": 30,
    "length_min_s": 15, "length_max_s": 60,
    "weights": {"hook": 0.18, "standalone": 0.17, "payoff": 0.15, "emotion": 0.15, "value": 0.10, "energy": 0.05,
                "peaks": 0.08, "laughter": 0.05, "length_fit": 0.07, "action": 0.0},
    "moments": ["a standalone moment with a payoff"],
    "crop": "follow_speaker", "audio": "speech", "edit": "dead_air_out", "route": ["own", "topic"],
    "needs_speech": True, "info_ok": False,
}


def _num(value, default, low, high) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = float(default)
    number = number if number == number else float(default)                      # NaN falls back too
    return min(max(number, low), high)


def _text(value, default: str) -> str:
    return " ".join(value.split())[:40] if isinstance(value, str) and value.strip() else default


def _names(value, default) -> tuple[str, ...]:
    items = [str(v).strip().lower() for v in value if str(v).strip()] if isinstance(value, (list, tuple)) else []
    return tuple(dict.fromkeys(items)) or tuple(default)


@dataclass(frozen=True)
class Profile:
    name: str
    label: str
    clips: int
    min_clips: int
    max_clips: int
    full_episode_min: float
    length_min_s: float
    length_max_s: float
    weights: dict
    moments: tuple
    crop: str
    audio: str
    edit: str
    route: tuple
    needs_speech: bool
    info_ok: bool
    fixed_clips: int | None = None       # the owner's own number of clips (the Recipe's "number of clips"); None = the cut-off decides
    cutoff_pct: int | None = None        # the owner's own score cut-off percentile (the Recipe's "score cut-off"); None = moment_rank's default

    @classmethod
    def build(cls, name: str, config: dict | None) -> "Profile":
        """A profile from a (possibly partial or broken) config: every field that is missing or invalid takes its default."""
        config = config if isinstance(config, dict) else {}
        d = DEFAULTS
        min_clips = int(_num(config.get("min_clips"), d["min_clips"], 1, 20))
        max_clips = int(_num(config.get("max_clips"), d["max_clips"], min_clips, 40))
        clips = int(_num(config.get("clips"), d["clips"], min_clips, max_clips))
        low = _num(config.get("length_min_s"), d["length_min_s"], MIN_LENGTH_S, MAX_LENGTH_S)
        high = _num(config.get("length_max_s"), d["length_max_s"], MIN_LENGTH_S, MAX_LENGTH_S)
        if high <= low:                                     # a broken range falls back to the default range
            low, high = float(d["length_min_s"]), float(d["length_max_s"])
        given = config.get("weights") if isinstance(config.get("weights"), dict) else {}
        weights = {f: _num(given.get(f), d["weights"][f], 0.0, 1.0) for f in FEATURES}
        if sum(weights.values()) <= 0:
            weights = dict(d["weights"])
        moments = [str(m)[:120] for m in config.get("moments", []) if isinstance(m, str)] if isinstance(config.get("moments"), list) else []
        return cls(
            name=name, label=_text(config.get("label"), d["label"]), clips=clips, min_clips=min_clips, max_clips=max_clips,
            full_episode_min=_num(config.get("full_episode_min"), d["full_episode_min"], 1, 600), length_min_s=low, length_max_s=high,
            weights=weights, moments=tuple(moments or d["moments"]), crop=_text(config.get("crop"), d["crop"]),
            audio=_text(config.get("audio"), d["audio"]), edit=_text(config.get("edit"), d["edit"]),
            route=_names(config.get("route"), d["route"]),
            needs_speech=bool(config.get("needs_speech", d["needs_speech"])), info_ok=bool(config.get("info_ok", d["info_ok"])))

    def style(self) -> dict:
        return {"crop": self.crop, "audio": self.audio, "edit": self.edit}

    def target(self, duration_s: float) -> int:
        """How many clips this video should give: the profile's count for a full episode, scaled by length."""
        scaled = round(self.clips * float(duration_s) / (self.full_episode_min * 60))
        return min(max(scaled, self.min_clips), self.max_clips)

    @property
    def floor(self) -> int:
        """The fewest clips worth making from any video: a low floor, so a poor video gives few clips, not padded ones."""
        return min(self.min_clips, FLOOR_CLIPS)

    def ceiling(self, duration_s: float) -> int:
        """The most clips one video may give. The score cut-off decides how many come out below this; the ceiling only stops
        a long, rich video from flooding the queue (about CEILING_PER_MIN clips per minute of source, never above max_clips).
        A number the owner set in the Recipe (`fixed_clips`) replaces the formula."""
        if self.fixed_clips:
            return int(self.fixed_clips)
        by_length = math.ceil(float(duration_s) / 60 * CEILING_PER_MIN)
        return min(max(by_length, self.floor, 1), self.max_clips)

    def length_for(self, duration_s: float, campaign: tuple[float, float] | None = None) -> tuple[float, float]:
        """The clip length range for this video. A source too short to hold the minimum clip count shrinks the range in
        proportion; the campaign's own length rules always win."""
        low, high = self.length_min_s, self.length_max_s
        need = self.min_clips * low * 1.25
        if 0 < duration_s < need:
            factor = duration_s / need
            low = max(round(low * factor), SHORT_FLOOR_S)
            high = min(high, max(round(high * factor), low * 2))
        if campaign:
            lo, hi = max(low, campaign[0]), min(high, campaign[1])
            low, high = (lo, hi) if lo < hi else campaign
        return float(low), float(high)


# ------------------------------------------------------------------ lookup

def _key(value) -> str:
    return " ".join(str(value or "").lower().replace("&", " ").replace("-", "_").replace("/", " ").split()).replace(" ", "_")


def get(conn, niche_or_name) -> Profile:
    """The profile named like this, else the one that lists this niche, else the general profile."""
    key = _key(niche_or_name)
    rows = conn.execute("select name, niches, config from content_profiles where active").fetchall()
    for row in rows:
        if row["name"] == key:
            return Profile.build(row["name"], row["config"])
    for row in rows:
        if key and key in [_key(n) for n in row["niches"]]:
            return Profile.build(row["name"], row["config"])
    general = next((r for r in rows if r["name"] == GENERAL), None)
    return Profile.build(GENERAL, general["config"] if general else None)


# What a campaign says about its type. A match in the campaign's own type list (the marketplace's "allowed categories") counts
# most, its name next, the words of the brief least. Needs TYPE_MIN points, else the category default stands.
TYPE_HINTS: dict[str, tuple[str, ...]] = {
    "entertainment": ("entertainment", "comedy", "comedian", "funny", "funniest", "stunt", "prank", "challenge", "backflip", "viral"),
    "sports": ("sports", "sport", "football", "soccer", "basketball", "nba", "nfl", "ufc", "mma", "boxing", "wrestling", "tennis", "athlete"),
    "stream": ("gaming", "gameplay", "twitch", "streamer", "esports", "fortnite", "minecraft", "valorant"),
    "podcast": ("podcast", "interview", "talk show", "conversation"),
    "film_tv": ("film", "movie", "tv series", "trailer", "episode clips"),
    "music": ("music", "song", "concert", "lyrics"),
    "promo": ("advertising", "ugc", "promo", "advert"),
    "lifestyle": ("lifestyle", "vlog", "behind the scenes"),
}
TYPE_MIN = 3
POINTS = {"type": 3, "name": 2, "brief": 1}
BRIEF_CHARS = 4000


def _words_in(text: str, key: str) -> bool:
    return f" {key} " in f" {_key(text).replace('_', ' ')} "


def infer(conn, campaign: dict, version: dict | None) -> dict | None:
    """The profile the campaign itself points to: {"profile", "label", "points", "matched": [(where, word)]} or None.
    Cheap and readable on purpose (keywords, not a model), so the owner can see why and override it."""
    version = version or {}
    rules = version.get("rules_json") if isinstance(version.get("rules_json"), dict) else {}
    items = rules.get("spec", {}).get("items", []) if isinstance(rules.get("spec"), dict) else []
    types = " ".join(str(v) for i in items if isinstance(i, dict) and i.get("key") == "content.allowed_categories"
                     for v in (i.get("value") if isinstance(i.get("value"), list) else [i.get("value")]))
    name = str(campaign.get("name") or "")
    brief = re.sub(r"https?://\S+|\(\S+\)", " ", str(version.get("raw_text") or ""))[:BRIEF_CHARS]
    live = {r["name"] for r in conn.execute("select name from content_profiles where active").fetchall()}
    best = None
    for profile, words in TYPE_HINTS.items():
        if profile not in live:
            continue
        matched = [(where, w) for where, text in (("type", types), ("name", name), ("brief", brief)) for w in words if _words_in(text, w)]
        points = sum(POINTS[where] for where, _ in matched)
        if points >= TYPE_MIN and (best is None or points > best["points"]):
            best = {"profile": profile, "points": points, "matched": matched}
    return best


def choose(conn, source: dict, campaign: dict, version: dict | None = None) -> tuple[Profile, dict]:
    """The profile for this video and why: the owner's per-video choice, else what the campaign's type and brief point to,
    else the campaign's category default. The reason is stored with the run so the owner sees it and can override it."""
    if source.get("profile"):
        prof = get(conn, source["profile"])
        return prof, {"by": "owner", "profile": prof.name, "label": prof.label}
    found = infer(conn, campaign, version)
    if found:
        prof = get(conn, found["profile"])
        if prof.name == found["profile"]:
            words = list(dict.fromkeys(w for _, w in found["matched"]))[:6]
            return prof, {"by": "campaign", "profile": prof.name, "label": prof.label, "matched": words, "points": found["points"]}
    niche = conn.execute("select name from categories where id = %s", (campaign.get("category_id"),)).fetchone()
    prof = get(conn, niche["name"] if niche else None)
    return prof, {"by": "category", "profile": prof.name, "label": prof.label, "category": niche["name"] if niche else None}


def for_source(conn, source: dict, campaign: dict, version: dict | None = None) -> Profile:
    return choose(conn, source, campaign, version)[0]


def listing(conn) -> list[dict]:
    return [{"name": r["name"], "label": Profile.build(r["name"], r["config"]).label}
            for r in conn.execute("select name, config from content_profiles where active order by name").fetchall()]
