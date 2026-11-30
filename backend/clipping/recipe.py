"""The controls resolver (P11, P19; docs/specs/recipe-api.md): for a clip, project, campaign and account it answers, for every automatic
decision, `{key, value, mode: auto|on|off|value, reason, source, locked}`. The pipeline reads the same answers, so what the screen
says is what runs.

Order, strongest first:  campaign rule (a lock: it can only be narrowed)  >  clip override  >  project Recipe  >  account default
Recipe  >  system Auto.

* A level holds `{auto, settings}`. `settings` has an entry only for a decision the owner set: {"mode": "on"|"off"|"value", "value"}.
  A missing entry means Auto. No row at a level means the level inherits.
* `auto: true` on a level is the master switch: that level's own entries are ignored and so are the broader levels below it, so the
  system chooses everything (the campaign's locks still apply, a narrower level still counts).
* A campaign rule either fixes the value (`locked`: the logo the brief requires or forbids) or gives limits (the clip length range).
  Lower levels can only choose inside the limits: a value outside them is clamped and the row says so."""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from typing import Any

from . import brief_spec, brief_wiring, profiles
from .core import AppError, get_setting
from .db import Jsonb

LEVELS = ("clip", "project", "account")            # narrow to broad; the campaign sits above all of them, the system below
SOURCES = ("campaign_rule", "clip", "project", "account", "system")
CAMERA = ("follow_speaker", "centre", "blur_pad")
LAYOUTS = ("single", "gaming", "split", "reaction")
HOOK_STYLES = ("top", "middle", "bottom")
CUTOFF_RANGE = (0, 90)                              # score cut-off as a percentile of the episode's moments
CLIPS_RANGE = (1, 40)


@dataclass(frozen=True)
class Spec:
    key: str
    group: str            # find | edit | sound | look
    label: str
    kind: str             # switch | number | range | choice
    choices: tuple = ()
    brief: str = ""       # one line for the row's help text


SPECS: tuple[Spec, ...] = (
    Spec("clips", "find", "Number of clips", "number", brief="The most clips one video may give. The score cut-off can keep fewer."),
    Spec("length", "find", "Clip length", "range", brief="Shortest and longest clip, in seconds, inside what the campaign allows."),
    Spec("cutoff", "find", "Score cut-off", "number", brief="Moments scoring below this percentile of the video are set aside (they stay in Filtered)."),
    Spec("tighten", "edit", "Tighten pauses", "switch", brief="Cut dead air and trim the edges to the first and last word."),
    Spec("zoom", "edit", "Zoom on emphasis", "switch", brief="Quick punch-in on the loudest words."),
    Spec("camera", "edit", "Camera", "choice", CAMERA, "Follow the speaker's face, a centred crop, or the whole picture on a blurred pad."),
    Spec("layout", "edit", "Layout", "choice", LAYOUTS, "One picture, a gaming stack, a split with a second feed, or a reaction."),
    Spec("music", "sound", "Music", "switch", brief="A licensed bed under the voice when the clip suits one."),
    Spec("hook", "look", "Hook text", "switch", brief="The opening line on screen."),
    Spec("hook_style", "look", "Hook position", "choice", HOOK_STYLES, "Where the hook sits on the picture."),
    Spec("captions", "look", "Captions", "switch", brief="Burned-in subtitles."),
    Spec("caption_style", "look", "Caption style", "choice", (), "How the captions look (the list is the caption styles)."),
    Spec("brand", "look", "Brand assets", "switch", brief="The logo, overlay or end card attached to the campaign."),
)
BY_KEY = {s.key: s for s in SPECS}


# ------------------------------------------------------------------ values

def _caption_styles() -> tuple[str, ...]:
    from .adapters import caption_render
    return tuple(caption_render.STYLES)


def _choices(spec: Spec) -> tuple:
    return _caption_styles() if spec.key == "caption_style" else spec.choices


