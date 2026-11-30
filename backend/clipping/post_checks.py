"""The checks the system does by itself before a clip goes out (replaces the manual publish checklist on the swipe path).

Only what FAILED is ever returned, each with one plain sentence; a passing check is silent. Two kinds:
- `blocking`: posting cannot be right (not your active account, the file is not the version you accepted, the brief changed since
  you accepted). The swipe is refused with these sentences.
- `alert`: a rule problem (the caption cannot carry what the brief requires, the posting window, a daily cap, compliance says
  "review"). Never a lock: the post goes ahead, the alert says what happened and what the choices are.
The caption is built here too: the brief's required disclosure, mentions and hashtags are added when the stored caption lacks them
and no hashtag is ever invented. Pure helpers first, database readers after."""
from __future__ import annotations

import datetime as dt
import re

from . import brief_wiring, campaigns, packaging
from .adapters.buffer_publishing import CAPTION_MAX
from .adapters.oauth import PLATFORM_LABEL
from .core import AppError

BLOCKING, ALERT = "blocking", "alert"


class ChecksFailed(AppError):
    """A swipe or confirm refused because a blocking check failed. `extra['checks']` lists them for the screen."""

    def __init__(self, checks: list[dict]):
        super().__init__(" ".join(c["sentence"] for c in checks), "checks_failed")
        self.extra = {"checks": checks}


def check(id_: str, kind: str, sentence: str, **more) -> dict:
    return {"id": id_, "kind": kind, "sentence": sentence, **more}


# ------------------------------------------------------------------ the brief's requirements (pure)

def needs_preapproval(rules: dict | None) -> bool:
    """The campaign says drafts must be approved before anything is posted (spine P36)."""
    from . import brief_spec

    return bool(brief_spec.first_value(brief_wiring.spec_of(rules), "submission.drafts_preapproval"))


def disclosure_required(rules: dict | None) -> bool:
    return bool(((rules or {}).get("disclosure") or {}).get("required_by_brief"))


def _has(text: str, token: str) -> bool:
    return re.search(r"(?<![\w])" + re.escape(token) + r"(?![\w])", text, re.IGNORECASE) is not None


def complete_caption(caption: str, rules: dict | None, disclosure: str | None) -> tuple[str, list[str]]:
    """The caption as it will be sent: the required disclosure first (when the brief requires one), then what the brief requires and
    the caption lacks (mentions, then hashtags) at the end. Nothing else is added. Returns (text, what was added)."""
    text, added = (caption or "").strip(), []
    if disclosure_required(rules) and disclosure and not text.lower().startswith(disclosure.lower()):
        text = f"{disclosure} " + re.sub(re.escape(disclosure), "", text, count=1, flags=re.IGNORECASE).strip()
        added.append(disclosure)
    tags, mentions = packaging._required_tokens(rules or {})
    for token in [m for m in mentions if not _has(text, m)] + [t for t in tags if not _has(text, t)]:
        if disclosure and token.lower() == disclosure.lower():
            continue
        text = f"{text} {token}".strip()
        added.append(token)
    return text.strip(), added


# ------------------------------------------------------------------ the caption of one clip on one platform

def disclosure_text(conn, campaign: dict, language: str) -> str | None:
    from . import pipeline

    row = pipeline.disclosure_template(conn, campaign["category_id"], language)
    return (row or {}).get("caption_text")


def caption_for_platform(conn, clip: dict, campaign: dict, rules: dict, platform: str) -> dict:
    """The full caption for this platform, complete and editable: {text, added, editable, limit, issues}."""
    base = packaging.caption_for(clip, platform)
    disclosure = disclosure_text(conn, campaign, clip["language"]) if disclosure_required(rules) else None
    text, added = complete_caption(base, rules, disclosure)
    issues = []
    if disclosure_required(rules) and not disclosure:
        issues.append(check("disclosure_missing", ALERT, f"The brief requires a disclosure but there is no disclosure text for language {clip['language']}. Add it to the caption by hand."))
    limit = CAPTION_MAX.get(platform)
    if limit and len(text) > limit:
        issues.append(check("caption_too_long", ALERT, f"The caption is {len(text)} characters and {PLATFORM_LABEL[platform]} allows {limit}. Shorten it."))
    return {"text": text, "stored": base, "added": added, "editable": True, "limit": limit, "length": len(text), "issues": issues}


