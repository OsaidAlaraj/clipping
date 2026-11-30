"""Download one big file reliably: ranged chunks, resume after a drop, a plain cause when the host refuses.

Why chunks (measured 2026-11-30 on the real 946 MB Drive file): a plain GET of a popular public Drive file returns an HTML
"Quota exceeded" page, while a Range request for the same file answers 206 with the video. Parallel ranges did NOT help (one stream
6 MB in 9 s, four parallel 6 MB streams 24 MB in 36 s: the same 0.7 MB/s, so the host limits the file, not the connection), so this is
one stream, in 8 MB requests, appended to a partial file that is kept until the file is complete. A retry (even after a restart)
continues from the bytes already on disk.

What the caller gets: the finished path, or `AppError` with a true plain sentence, or `Deferred` when waiting is the right answer
(Drive's daily quota, a connection that keeps dropping). The partial file is never deleted on those two."""
from __future__ import annotations

import hashlib
import logging
import re
import time
from collections import deque
from html import unescape
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

from . import config
from .core import AppError, Deferred

log = logging.getLogger(__name__)

CHUNK = 8 << 20                  # bytes per ranged request
MAX_BYTES = 10 * 1024 ** 3
DROPS_IN_A_ROW = 6               # connection errors without progress before the job waits and tries again later
USER_AGENT = "clipping-footage-fetch/1.0"
_sleep: Callable[[float], None] = time.sleep


# ------------------------------------------------------------------ what an HTML answer means

def classify_page(text: str, drive: bool) -> str:
    """'quota', 'private', 'missing', 'form' (Drive's virus-scan page, which has a download form) or 'page'."""
    low = text.lower()
    if drive:
        if "quota exceeded" in low or "download quota" in low or "too many users have viewed or downloaded" in low:
            return "quota"
        if 'id="download-form"' in low or "can't scan this file for viruses" in low or "cannot scan this file for viruses" in low:
            return "form"
        if "you need access" in low or "request access" in low or "sign in" in low and "google" in low:
            return "private"
        if "does not exist" in low or "can't be found" in low or "was not found" in low:
            return "missing"
    return "page"


def confirm_form_url(html: str, base: str) -> str | None:
    """The address Drive's 'download anyway' form sends to (its hidden fields become the query)."""
    form = re.search(r'<form[^>]*id="download-form"[^>]*>', html, re.I)
    if not form:
        return None
    action = re.search(r'action="([^"]+)"', form.group(0))
    fields = re.findall(r'<input[^>]*type="hidden"[^>]*name="([^"]+)"[^>]*value="([^"]*)"', html, re.I)
    if not action or not fields:
        return None
    from urllib.parse import urlencode

    return urljoin(base, unescape(action.group(1))) + "?" + urlencode([(k, unescape(v)) for k, v in fields])


PAGE_MESSAGES = {
    "private": "This Google Drive file is not shared with everyone. Open it in Drive, choose Share, and set 'Anyone with the link'.",
    "missing": "Google Drive says this file does not exist any more. Check the link in the brief.",
    "page": "The link opened a web page, not a video. Use the link that downloads the file itself.",
}


# ------------------------------------------------------------------ the downloader

def partial_path(url: str) -> Path:
    """Where the bytes of this link are kept until the file is complete. Stable per link, so a retry resumes."""
    name = hashlib.sha1(url.encode()).hexdigest()[:20]
    return config.data_dir() / "incoming" / "partial" / f"{name}.part"


class _Speed:
    """Bytes per second over the last 20 s: what the owner sees as 'speed' and what the time left is computed from."""

    def __init__(self):
        self.marks: deque = deque()

    def add(self, done: int) -> float:
        now = time.monotonic()
        self.marks.append((now, done))
        while len(self.marks) > 2 and now - self.marks[0][0] > 20:
            self.marks.popleft()
        t0, d0 = self.marks[0]
        return (done - d0) / (now - t0) if now - t0 >= 1 else 0.0


def _content_range(value: str | None) -> tuple[int, int, int | None] | None:
    match = re.match(r"bytes (\d+)-(\d+)/(\d+|\*)", value or "")
    return (int(match.group(1)), int(match.group(2)), None if match.group(3) == "*" else int(match.group(3))) if match else None