def _bad(message: str) -> AppError:
    return AppError(message, "bad_recipe")


def clean_value(spec: Spec, value: Any) -> Any:
    """The value in its stored form, or the refusal that names the decision."""
    if spec.kind == "number":
        low, high = CUTOFF_RANGE if spec.key == "cutoff" else CLIPS_RANGE
        try:
            number = int(value)
        except (TypeError, ValueError):
            raise _bad(f"{spec.label} must be a whole number.") from None
        if not low <= number <= high:
            raise _bad(f"{spec.label} must be between {low} and {high}.")
        return number
    if spec.kind == "range":
        try:
            low, high = float(value["min_s"]), float(value["max_s"])
        except (TypeError, KeyError, ValueError):
            raise _bad("Clip length needs min_s and max_s in seconds.") from None
        if not (profiles.MIN_LENGTH_S <= low < high <= profiles.MAX_LENGTH_S):
            raise _bad(f"Clip length must stay between {profiles.MIN_LENGTH_S:g} and {profiles.MAX_LENGTH_S:g} seconds, shortest below longest.")
        return {"min_s": low, "max_s": high}
    if spec.kind == "choice":
        if value not in _choices(spec):
            raise _bad(f"{spec.label} must be one of: {', '.join(_choices(spec))}.")
        return value
    return bool(value)


def clean_entry(key: str, entry: Any) -> dict | None:
    """One stored setting {"mode", "value"}; None for Auto (the entry is dropped)."""
    spec = BY_KEY.get(key)
    if spec is None:
        raise _bad(f"There is no decision called {key}.")
    mode = entry.get("mode") if isinstance(entry, dict) else entry
    if mode in (None, "auto"):
        return None
    if spec.kind == "switch":
        if mode not in ("on", "off"):
            raise _bad(f"{spec.label} is on, off or auto.")
        return {"mode": mode}
    if mode != "value" or not isinstance(entry, dict) or "value" not in entry:
        raise _bad(f"{spec.label} takes a value, or auto.")
    return {"mode": "value", "value": clean_value(spec, entry["value"])}


# ------------------------------------------------------------------ campaign rules (the locks)

def campaign_rules(conn, campaign: dict | None, version: dict | None) -> dict[str, dict]:
    """What the approved brief fixes: {key: {"mode", "value", "locked", "limits", "reason"}}. Only keys the brief speaks about appear."""
    out: dict[str, dict] = {}
    if not campaign or not version:
        return out
    rules = version.get("rules_json") or {}
    spec = brief_wiring.spec_of(rules)
    low, high = float(get_setting(conn, "clip_min_duration_s")), float(get_setting(conn, "clip_max_duration_s"))
    stated_min, stated_max = brief_spec.first_value(spec, "length.min_s"), brief_spec.first_value(spec, "length.max_s")
    if stated_min or stated_max:
        lo, hi = max(low, float(stated_min or low)), min(high, float(stated_max or high))
        said = " and ".join(p for p in (f"at least {stated_min:g} s" if stated_min else "", f"at most {stated_max:g} s" if stated_max else "") if p)
        out["length"] = {"locked": False, "limits": {"min_s": lo, "max_s": hi}, "reason": f"The brief says clips are {said}."}
    logo = brief_wiring.asset_requirements(rules) or {}
    if logo.get("requirement") == "required":
        out["brand"] = {"locked": True, "mode": "on", "value": True, "reason": "The brief requires the logo on every clip."}
    elif logo.get("requirement") == "forbidden":
        out["brand"] = {"locked": True, "mode": "off", "value": False, "reason": "The brief forbids any logo on a clip."}
    return out


def _clamp_range(value: dict, limits: dict) -> tuple[dict, bool]:
    low, high = max(value["min_s"], limits["min_s"]), min(value["max_s"], limits["max_s"])
    if low >= high:                                            # no overlap: the campaign's own range stands
        return {"min_s": limits["min_s"], "max_s": limits["max_s"]}, True
    return {"min_s": low, "max_s": high}, (low, high) != (value["min_s"], value["max_s"])