def set_caption(conn, actor, clip_id, text: str) -> dict:
    """The owner's own caption for the clip (all platforms), saved in place: the video is not touched, so the accepted file stays."""
    from . import review

    if not isinstance(text, str) or not text.strip():
        raise AppError("The caption cannot be empty.", "caption_empty")
    clip = review.get_clip(conn, clip_id)
    if clip["status"] in ("posted", "archived", "rejected"):
        raise AppError("This clip can no longer be edited.", "bad_status")
    meta = dict(clip["render_meta"] or {}, caption_edited=True)
    from psycopg.types.json import Jsonb

    conn.execute("update clips set caption_text = %s, render_meta = %s where id = %s", (text.strip(), Jsonb(meta), clip["id"]))
    return {"text": text.strip()}


# ------------------------------------------------------------------ what the system checks

def brief_current(conn, actor, campaign: dict, clip: dict, state: dict, recheck: bool = True) -> dict | None:
    """The brief has not changed since you accepted this clip. When the brief has a source we can read, the system re-reads it itself;
    when it has none, the approved version is all there is to compare and the check passes on that."""
    if state["campaign_needs_reapproval"]:
        return check("brief_changed", BLOCKING, "The campaign's brief changed after you accepted this clip. Approve the campaign again, then post.")
    if not recheck or state["server"]["brief_rechecked"]["ok"]:
        return None
    try:
        result = campaigns.recheck_brief(conn, actor, campaign["id"], None, False)
    except AppError:
        return None          # no readable source: nothing to compare against
    except Exception:        # noqa: BLE001  the network being down must not stop a post
        return None
    if result.get("changed"):
        return check("brief_changed", BLOCKING, "The campaign's brief changed since you approved it. Approve the new version, then post.")
    return None


def failed_checks(conn, actor, state: dict, campaign: dict, rules: dict, recheck: bool = True) -> list[dict]:
    """Only the checks that failed, for the clip and platform in `state` (the result of `publish.checklist`). `recheck=False` never
    re-reads the brief (a screen that only looks must not write)."""
    clip, platform, account = state["clip"], state["platform"], state["account"]
    label = PLATFORM_LABEL[platform]
    failed: list[dict] = []
    if not state["platform_allowed"]:
        failed.append(check("platform_not_allowed", BLOCKING, f"This campaign does not allow {label} posts."))
    elif not state["server"]["account_owned_and_allowed"]["ok"]:
        who = f"@{account['handle']} is not" if account else "You have no"
        failed.append(check("account", BLOCKING, f"{who} an active {label} account of yours."))
    if not state["server"]["file_hash_matches_approved"]["ok"]:
        failed.append(check("file_changed", BLOCKING, "The video file is not the version you accepted. Accept the clip again."))
    if (brief := brief_current(conn, actor, campaign, clip, state, recheck)):
        failed.append(brief)
    failed.extend(caption_for_platform(conn, clip, campaign, rules, platform)["issues"])
    return failed


def timing_alerts(conn, state: dict, now: dt.datetime, window: dict, slot: dt.datetime | None, applied: str) -> list[dict]:
    """Posting window and daily caps as alerts with a choice. `applied` is what the swipe did ('window' or 'now')."""
    out = []
    account = state["account"]
    handle = f"@{account['handle']}" if account else "this account"
    clock = now.strftime("%H:%M")
    if slot is not None and not (window["start"] <= clock <= window["end"] if window["start"] <= window["end"] else not (window["end"] < clock < window["start"])):
        later = slot.strftime("%H:%M" if slot.date() == now.date() else "%a %H:%M")
        sentence = (f"It is {clock}, outside {handle}'s posting window ({window['start']} to {window['end']}). "
                    + ("Posting now as you chose." if applied == "now" else f"It is scheduled for {later}, inside the window."))
        out.append(check("outside_window", ALERT, sentence, applied=applied,
                         choices=[{"id": "now", "label": "Post now"}, {"id": "window", "label": f"Schedule for {later}", "at": slot.isoformat()}]))
    for warning in state["warnings"]:
        if "posting window" not in warning:
            out.append(check("cap", ALERT, warning + " It will still post; undo it if you do not want that.", applied=applied, choices=[]))
    return out