def download(url: str, part: Path, report: Callable | None = None, *, target: str | None = None, drive: bool = False) -> Path:
    """Fetch `target` (the direct address of `url`) into `part` until complete, resuming from what is already there.
    `report(done, total, "bytes", speed=..., resumed=...)` is called as bytes arrive (never raises into the download)."""
    import httpx

    from .sources import check_public_https   # late: sources imports this module

    target = target or url
    speed = _Speed()
    drops = 0
    total: int | None = None
    resumed = part.stat().st_size if part.exists() else 0
    form_tried = False

    def say(done: int, size: int | None) -> None:
        if report and (size or total):
            try:
                report(done, size or total, "bytes", speed=round(speed.add(done)), resumed=resumed)
            except Exception:   # progress must not break the work it describes
                log.debug("progress report failed", exc_info=True)

    with httpx.Client(timeout=httpx.Timeout(30, read=60), follow_redirects=False) as client:
        while True:
            have = part.stat().st_size if part.exists() else 0
            if total is not None and have >= total:
                break
            headers = {"User-Agent": USER_AGENT, "Range": f"bytes={have}-{have + CHUNK - 1}"}
            try:
                response_target = target
                for _hop in range(6):   # redirects are followed by hand so every hop is checked again
                    check_public_https(response_target)
                    with client.stream("GET", response_target, headers=headers) as response:
                        if response.is_redirect and response.headers.get("location"):
                            response_target = urljoin(response_target, response.headers["location"])
                            continue
                        outcome = _take(response, part, have, total, drive, say)
                        break
                else:
                    raise AppError("The link redirected too many times.", "fetch_failed")
            except (httpx.TransportError, httpx.StreamError) as exc:
                drops += 1
                log.info("download drop %s of %s: %r", drops, DROPS_IN_A_ROW, exc)
                if drops >= DROPS_IN_A_ROW:
                    raise Deferred("dropped", got=part.stat().st_size if part.exists() else 0, total=total) from None
                _sleep(min(2 ** drops, 30))
                continue
            kind = outcome[0]
            if kind == "total":
                total = outcome[1]
                if total > MAX_BYTES:
                    raise AppError("The file is larger than 10 GB.", "too_large")
                drops = 0
            elif kind == "page":
                page_kind, html = outcome[1], outcome[2]
                if page_kind == "form" and not form_tried:
                    new = confirm_form_url(html, response_target)
                    if new:
                        target, form_tried = new, True
                        continue
                    page_kind = "page"
                if page_kind == "quota":
                    raise Deferred("quota", got=have, total=total)
                raise AppError(PAGE_MESSAGES.get(page_kind, PAGE_MESSAGES["page"]), "not_a_file")
            elif kind == "restart":   # the bytes on disk do not fit this file (it changed, or the host ignored the range): start over
                part.unlink(missing_ok=True)
                resumed = 0
            elif kind == "gained" and outcome[1] > 0:
                drops = 0
    return part


def _take(response, part: Path, have: int, total: int | None, drive: bool, say) -> tuple:
    """Handle one response. Returns ('total', n) once the size is known, ('gained', bytes), ('page', kind, html) or ('restart',)."""
    status = response.status_code
    ctype = response.headers.get("content-type", "")
    if status == 416:   # our offset is at or past the end: complete when it equals the size the host names
        size = re.search(r"/(\d+)$", response.headers.get("content-range", ""))
        return ("total", int(size.group(1))) if size and have == int(size.group(1)) else ("restart",)
    if status >= 400:
        if status in (403, 404) and drive:
            return ("page", "private" if status == 403 else "missing", "")
        raise AppError(f"The link returned HTTP {status}.", "fetch_failed")
    if ctype.startswith("text/html"):
        html = response.read().decode("utf-8", "replace")[:200_000]
        return ("page", classify_page(html, drive), html)
    if status == 206:
        rng = _content_range(response.headers.get("content-range"))
        if rng is None or rng[0] != have:
            return ("restart",)
        gained = _write(response, part, "ab", have, rng[2] or total, say)
        return ("total", rng[2]) if rng[2] and total is None else ("gained", gained)
    # 200: the host sent the whole file from byte 0 and ignores ranges: no resume is possible, keep it simple
    size = int(response.headers.get("content-length") or 0) or None
    if size and size > MAX_BYTES:
        raise AppError("The file is larger than 10 GB.", "too_large")
    _write(response, part, "wb", 0, size, say)
    final = part.stat().st_size
    return ("total", final) if size is None or final == size else ("restart",)


def _write(response, part: Path, mode: str, start: int, total: int | None, say) -> int:
    done = start
    part.parent.mkdir(parents=True, exist_ok=True)   # made when the first byte is written, so a refused link leaves no empty folder
    with open(part, mode) as fh:
        for chunk in response.iter_bytes(1 << 16):   # small pieces: a drop loses at most the last 64 KB, not a buffered megabyte
            fh.write(chunk)
            done += len(chunk)
            if done > MAX_BYTES:
                raise AppError("The file is larger than 10 GB.", "too_large")
            say(done, total)
        fh.flush()
    return done - start