def check_against_rules(conn, key: str, entry: dict | None, rules: dict[str, dict]) -> None:
    """A write that fights a lock is refused with the sentence that says why (the resolver would ignore it anyway)."""
    rule = rules.get(key)
    if not rule or entry is None:
        return
    if rule["locked"] and (entry["mode"] != rule["mode"]):
        raise AppError(f"{BY_KEY[key].label} is fixed by the campaign. {rule['reason']}", "campaign_lock")
    if key == "length":
        _, clamped = _clamp_range(entry["value"], rule["limits"])
        if clamped:
            lim = rule["limits"]
            raise AppError(f"The campaign allows clips of {lim['min_s']:g} to {lim['max_s']:g} seconds. {rule['reason']}", "campaign_lock")


# ------------------------------------------------------------------ stored levels

def _load(conn, level: str, ref_id) -> dict | None:
    if ref_id is None:
        return None
    return conn.execute("select * from recipes where level = %s and ref_id = %s", (level, ref_id)).fetchone()


def _entries(record: dict | None) -> dict:
    return (record or {}).get("settings") or {}


def _active_levels(records: dict[str, dict | None]) -> list[tuple[str, dict]]:
    """The levels whose entries count, narrow to broad: a level with the master switch on stops the walk (itself included)."""
    out = []
    for level in LEVELS:
        record = records.get(level)
        if record is None:
            continue
        if record["auto"]:
            break
        out.append((level, record))
    return out


# ------------------------------------------------------------------ system Auto (what runs when nobody chose)

@dataclass
class Context:
    """Everything the automatic decisions look at. Any part may be missing (the account's default Recipe has no video)."""
    source: dict | None = None
    campaign: dict | None = None
    version: dict | None = None
    clip: dict | None = None
    account_id: Any = None
    profile: profiles.Profile | None = None
    why_profile: dict | None = None
    template: dict | None = None
    niche: str | None = None

    @property
    def meta(self) -> dict:
        return (self.clip or {}).get("render_meta") or {}

    @property
    def duration(self) -> float:
        return float((self.source or {}).get("duration_s") or 0)


def build_context(conn, *, clip: dict | None = None, source: dict | None = None, campaign: dict | None = None, version: dict | None = None,
                  account_id=None, template: dict | None = None) -> Context:
    ctx = Context(clip=clip, account_id=account_id if account_id is not None else (clip or {}).get("account_id"))
    if clip is not None and source is None:
        source = conn.execute("select s.* from source_assets s join candidates c on c.source_id = s.id where c.id = %s", (clip["candidate_id"],)).fetchone()
    if source is not None and campaign is None:
        campaign = conn.execute("select * from campaigns where id = %s", (source["campaign_id"],)).fetchone()
    if campaign is not None and version is None:
        vid = (clip or {}).get("campaign_version_id") or campaign.get("approved_version_id")
        version = conn.execute("select * from campaign_versions where id = %s", (vid,)).fetchone() if vid else None
    ctx.source, ctx.campaign, ctx.version = source, campaign, version
    if source is not None and campaign is not None:
        ctx.profile, ctx.why_profile = profiles.choose(conn, source, campaign, version)
    if campaign is not None:
        niche = conn.execute("select name from categories where id = %s", (campaign.get("category_id"),)).fetchone()
        ctx.niche = niche["name"] if niche else None
    if template is None:
        template = _template_spec(conn, ctx)
    ctx.template = template
    return ctx


def _template_spec(conn, ctx: Context) -> dict:
    from .adapters import media
    spec = dict(media.TEMPLATE_DEFAULTS)
    tid = ctx.meta.get("template_id")
    row = conn.execute("""select v.spec from template_versions v join templates t on t.id = v.template_id and t.current_version = v.version_no
                          where t.id = %s""", (tid,)).fetchone() if tid else None
    if row:
        spec.update(row["spec"] or {})
    return spec


