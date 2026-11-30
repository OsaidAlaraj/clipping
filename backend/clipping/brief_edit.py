"""Editing one field of a read brief, before or after the campaign exists (P37, P42).

Rules: a field is never saved blank (it is a value, "not stated" or "does not apply"); Ignore keeps a rule visible but unused;
Does not apply says the rule has no meaning here; Delete removes a wrong item. None of these turns a ban into permission: a
prohibition stays enforced unless the owner says "allow anyway", which is recorded. Every change records who and when."""
from __future__ import annotations

import datetime as dt
from typing import Any

from . import brief_spec
from .core import AppError

ACTIONS = ("set", "not_stated", "not_applicable", "ignore", "delete", "restore", "allow_anyway")


def _find(spec: dict, item_id: str | None, key: str | None) -> dict:
    for i in spec["items"]:
        if (item_id and i["id"] == item_id) or (not item_id and key and i["key"] == key):
            return i
    raise AppError("That field is not in this brief.", "no_such_field")


def _same_kind(old: Any, text: Any) -> Any:
    """Owner text in the type the field already has (numbers stay numbers, lists stay lists)."""
    if isinstance(text, str):
        t = text.strip()
        if not t:
            return None
        if isinstance(old, bool):
            return t.lower() in ("true", "yes", "1")
        if isinstance(old, (int, float)):
            try:
                return float(t.replace(",", "")) if "." in t else int(t.replace(",", ""))
            except ValueError:
                raise AppError("That field takes a number.", "bad_value")
        if isinstance(old, list):
            return [x for x in (p.strip() for p in t.split(",")) if x]
    return text


def apply_edit(spec: dict, action: str, *, item_id: str | None = None, key: str | None = None, value: Any = None,
               by: str = "owner", now: dt.datetime | None = None) -> dict:
    """The spec after one change. Pure; raises AppError with a plain sentence when the change is not allowed."""
    if action not in ACTIONS:
        raise AppError("Unknown change.", "bad_action")
    spec = brief_spec.validate_spec(spec)
    item = _find(spec, item_id, key)
    when = (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")
    before = {"value": item.get("value"), "status": item["status"], "ignored": bool(item.get("ignored")), "dismissed": bool(item.get("dismissed"))}
    ban = item["key"] in brief_spec.PROHIBITIONS or (item["key"] == "assets.logo" and (item.get("value") or {}).get("requirement") == "forbidden") \
        or (item["key"] == "captions.disclosure_policy" and item.get("value") == "forbidden")
    if action == "set":
        new = _same_kind(item.get("value"), value)
        if brief_spec.is_blank(new):
            raise AppError("A field cannot be saved blank. Give it a value, or choose Not stated or Does not apply.", "blank_value")
        item.update(value=new, status="stated", origin="owner")
        for f in ("ignored", "dismissed"):
            item.pop(f, None)
        item.pop("alternatives", None)
    elif action == "not_stated":
        item.update(value=None, status="unclear", source_quote=None, confidence=0.0, origin="owner")
        item.pop("alternatives", None)
    elif action in ("not_applicable", "ignore", "delete"):
        if ban and not item.get("allowed_by_owner"):
            raise AppError("This is a ban in the brief. Removing it does not allow it: the ban stays enforced. "
                           "Choose Allow anyway if you really want it allowed.", "ban_stays")
        if action == "not_applicable":
            item.update(status="not_applicable", value=None, origin="owner")
        elif action == "ignore":
            item["ignored"] = True
        else:
            item["dismissed"] = True
    elif action == "restore":
        item.pop("ignored", None)
        item.pop("dismissed", None)
        item.pop("allowed_by_owner", None)
        if item["status"] == "not_applicable":
            item["status"] = "unclear"
    elif action == "allow_anyway":
        if not ban:
            raise AppError("Only a ban can be allowed anyway.", "not_a_ban")
        item["allowed_by_owner"] = True
    item["changed_by"], item["changed_at"] = by, when
    spec["history"] = [*spec.get("history", []), {"at": when, "by": by, "key": item["key"], "id": item["id"], "action": action,
                                                  "before": before, "after": {"value": item.get("value"), "status": item["status"]}}][-500:]
    spec["blocking"] = brief_spec.blocking_keys(spec)
    spec["notices"] = brief_spec.notices(spec)
    return spec


def payout_columns(spec: dict) -> dict:
    """The payout numbers the spec states now, for the columns and rules the rest of the system reads. Absent means leave as is."""
    first = brief_spec.first_value
    out = {}
    for field, key in (("rate_per_1k", "payout.rate_per_1k"), ("max_payout_per_clip", "payout.max_per_clip"), ("budget_total", "payout.budget_total"),
                       ("min_views_to_qualify", "payout.min_qualifying_views"), ("model", "payout.model"), ("min_payout", "payout.min_payout"),
                       ("budget_used", "payout.budget_used"), ("budget_remaining", "payout.budget_remaining")):
        value = first(spec, key)
        if value is not None:
            out[field] = value
    return out
