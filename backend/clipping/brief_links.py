"""The link layer of the brief extractor: classify every link, read only public pages, ask for a paste when a page needs a sign-in.

Rules: only https links to public hosts (`sources.check_public_https`, SSRF-safe, redirects checked by hand), depth 1 (a page's own
links are never followed), a size limit, no credentials, never a download from Drive or Frame.io (those are only classified).
Google Docs are read through `/mobilebasic`; a Notion public page is read when the server returns text, otherwise `needs_paste`."""
from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Callable
from urllib.parse import urljoin, urlparse

from .core import AppError

MAX_BYTES = 1_000_000
MAX_TEXT = 20_000
MIN_TEXT = 200          # a page with less readable text than this is a shell (JavaScript or a sign-in wall)
_MD_LINK = re.compile(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\((https?://[^)\s]+)\)")
_BARE = re.compile(r"https?://[^\s)\]>]+")
_SIGN_IN = re.compile(r"sign in|log in|login|request access|you need access|enable javascript|verify you are human", re.I)


_MD_IMAGE = re.compile(r"!\[[^\]]*\]\((?:<[^>]*>|[^)\s]*)\)")
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico", ".avif", ".bmp")
MENU_WORDS = ("home", "discover", "analytics", "submissions", "drafts", "earnings", "settings", "support", "account", "login", "signin", "signup")
_SECTION = re.compile(r"^(reference materials?|materials|resources|assets|downloads?|links|footage|attachments|brand assets|brief|"
                      r"content requirements|creator requirements|requirements|top clippers|about|rules|faq|examples?)$", re.I)
_REFERENCE_SECTION = re.compile(r"^(reference|materials|resources|assets|downloads?|links|footage|attachments|brand assets|examples?)", re.I)
_LINK_WORDS = re.compile(r"\b(logo|guidelines?|footage|source|download|assets?|folder|drive|dropbox|frame\.?io|example|sample|reference|zip|"
                         r"video file|raw|b-?roll|clips?|brief|notion|doc)\b", re.I)
_TRACKING = re.compile(r"^(utm_[a-z]+|fbclid|gclid|mc_eid|mc_cid|igshid|ref_src)$", re.I)


def clean_label(text: str) -> str:
    """The words of a link: images removed, spaces collapsed."""
    return re.sub(r"\s+", " ", _MD_IMAGE.sub("", text or "")).strip()


def clean_url(url: str) -> str:
    """Tracking parameters removed; the rest of the address is kept exactly (a share link's query is part of it)."""
    from urllib.parse import parse_qsl, urlencode, urlunparse

    try:
        u = urlparse((url or "").strip())
        if u.scheme not in ("http", "https"):
            return (url or "").strip()
        query = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True) if not _TRACKING.match(k)]
        return urlunparse(u._replace(query=urlencode(query, safe="/:,@")))
    except ValueError:
        return (url or "").strip()


def classify(url: str, text: str = "") -> str:
    """logo_asset_folder, guidelines_doc, example_clip, footage, reference_file, content_bank_video, campaign_page,
    submission_page, social_profile, image, navigation, other."""
    u = urlparse(url)
    host = (u.hostname or "").lower().removeprefix("www.")
    path = u.path.lower()
    label = f"{text} {path}".lower()
    if path.endswith(IMAGE_EXT) and not re.search(r"logo|brand|asset", label):
        return "image"
    if re.search(r"\b(example|sample|style reference|reference clip)\b", (text or "").lower()):
        return "example_clip"
    if path.endswith((".zip", ".rar", ".7z")):
        return "reference_file"
    if host in ("f.io", "frame.io") or host.endswith(".frame.io") or (host == "drive.google.com" and "/folders/" in path) or \
            host in ("dropbox.com", "mega.nz", "we.tl", "wetransfer.com"):
        return "logo_asset_folder" if "logo" in label or host in ("f.io", "frame.io") or "/folders/" in path else "other"
    if "guideline" in label or host in ("notion.so", "app.notion.com", "notion.site") or host.endswith(".notion.site") or \
            (host == "docs.google.com" and "/document/" in path):
        return "guidelines_doc"
    if host in ("youtu.be",) or (host.endswith("youtube.com") and (path.startswith(("/watch", "/shorts"))) or
                                  (host.endswith("instagram.com") and path.startswith(("/reel", "/p/", "/tv/"))) or
                                  (host.endswith("tiktok.com") and "/video/" in path)):
        return "content_bank_video"
    if re.search(r"\bfootage\b|\bsource (?:video|footage)\b|\bfull video\b", (text or "").lower()) or \
            (host == "drive.google.com" and "/file/d/" in path):
        return "footage"
    if host.endswith("clipster.com") or "contentrewards" in host.replace(".", "") or "/campaign" in path or "/discover" in path:
        segments = [x for x in path.split("/") if x]
        if segments[:1] == ["c"]:
            segments = segments[1:]
        if host.endswith("contentrewards.com") and (not segments or segments[0] in MENU_WORDS or len(segments) == 1 or u.fragment):
            return "navigation"   # the marketplace's own menu or a brand profile: not part of the brief
        return "submission_page" if "submit" in label else "campaign_page"
    if "submit" in label:
        return "submission_page"
    if host.endswith("instagram.com") or host.endswith("tiktok.com") or host.endswith("youtube.com") or host in ("x.com", "twitter.com"):
        return "social_profile"
    return "other"


def _section_of(line: str) -> str | None:
    """A block heading ("Reference materials", "Brief"...): a short line without links that names a block of the page."""
    words = re.sub(r"[#*_`>]+", "", _MD_IMAGE.sub("", line)).strip().rstrip(":").strip()
    return words.lower() if 0 < len(words) <= 40 and _SECTION.match(words) else None


def link_records(markdown: str) -> list[dict]:
    """Every link with its label (images removed) and the block of the page it sits in, in page order, once per address."""
    found: dict[str, dict] = {}
    section = None
    for raw_line in _MD_IMAGE.sub("", markdown or "").replace("\r", "").split("\n"):
        if "http" not in raw_line:
            heading = _section_of(raw_line)
            if heading:
                section = heading
            continue
        pairs = [(clean_label(t), u) for t, u in _MD_LINK.findall(raw_line)]
        pairs += [("", u) for u in _BARE.findall(_MD_LINK.sub("", raw_line))]
        for label, url in pairs:
            url = clean_url(url.rstrip(".,;:!?"))
            known = found.get(url)
            if known is None:
                found[url] = {"url": url, "text": label, "section": section}
            elif label and not known["text"]:
                known["text"] = label
    return list(found.values())


def links_in(markdown: str) -> list[tuple[str, str]]:
    return [(r["url"], r["text"]) for r in link_records(markdown)]


def keep(record: dict, kind: str) -> bool:
    """Is this link part of the brief? Reference-block links and logo/guideline/footage/example/file links are; images, icons, menu
    entries and social handles are not."""
    if kind in ("image", "navigation"):
        return False
    if kind in ("logo_asset_folder", "guidelines_doc", "footage", "example_clip", "reference_file", "content_bank_video", "submission_page"):
        return True
    if _REFERENCE_SECTION.match(record.get("section") or ""):
        return kind != "social_profile"
    if kind == "campaign_page":
        return True
    if kind == "social_profile":
        return False
    return True


READABLE = ("guidelines_doc", "campaign_page", "other")
NOTES = {
    "logo_asset_folder": "A shared folder: not downloaded. Add the logo file yourself.",
    "content_bank_video": "A source video: queued only when you add it as footage.",
    "footage": "The campaign's own footage. It is fetched after you start the campaign.",
    "example_clip": "A style example, not footage. Do not repost it.",
    "reference_file": "A file the brand hands out (logo, assets). It is opened after you start the campaign.",
    "social_profile": "A profile link: not opened.", "submission_page": "Where clips are submitted: not opened.",
}


def classify_all(markdown: str, records: list[dict] | None = None) -> list[dict]:
    """The brief's links: label, real address, block, kind. Images, icons, menus and handles are left out."""
    out = []
    for record in records if records is not None else link_records(markdown):
        kind = classify(record["url"], record["text"])
        if not keep(record, kind):
            continue
        status, note = ("pending", "") if kind in READABLE else ("classified_only", NOTES.get(kind, ""))
        out.append({"url": record["url"], "text": record["text"], "kind": kind, "section": record.get("section"),
                    "fetch": {"status": status, "note": note}})
    return out


def merge_page_links(text: str, links) -> str:
    """The clipper sends the page's visible text and, apart from it, the links as {label, href, section}. Copying text loses every
    address, so each label found in the text becomes `[label](href)`; the rest are listed under "Links on the page"."""
    body, extra = text or "", []
    for entry in links if isinstance(links, list) else []:
        if not isinstance(entry, dict):
            continue
        href = clean_url(str(entry.get("href") or entry.get("url") or ""))
        label = clean_label(str(entry.get("label") or entry.get("text") or ""))
        section = str(entry.get("section") or "").strip().lower() or None
        if urlparse(href).scheme not in ("http", "https") or not urlparse(href).hostname:
            continue
        record = {"url": href, "text": label, "section": section}
        if not keep(record, classify(href, label)) or f"]({href})" in body:
            continue
        pattern = re.compile(r"(?m)^([ \t]*(?:[*\-•]\s+)?)" + re.escape(label) + r"[ \t]*$") if label else None
        if pattern and pattern.search(body):
            body = pattern.sub(lambda m: f"{m.group(1)}[{label}]({href})", body, count=1)
        else:
            extra.append(f"[{label}]({href})" if label else href)
    if extra:
        body = body.rstrip() + "\n\nReference materials\n" + "\n".join(extra)
    return body


def readable_url(url: str) -> str:
    """The address that returns text: a Google Doc through /mobilebasic."""
    u = urlparse(url)
    m = re.match(r"(/document/(?:u/\d+/)?d/[\w-]+)(?:/.*)?$", u.path)
    if (u.hostname or "").lower() == "docs.google.com" and m:
        return f"https://docs.google.com{m.group(1)}/mobilebasic"
    return url


class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "head", "template", "iframe"}
    BLOCK = {"p", "div", "li", "br", "h1", "h2", "h3", "h4", "tr", "section", "article", "ul", "ol"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")
        if tag == "li":
            self.parts.append("* ")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def html_to_text(html: str) -> str:
    parser = _Text()
    parser.feed(html or "")
    text = "".join(parser.parts).replace("\xa0", " ")
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", text)).strip()


def fetch_public(url: str) -> tuple[int, str, str]:
    """(status, content_type, body text) for one public https page. Raises AppError for a refused address."""
    import httpx

    from .sources import check_public_https

    target = readable_url(url)
    with httpx.Client(timeout=httpx.Timeout(10, read=15), follow_redirects=False) as client:
        for _hop in range(4):
            check_public_https(target)
            with client.stream("GET", target, headers={"User-Agent": "clipping-brief-reader/1.0", "Accept": "text/html,text/plain"}) as r:
                if r.is_redirect and r.headers.get("location"):
                    target = urljoin(target, r.headers["location"])
                    continue
                ctype = r.headers.get("content-type", "")
                if not (ctype.startswith("text/") or "html" in ctype or "json" in ctype):
                    return r.status_code, ctype, ""
                body = b""
                for chunk in r.iter_bytes():
                    body += chunk
                    if len(body) > MAX_BYTES:
                        break
                return r.status_code, ctype, body[:MAX_BYTES].decode(r.encoding or "utf-8", errors="replace")
    return 0, "", ""


def read_link(link: dict, fetcher: Callable[[str], tuple[int, str, str]] = fetch_public) -> dict:
    """Read one readable link. The result has `fetch.status`: fetched (with text) or needs_paste (with a plain sentence)."""
    if link["kind"] not in READABLE:
        return link
    need = {"status": "needs_paste", "note": "This page needs a sign-in or returns no text. Open it, copy its text and paste it here."}
    try:
        status, ctype, body = fetcher(link["url"])
    except AppError as e:
        return {**link, "fetch": {"status": "needs_paste", "note": f"{e}. Open it, copy its text and paste it here."}}
    except Exception:
        return {**link, "fetch": {**need, "note": "The page could not be reached. Open it, copy its text and paste it here."}}
    if status in (401, 403) or status >= 400:
        return {**link, "fetch": need}
    text = html_to_text(body) if "html" in ctype or "<html" in body[:500].lower() or "<body" in body[:2000].lower() else body.strip()
    if len(text) < MIN_TEXT or (_SIGN_IN.search(text[:400]) and len(text) < 1500):
        return {**link, "fetch": need}
    return {**link, "fetch": {"status": "fetched", "note": "Read the public page.", "text": text[:MAX_TEXT]}}


def read_all(links: list[dict], fetcher: Callable[[str], tuple[int, str, str]] = fetch_public, limit: int = 8) -> list[dict]:
    """Depth 1: only the links already in the brief, at most `limit` pages."""
    out, used = [], 0
    for link in links:
        if link["kind"] in READABLE and link["fetch"]["status"] == "pending" and used < limit:
            out.append(read_link(link, fetcher))
            used += 1
        else:
            out.append(link)
    return out