def _auto(conn, spec: Spec, ctx: Context) -> tuple[Any, str]:
    """(value, reason) the system chooses for this decision when nobody did. A value of None means: decided when the clip is made."""
    prof, meta, tpl = ctx.profile, ctx.meta, ctx.template or {}
    key = spec.key
    if key == "clips":
        if prof is None or not ctx.duration:
            return None, "Decided per video from its length and the score cut-off."
        n = prof.ceiling(ctx.duration)
        return n, f"Up to {n} for a {ctx.duration / 60:.0f}-minute video ({prof.label}); the score cut-off can keep fewer."
    if key == "length":
        if prof is None:
            return None, "Decided per video from its type."
        lo, hi = prof.length_for(ctx.duration, None)
        return {"min_s": lo, "max_s": hi}, f"Usual length for {prof.label}."
    if key == "cutoff":
        from . import moment_rank
        return moment_rank.THRESHOLD_PERCENTILE, "Keeps roughly the top 70 percent of the moments the engine rated."
    if key in ("tighten", "zoom", "captions"):
        flag = {"tighten": "tighten", "zoom": "zooms", "captions": "karaoke"}[key]
        on = bool(tpl.get(flag, True))
        if key == "zoom" and prof is not None and prof.crop == "facecam_over_game":
            return False, "Gaming layouts never zoom (the game half stays still)."
        if key == "captions":
            return True, "Captions are on for every clip unless you turn them off."
        return on, "The account's Look turns it " + ("on." if on else "off.")
    if key == "camera":
        crop = prof.crop if prof else None
        return (crop if crop in CAMERA else None), (f"The video type ({prof.label}) frames this way." if prof else "Decided per video from its type.")
    if key == "layout":
        used = meta.get("layout_used")
        return used, ("This clip was made with this layout." if used else "Chosen when the clip is made, from what the footage shows.")
    if key == "music":
        decided = meta.get("music")
        if isinstance(decided, dict):
            if decided.get("track_id"):
                return True, "A bed was chosen for this clip: " + str(decided.get("reason") or "it suits the mood") + "."
            return False, "No bed: " + str(decided.get("skipped") or "no usable track") + "."
        return None, "Decided per clip when it is made (the video type, the mood, how much of it is speech)."
    if key == "hook":
        return True, "Every clip opens on its best hook."
    if key == "hook_style":
        return "top", "At the top of the picture, the usual place."
    if key == "caption_style":
        from .adapters import caption_render
        chosen = caption_render.resolve(tpl.get("caption_style"), ctx.niche, (ctx.source or {}).get("language") or "en")
        return chosen, "Picked from the video type" + (f" ({ctx.niche})." if ctx.niche else ".")
    if key == "brand":
        if ctx.campaign is None:
            return None, "Uses whatever the campaign has attached."
        n = conn.execute("select count(*) as n from brand_assets where campaign_id = %s", (ctx.campaign["id"],)).fetchone()["n"]
        return n > 0, ("The campaign has brand assets attached." if n else "The campaign has no brand assets attached.")
    return None, ""


# ------------------------------------------------------------------ the resolver

def _row(spec: Spec, **fields) -> dict:
    row = {"key": spec.key, "group": spec.group, "label": spec.label, "kind": spec.kind, "help": spec.brief}
    if spec.kind == "choice":
        row["choices"] = list(_choices(spec))
    row.update(fields)
    return row


