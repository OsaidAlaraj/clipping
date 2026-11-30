"""The reference materials a brief links to, sorted by what they are: footage to clip, the reference zip, example clips.

Owner rules (2026-11-30): the brief's footage links are public; adding and starting the campaign is the approval to fetch them; the
example clips are style references and never footage; nothing outside the brief's own links is fetched by itself.
Input is the brief spec (`rules_json["spec"]`): its `links` (address, visible text, kind) and the `sources.whitelist` items."""
from __future__ import annotations

import re
from urllib.parse import urlparse

from . import brief_spec, brief_wiring

FOOTAGE, ZIP, EXAMPLE = "footage", "zip", "example"
VIDEO_HOSTS = ("drive.google.com", "dropbox.com", "youtube.com", "youtu.be")
EXAMPLE_HOSTS = ("vimeo.com",)


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def _is_host(host: str, names: tuple[str, ...]) -> bool:
    return any(host == n or host.endswith("." + n) for n in names)


def kind_of(url: str, text: str = "") -> str | None:
    """footage, zip, example, or None (an image, an icon, a profile, a page: not a reference to fetch)."""
    parsed = urlparse(url)
    host, path, label = _host(url), parsed.path.lower(), (text or "").lower()
    if parsed.scheme not in ("http", "https") or not host:
        return None
    if re.search(r"\.(png|jpe?g|gif|svg|webp|ico|css|js)$", path):
        return None
    if path.endswith(".zip") or re.search(r"\bzip\b", label):
        return ZIP
    if _is_host(host, EXAMPLE_HOSTS) or re.search(r"\bexample\b", label):
        return EXAMPLE
    if _is_host(host, ("drive.google.com", "docs.google.com")):
        return FOOTAGE if "/file/d/" in path or path.startswith("/uc") or "/open" in path else None   # a folder or a doc is not a file
    if _is_host(host, VIDEO_HOSTS) and (re.search(r"footage|source|video file|clip", label) or "/watch" in path or host == "youtu.be"):
        return FOOTAGE
    if path.endswith((".mp4", ".mov", ".m4v", ".mkv", ".webm")):
        return FOOTAGE
    return None


def references(rules: dict | None) -> dict[str, list[dict]]:
    """{'footage': [...], 'zip': [...], 'example': [...]}: each {url, title}, each address once, in the order the brief gives them."""
    spec = ((rules or {}).get("spec")) or {}
    out: dict[str, list[dict]] = {FOOTAGE: [], ZIP: [], EXAMPLE: []}
    seen: set[str] = set()

    def add(kind: str | None, url: str, title: str) -> None:
        if kind and url not in seen:
            seen.add(url)
            out[kind].append({"url": url, "title": title})

    for link in spec.get("links") or []:
        if isinstance(link, dict) and link.get("url"):
            add(kind_of(link["url"], link.get("text") or ""), link["url"], link.get("text") or "")
    for entry in brief_spec.values(spec, "sources.whitelist"):   # a source the brief names is footage unless it is clearly something else
        if isinstance(entry, dict) and entry.get("url"):
            kind = kind_of(entry["url"], entry.get("title") or "")
            add(kind if kind in (ZIP, EXAMPLE) else FOOTAGE, entry["url"], entry.get("title") or "")
    return out


def is_footage_of_brief(rules: dict | None, url: str) -> bool:
    """True when this address is one of the brief's own footage links (so adding it needs no permission text)."""
    mine = brief_wiring._norm_url(url)
    return any(brief_wiring._norm_url(f["url"]) == mine for f in references(rules)[FOOTAGE])
