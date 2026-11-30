"""After the owner starts a campaign: fetch what the brief itself links (spine step 2). Footage becomes fetch jobs; the reference zip is
opened and its logo attached as a brand asset; example clips are kept as style references (never footage, never reposted).
Manual upload stays as the fallback and nothing here blocks the campaign: problems are alerts."""
from __future__ import annotations

import logging
import shutil
import uuid
from decimal import Decimal
from pathlib import Path

from psycopg.types.json import Jsonb

from . import brand_assets, brief_refs, brief_spec, config, ref_zip, sources
from .alerts import raise_alert
from .core import AppError, audit, enqueue

log = logging.getLogger(__name__)
JOB = "fetch_reference"
ALERT = "reference_logo"


def start(conn, campaign: dict, rules: dict | None) -> dict:
    """Queue the fetches for the brief's own links. Returns how many of each were queued."""
    refs = brief_refs.references(rules)
    spec = (rules or {}).get("spec") or {}
    language = brief_spec.first_value(spec, "audience.language")
    language = language if language in ("en", "ar") else "en"   # the clip language is checked against the audio after the fetch
    owner, version_id = campaign["owner_operator_id"], campaign.get("approved_version_id") or campaign.get("current_version_id")
    queued = {"footage": 0, "zip": 0, "example": 0}
    for ref in refs[brief_refs.FOOTAGE]:
        kind = sources.link_kind(ref["url"])
        if enqueue(conn, "fetch_source", {"campaign_id": str(campaign["id"]), "url": ref["url"], "language": language,
                                          "permission_ref": sources.CAMPAIGN_PERMISSION, "kind": kind}, owner, campaign_version_id=version_id):
            queued["footage"] += 1
    for kind in (brief_refs.ZIP, brief_refs.EXAMPLE):
        for ref in refs[kind]:
            payload = {"campaign_id": str(campaign["id"]), "url": ref["url"], "title": ref["title"], "kind": kind}
            if enqueue(conn, JOB, payload, owner, campaign_version_id=version_id):
                queued[kind] += 1
    if any(queued.values()):
        audit(conn, "campaign.references_queued", "campaigns", campaign["id"], queued)
    return queued


def stage_fetch_reference(conn, job: dict) -> Decimal:
    payload = job["payload"]
    if payload["kind"] == brief_refs.EXAMPLE:
        keep_example(conn, job["owner_operator_id"], payload)
    else:
        take_zip(conn, job["owner_operator_id"], payload)
    return Decimal("0")


def keep_example(conn, owner_id, payload: dict) -> None:
    """An example clip is a style reference: its link and title are stored. Nothing is downloaded (the brief forbids reposting them)."""
    sources.check_public_https(payload["url"])
    conn.execute("insert into style_references (campaign_id, url, title, owner_operator_id) values (%s, %s, %s, %s) on conflict do nothing",
                 (payload["campaign_id"], payload["url"], (payload.get("title") or "")[:200], owner_id))


def take_zip(conn, owner_id, payload: dict) -> list[dict]:
    campaign_id, folder = payload["campaign_id"], config.data_dir() / "incoming" / f"ref-{uuid.uuid4()}"
    try:
        zip_path = sources.download_to(payload["url"], folder / "ref.zip")
        files = ref_zip.extract(zip_path, folder / "out")
        groups = ref_zip.logo_groups(files)
        if not groups:
            _warn(conn, owner_id, campaign_id, "The campaign's reference zip has no logo image I could find. Upload the logo yourself.")
            return []
        added = [attach_logo(conn, campaign_id, groups[0], owner_id)]
        if len(groups) > 1:
            names = ", ".join(g[0].name for g in groups[1:4])
            _warn(conn, owner_id, campaign_id, f"The reference zip has more than one logo. I attached '{groups[0][0].name}'; the others are "
                                                f"not attached: {names}. Change it on the campaign page if I chose wrong.")
        return added
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _warn(conn, owner_id, campaign_id, message: str) -> None:
    raise_alert(conn, owner_id, ALERT, "warn", "campaigns", campaign_id, message)


def attach_logo(conn, campaign_id, variants: list[Path], owner_id=None) -> dict:
    """ONE brand asset for a logo that comes in several versions (black and white): the light version is the file used now, every version
    is listed with its tone so a later render step can choose by the brightness behind the logo."""
    toned = sorted(((ref_zip.tone(p), p) for p in variants), key=lambda t: t[0] != "light")   # light first: it reads on most video
    primary = toned[0][1]
    tmp = primary.with_name(f"asset-{uuid.uuid4()}{primary.suffix}")
    shutil.copy(primary, tmp)   # add_from_upload removes the file it is given
    row = brand_assets.add_from_upload(conn, None, campaign_id, tmp, primary.name, "logo", primary.stem[:60], True, owner_id)
    entries = [{"file_key": row["file_key"], "filename": primary.name, "tone": toned[0][0], "primary": True}]
    for tone, path in toned[1:]:
        key = f"brand-assets/{campaign_id}/{uuid.uuid4()}{path.suffix.lower()}"
        brand_assets._storage().put(key, str(path))
        entries.append({"file_key": key, "filename": path.name, "tone": tone, "primary": False})
    conn.execute("update brand_assets set variants = %s, origin = 'reference_zip' where id = %s", (Jsonb(entries), row["id"]))
    audit(conn, "brand_asset.variants", "brand_assets", row["id"], {"tones": [e["tone"] for e in entries]})
    return {**row, "variants": entries}