def resolve(conn, ctx: Context, records: dict[str, dict | None] | None = None) -> list[dict]:
    """Every decision's effective row for this context. `records` is the stored level per name (loaded from the context when None)."""
    if records is None:
        records = load_records(conn, ctx)
    rules = campaign_rules(conn, ctx.campaign, ctx.version)
    levels = _active_levels(records)
    rows = []
    for spec in SPECS:
        rule = rules.get(spec.key)
        if rule and rule["locked"]:
            rows.append(_row(spec, value=rule["value"], mode=rule["mode"], reason=rule["reason"], source="campaign_rule", locked=True))
            continue
        chosen = next(((lvl, _entries(rec)[spec.key]) for lvl, rec in levels if spec.key in _entries(rec)), None)
        if chosen is None and spec.key in ("layout", "hook_style") and ctx.clip is not None:    # the clip editor's own pick predates Recipes
            legacy = ctx.meta.get("layout") if spec.key == "layout" else ctx.meta.get("hook_position")
            if legacy in _choices(spec):
                chosen = ("clip", {"mode": "value", "value": legacy})
        if chosen is not None:
            level, entry = chosen
            mode = entry["mode"]
            value = entry["value"] if mode == "value" else (mode == "on")
            reason = {"clip": "You set it for this clip.", "project": "You set it for this video.", "account": "Your default for this account."}[level]
            source, locked = level, False
            if spec.key == "length" and rule:
                value, clamped = _clamp_range(value, rule["limits"])
                if clamped:
                    source, reason = "campaign_rule", rule["reason"] + " Your range was narrowed to fit."
            row = _row(spec, value=value, mode=mode, reason=reason, source=source, locked=locked)
        else:
            value, reason = _auto(conn, spec, ctx)
            source = "system"
            if spec.key == "length" and rule:
                if value is not None:
                    value, _ = _clamp_range(value, rule["limits"])
                else:
                    value = dict(rule["limits"])
                source, reason = "campaign_rule", rule["reason"]
            row = _row(spec, value=value, mode="auto" if source == "system" else "value", reason=reason, source=source, locked=False)
        if rule and rule.get("limits"):
            row["limits"] = rule["limits"]
        rows.append(row)
    return rows


def load_records(conn, ctx: Context) -> dict[str, dict | None]:
    return {"clip": _load(conn, "clip", (ctx.clip or {}).get("id")), "project": _load(conn, "project", (ctx.source or {}).get("id")),
            "account": _load(conn, "account", ctx.account_id)}


def effective(conn, ctx: Context) -> dict:
    records = load_records(conn, ctx)
    levels = _active_levels(records)
    nearest = next((lvl for lvl in LEVELS if records.get(lvl) is not None), None)
    return {"auto": bool(nearest and records[nearest]["auto"]), "levels": {lvl: (None if rec is None else {"auto": rec["auto"], "settings": rec["settings"]})
                                                                              for lvl, rec in records.items()},
            "counted": [lvl for lvl, _ in levels], "rows": resolve(conn, ctx, records)}


def by_key(rows: list[dict]) -> dict[str, dict]:
    return {r["key"]: r for r in rows}


# ------------------------------------------------------------------ what the pipeline reads

def profile_for_source(conn, source: dict, campaign: dict, version: dict | None, account_id=None) -> tuple[profiles.Profile, dict, list[dict]]:
    """(the profile the moment engine runs with, why it was chosen, the resolved rows). The recipe's count, length and cut-off ride on
    the profile (`fixed_clips`, `length_min_s`/`length_max_s`, `cutoff_pct`); the engine reads them where it already read the profile's."""
    ctx = build_context(conn, source=source, campaign=campaign, version=version, account_id=account_id)
    rows = by_key(resolve(conn, ctx))
    prof = ctx.profile
    changes: dict = {}
    if rows["clips"]["mode"] != "auto" and rows["clips"]["value"]:
        changes["fixed_clips"] = int(rows["clips"]["value"])
    if rows["length"]["mode"] != "auto" and rows["length"]["value"]:
        changes.update(length_min_s=float(rows["length"]["value"]["min_s"]), length_max_s=float(rows["length"]["value"]["max_s"]))
    if rows["cutoff"]["mode"] != "auto":
        changes["cutoff_pct"] = int(rows["cutoff"]["value"])
    return (dataclasses.replace(prof, **changes) if changes else prof), ctx.why_profile or {}, list(rows.values())


def template_spec(spec: dict, rows: dict[str, dict]) -> dict:
    """The account template with the owner's explicit choices laid over it. Auto leaves the template as it is."""
    out = dict(spec)
    for key, flag in (("tighten", "tighten"), ("zoom", "zooms")):
        if rows[key]["mode"] != "auto":
            out[flag] = bool(rows[key]["value"])
    if rows["caption_style"]["mode"] != "auto":
        out["caption_style"] = rows["caption_style"]["value"]
    return out


def summary(rows: dict[str, dict]) -> dict:
    """What ran, small enough to keep in `clips.render_meta.recipe` (the review screen shows it as 'why')."""
    return {k: {"value": r["value"], "mode": r["mode"], "source": r["source"]} for k, r in rows.items()}


# ------------------------------------------------------------------ the owner's side: read and write a level

def _owned(conn, level: str, ref_id) -> dict:
    """The thing this level hangs on, refused when it does not exist (row-level security hides other owners' rows)."""
    table, name = {"account": ("accounts", "account"), "project": ("source_assets", "video"), "clip": ("clips", "clip")}[level]
    row = conn.execute(f"select * from {table} where id = %s", (ref_id,)).fetchone()
    if row is None:
        raise AppError(f"That {name} does not exist.", f"no_{level}")
    return row


def context_for(conn, level: str, ref_id, campaign_id=None) -> Context:
    """The context of a level. For an account, `campaign_id` shows that campaign's locks too (the New project sheet, before a video exists)."""
    row = _owned(conn, level, ref_id)
    if level == "clip":
        return build_context(conn, clip=row)
    if level == "project":
        return build_context(conn, source=row, account_id=_likely_account(conn, row))
    campaign = conn.execute("select * from campaigns where id = %s", (campaign_id,)).fetchone() if campaign_id else None
    return build_context(conn, account_id=row["id"], campaign=campaign)


def _likely_account(conn, source: dict):
    """The account a clip of this video would go to (the one the pipeline would pick), so the account's default Recipe shows through."""
    from . import pipeline
    campaign = conn.execute("select * from campaigns where id = %s", (source["campaign_id"],)).fetchone()
    version = conn.execute("select rules_json from campaign_versions where id = %s", (campaign["approved_version_id"],)).fetchone() if campaign["approved_version_id"] else None
    niche = conn.execute("select name from categories where id = %s", (campaign["category_id"],)).fetchone()
    account = pipeline.pick_account(conn, source["owner_operator_id"], ((version or {}).get("rules_json") or {}).get("platforms_allowed") or [], niche["name"] if niche else None)
    return account["id"] if account else None


def get_level(conn, level: str, ref_id) -> dict:
    _owned(conn, level, ref_id)
    record = _load(conn, level, ref_id)
    return {"level": level, "ref_id": str(ref_id), "exists": record is not None,
            "auto": True if record is None else record["auto"], "settings": {} if record is None else record["settings"]}


def put_level(conn, actor, level: str, ref_id, body: dict) -> dict:
    """Save one level: {"auto": bool, "settings": {key: {"mode", "value"} | "auto"}} or {"preset": "Podcast"} to copy a preset. The
    whole level is replaced, so a key left out goes back to Auto. A choice that fights a campaign lock is refused."""
    ctx = context_for(conn, level, ref_id)
    if body.get("preset"):
        preset = get_preset(conn, actor, str(body["preset"]))
        incoming, auto = dict(preset["settings"]), False
    else:
        incoming, auto = body.get("settings") or {}, bool(body.get("auto", False))
    if not isinstance(incoming, dict):
        raise _bad("settings must be an object keyed by decision.")
    rules = campaign_rules(conn, ctx.campaign, ctx.version) if level != "account" else {}
    settings: dict = {}
    for key, entry in incoming.items():
        cleaned = clean_entry(key, entry)
        if cleaned is not None:
            check_against_rules(conn, key, cleaned, rules)
            settings[key] = cleaned
    owner = (ctx.clip or ctx.source or {}).get("owner_operator_id") or conn.execute("select owner_operator_id from accounts where id = %s", (ref_id,)).fetchone()["owner_operator_id"]
    conn.execute(
        """insert into recipes (level, ref_id, owner_operator_id, auto, settings) values (%s, %s, %s, %s, %s)
           on conflict (level, ref_id) where level <> 'preset' do update set auto = excluded.auto, settings = excluded.settings""",
        (level, ref_id, owner, auto, Jsonb(settings)))
    from .core import audit
    audit(conn, "recipe.saved", "recipes", str(ref_id), {"level": level, "auto": auto, "keys": sorted(settings)})
    return get_level(conn, level, ref_id)


def clear_level(conn, actor, level: str, ref_id) -> dict:
    """Remove the level's row: it inherits again (different from `auto`, which makes the system choose)."""
    _owned(conn, level, ref_id)
    conn.execute("delete from recipes where level = %s and ref_id = %s", (level, ref_id))
    return get_level(conn, level, ref_id)


# ------------------------------------------------------------------ presets (Podcast, Stream, Gaming, Mine)

def presets(conn, actor) -> list[dict]:
    """The built-in presets and the owner's own; "Mine" always exists (empty until the owner saves into it)."""
    rows = conn.execute("""select name, settings, owner_operator_id is null as builtin from recipes
                           where level = 'preset' and (owner_operator_id is null or owner_operator_id = %s) order by builtin desc, name""",
                        (actor.operator_id,)).fetchall()
    out = [{"name": r["name"], "builtin": r["builtin"], "settings": r["settings"]} for r in rows]
    if not any(p["name"].lower() == "mine" for p in out):
        out.append({"name": "Mine", "builtin": False, "settings": {}})
    return out


def get_preset(conn, actor, name: str) -> dict:
    found = next((p for p in presets(conn, actor) if p["name"].lower() == name.lower()), None)
    if found is None:
        raise AppError(f"There is no preset called {name}.", "no_preset")
    return found


def put_mine(conn, actor, body: dict) -> dict:
    """Save the owner's own preset ("Mine"). The built-in ones stay as they are."""
    incoming = body.get("settings") or {}
    if not isinstance(incoming, dict):
        raise _bad("settings must be an object keyed by decision.")
    settings = {k: c for k, e in incoming.items() if (c := clean_entry(k, e)) is not None}
    conn.execute(
        """insert into recipes (level, name, owner_operator_id, auto, settings) values ('preset', 'Mine', %s, false, %s)
           on conflict (coalesce(owner_operator_id, '00000000-0000-0000-0000-000000000000'::uuid), lower(name)) where level = 'preset'
           do update set settings = excluded.settings""", (actor.operator_id, Jsonb(settings)))
    return get_preset(conn, actor, "Mine")


# ------------------------------------------------------------------ filtered clips

def filtered(conn, source_id) -> list[dict]:
    """The moments set aside for one video, each with its one-line reason. `layer`: 1 a hard rule (cannot be brought back without
    the campaign's say-so being checked at render), 2 the score cut-off, 3 the cap on the number of clips. Bring one back with
    POST /api/candidates/{id}/rescue."""
    rows = conn.execute(
        """select id, start_s, end_s, score, filtered_reason as reason, filtered_layer as layer, engine, origin
           from candidates where source_id = %s and status = 'filtered' order by filtered_layer, score desc nulls last""", (source_id,)).fetchall()
    return [{**r, "start_s": float(r["start_s"]), "end_s": float(r["end_s"]), "score": None if r["score"] is None else float(r["score"]),
             "id": str(r["id"]), "hard_rule": r["layer"] == 1, "can_bring_back": r["layer"] != 1} for r in rows]
