"""Footage intake (decision 2026-11-17): upload from the phone or computer, or fetch from a Google Drive,
Dropbox or direct link. YouTube only when the owner confirms the brief permits clipping that video, because
YouTube's terms forbid downloads; it also needs the optional yt-dlp package."""
from __future__ import annotations

import ipaddress
import logging
import datetime as dt
import re
import shutil
import socket
import uuid
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

from . import brief_refs, brief_wiring, campaigns, config, fetch, ffmpeg, job_progress, language_check, signals
from .adapters import heatmap
from .core import AppError, Deferred, GateError, audit, enqueue
from .db import Actor

log = logging.getLogger(__name__)

MAX_SOURCE_BYTES = 10 * 1024 ** 3   # 10 GB
YOUTUBE_HOSTS = ("youtube.com", "youtu.be")


def link_kind(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    if any(host == h or host.endswith("." + h) for h in YOUTUBE_HOSTS):
        return "youtube"
    if host.endswith("drive.google.com") or host.endswith("docs.google.com"):
        return "drive"
    if host.endswith("dropbox.com") or host.endswith("dropboxusercontent.com"):
        return "dropbox"
    return "direct"


def _public_ip(text: str) -> bool:
    try:
        ip = ipaddress.ip_address(text.split("%")[0])
    except ValueError:
        return False
    if getattr(ip, "ipv4_mapped", None):
        ip = ip.ipv4_mapped
    return ip.is_global and not (ip.is_multicast or ip.is_reserved)


def check_public_https(url: str, *, resolve: bool = True) -> None:
    """Refuse anything but an https link to a public host (SSRF guard). Loopback, private, link-local (including the
    cloud metadata address), carrier-grade NAT, `.local`/`.internal` names and names that resolve to such addresses are
    refused. An unresolvable name passes here and simply fails in the fetch. `resolve=False` skips the DNS step."""
    if config.allow_local_fetch():
        return
    parsed = urlparse(url or "")
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme.lower() != "https" or not host:
        raise AppError("Paste a full link that starts with https://", "bad_link")
    if parsed.username or parsed.password:
        raise AppError("The link must not contain a user name or password.", "bad_link")
    blocked = AppError("That link points to a private or internal address, which is not allowed.", "private_address")
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal", ".lan", ".home.arpa")):
        raise blocked
    try:
        ipaddress.ip_address(host)
        literal = True
    except ValueError:
        literal = False
    if literal:
        if not _public_ip(host):
            raise blocked
        return
    if not resolve:
        return
    try:
        infos = socket.getaddrinfo(host, parsed.port or 443, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        return
    if any(not _public_ip(info[4][0]) for info in infos):
        raise blocked


def direct_download_url(url: str) -> str:
    """Turn a share link into a link that returns the file itself."""
    kind = link_kind(url)
    if kind == "drive":
        match = re.search(r"/d/([A-Za-z0-9_-]{10,})", url) or re.search(r"[?&]id=([A-Za-z0-9_-]{10,})", url)
        if not match:
            raise AppError("That Google Drive link has no file id. Share a single file, not a folder.", "bad_link")
        return f"https://drive.usercontent.google.com/download?id={match.group(1)}&export=download&confirm=t"
    if kind == "dropbox":
        parsed = urlparse(url)
        kept = [f"{k}={v[0]}" for k, v in parse_qs(parsed.query).items() if k != "dl"]
        return parsed._replace(query="&".join(kept + ["dl=1"])).geturl()
    return url


def save_upload(stream, filename: str | None) -> Path:
    """Write an uploaded file to disk in 1 MB chunks."""
    suffix = Path(filename or "upload.mp4").suffix.lower()
    if suffix not in (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"):
        suffix = ".mp4"
    dest = config.data_dir() / "incoming" / f"{uuid.uuid4()}{suffix}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    with open(dest, "wb") as fh:
        while True:
            chunk = stream.read(1 << 20)
            if not chunk:
                break
            size += len(chunk)
            if size > MAX_SOURCE_BYTES:
                fh.close()
                dest.unlink(missing_ok=True)
                raise AppError("The file is larger than 10 GB.", "too_large")
            fh.write(chunk)
    return dest


def register_upload(conn, actor, campaign_id, path: Path, language: str, permission_ref: str | None, filename: str | None,
                    override_whitelist: bool = False) -> dict:
    try:
        campaign = campaigns.get_campaign(conn, campaign_id)
        whitelist_gate(conn, campaign, None, Path(filename or path.name).stem, override_whitelist)
        if not (permission_ref and permission_ref.strip()):   # a file named like an allowed source of the brief comes from the campaign
            permission_ref = permission_from_brief(conn, campaign, None, Path(filename or path.name).stem)
        try:
            ffmpeg.probe(path)
        except Exception:
            raise AppError("That file is not a video the system can read.", "not_a_video") from None
        detected = language_check.detect_language(path)
        result = campaigns.register_source(conn, actor, campaign_id, str(path), language, permission_ref=permission_ref,
                                           origin_url=f"upload:{filename or path.name}")
        if isinstance(result, dict):   # the owner's choice stands; the answer carries the detection so the form can pre-select and warn
            result = {**result, "detected_language": detected, "language_warning": language_check.mismatch_message(language, detected)}
        return result
    finally:
        path.unlink(missing_ok=True)


CAMPAIGN_PERMISSION = "From the campaign brief (the owner started this campaign)"


def _rules(conn, campaign: dict) -> dict | None:
    version = conn.execute("select rules_json from campaign_versions where id = %s",
                           (campaign.get("approved_version_id") or campaign.get("current_version_id"),)).fetchone()
    return (version or {}).get("rules_json")


def permission_from_brief(conn, campaign: dict, url: str | None, title: str | None) -> str | None:
    """The reference the system fills in itself when footage comes from the campaign the owner started: the link is one of the brief's own
    footage links, or its title is on the brief's list of allowed footage. None for anything else, which still needs a reference."""
    rules = _rules(conn, campaign)
    if (url and brief_refs.is_footage_of_brief(rules, url)) or brief_wiring.on_list(rules, url, title):
        return CAMPAIGN_PERMISSION
    return None


def whitelist_gate(conn, campaign: dict, url: str | None, title: str | None, override: bool) -> None:
    """The brief's list of allowed footage (brief_wiring.source_refusal). The owner can override it knowingly; that is audited."""
    refusal = brief_wiring.source_refusal(_rules(conn, campaign), url, title)
    if refusal is None:
        return
    if not override:
        raise AppError(refusal, "not_on_brief_list")
    audit(conn, "source.whitelist_override", "campaigns", campaign["id"], {"url": url, "title": title, "reason": refusal})


def queue_link(conn, actor, campaign_id, url: str, language: str, permission_ref: str | None, youtube_permitted: bool = False,
               override_whitelist: bool = False, title: str | None = None) -> dict:
    campaign = campaigns.get_campaign(conn, campaign_id)
    if campaign["status"] != "approved":
        raise GateError("Only an approved campaign can take source footage.")
    if language not in ("en", "ar"):
        raise AppError("Language must be en or ar.", "bad_language")
    if not (permission_ref and permission_ref.strip()):
        permission_ref = permission_from_brief(conn, campaign, url, title)   # the brief's own footage needs no typed reference
        if not permission_ref:
            raise AppError("Permitted footage only: give a licence or written-permission reference.", "no_permission")
    check_public_https(url)
    whitelist_gate(conn, campaign, url, title, override_whitelist)
    kind = link_kind(url)
    if kind == "youtube":
        if not youtube_permitted:
            raise AppError("YouTube's terms forbid downloading. Confirm the brief explicitly permits clipping this video.", "youtube_needs_ok")
        try:
            import yt_dlp  # noqa: F401
        except ImportError:
            raise AppError("YouTube downloads need the optional yt-dlp package, which is not installed. "
                           "Ask the campaign for a file link instead.", "youtube_unavailable") from None
        audit(conn, "source.youtube_risk_accepted", "campaigns", campaign_id, {"kind": "youtube"})
    elif kind == "drive":
        direct_download_url(url)   # validates the file id now, not later in the worker
    job = enqueue(conn, "fetch_source", {"campaign_id": str(campaign_id), "url": url, "language": language,
                                         "permission_ref": permission_ref.strip(), "kind": kind},
                  campaign["owner_operator_id"], campaign_version_id=campaign["approved_version_id"])
    if job is None:
        raise AppError("This link is already being fetched for this campaign.", "duplicate")
    return {"job_id": str(job["id"]), "kind": kind}


def download_to(url: str, dest: Path, report=None) -> Path:
    """Fetch a file into `dest` in ranged chunks (see fetch.py). The partial file is kept beside it until the file is complete, so a
    retry resumes. A web page instead of a file is refused with its true cause (Drive's quota is a wait, not a refusal)."""
    part = fetch.partial_path(url)
    fetch.download(url, part, report, target=direct_download_url(url), drive=link_kind(url) == "drive")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(part), str(dest))
    try:
        part.parent.rmdir()   # no empty folder is left behind (fails quietly while another partial file is there)
    except OSError:
        pass
    return dest


# Video AND audio merged into one mp4, at most 1080p (the clips are 1080x1920; a 4K AV1 stream is 4x the download and slow to decode).
# Plain "best" can resolve to a video-only stream, which has no sound to transcribe.
YOUTUBE_FORMAT = ("bv*[height<=1080][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=1080]+ba/b[height<=1080]")


def download_youtube(url: str, folder: Path, info_out: dict | None = None) -> Path:
    """Download one YouTube video. yt-dlp's metadata (the "most replayed" heatmap) is copied into `info_out` and the
    stream's live chat replay is saved beside the video when there is one; neither is needed for the download to work."""
    import yt_dlp

    folder.mkdir(parents=True, exist_ok=True)
    options = {"outtmpl": str(folder / "%(id)s.%(ext)s"), "format": YOUTUBE_FORMAT, "merge_output_format": "mp4", "quiet": True, "no_warnings": True,
               "writesubtitles": True, "subtitleslangs": ["live_chat"],
               "js_runtimes": {"node": {}} if shutil.which("node") else {},
               "ffmpeg_location": ffmpeg.exe()}   # merging video and sound needs ffmpeg; ours is bundled, not on PATH   # YouTube needs a JS runtime for every format
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            if info_out is not None and isinstance(info, dict):
                info_out.update({"heatmap": info.get("heatmap")})
            return Path(ydl.prepare_filename(info))
    except yt_dlp.utils.DownloadError as exc:   # yt-dlp's own text is technical; the owner gets a plain sentence and the cause stays in the log
        log.warning("YouTube download failed: %s", exc)
        raise AppError(_youtube_failure(str(exc)), "fetch_failed") from None


def _youtube_failure(raw: str) -> str:
    text = raw.lower()
    if "private video" in text or "sign in" in text or "members-only" in text:
        return "This YouTube video is private or needs a sign-in, so it cannot be downloaded."
    if "unavailable" in text or "removed" in text or "does not exist" in text:
        return "This YouTube video is unavailable or was removed."
    if "429" in text or "too many requests" in text or "bot" in text:
        return "YouTube is limiting downloads right now. Try again in a few minutes."
    if "requested format is not available" in text:
        return "YouTube did not offer a downloadable format for this video."
    return "The YouTube download failed. Check the link and try again; the technical reason is in the server log."


def youtube_signal_inputs(info: dict, folder: Path) -> tuple[list | None, list | None]:
    """(heatmap, chat counts) from a fetch: each None when absent or malformed."""
    chat_files = sorted(folder.glob("*.live_chat.json"))[:1]
    return heatmap.heatmap_from_info(info), (heatmap.read_live_chat(chat_files[0]) if chat_files else None)


# ------------------------------------------------------------------ waiting instead of failing

MAX_WAITS = 8                                       # about a day of Drive quota (3 h each), then the owner is asked to act
WAIT_HOURS = {"quota": 3.0, "dropped": 0.17}        # a dropped connection is tried again in about 10 minutes
FOOTAGE_ALERT = "footage_waiting"


def _clock(when: dt.datetime) -> str:
    return when.astimezone().strftime("%H:%M")


def wait_message(kind: str, until: dt.datetime, got: int, total: int | None, n: int) -> str:
    """The plain sentence the owner reads while a fetch waits. It names the true cause and the quick way round it."""
    if kind == "quota":
        return (f"Google Drive limits downloads of this file today. I will try again at {_clock(until)} (try {n} of {MAX_WAITS}). "
                "To skip the wait: make a copy of the file in your own Drive (File, Make a copy) and add the link to your copy.")
    saved = f"{got // (1 << 20)} of {total // (1 << 20)} MB are saved" if total else f"{got // (1 << 20)} MB are saved"
    return f"The connection kept dropping. {saved}. I will continue at {_clock(until)} (try {n} of {MAX_WAITS})."


def giving_up_message(kind: str) -> str:
    if kind == "quota":
        return ("Google Drive still limits downloads of this file. Make a copy of it in your own Drive (File, Make a copy) and add the link "
                "to your copy, or upload the video file.")
    return "The connection to the file keeps dropping. Try again later, or upload the video file."


def park_waiting_fetch(conn, job: dict, wait: Deferred) -> None:
    """Put a fetch job back in the queue for later (the partial file stays) and tell the owner why, once."""
    from psycopg.types.json import Jsonb

    from .alerts import raise_alert

    conn.execute("update jobs set status = 'queued', run_after = %s, error = %s, payload = payload || %s where id = %s",
                 (wait.until, wait.message[:500], Jsonb(wait.patch), job["id"]))
    campaign_id = job["payload"].get("campaign_id")
    if campaign_id:
        raise_alert(conn, job["owner_operator_id"], FOOTAGE_ALERT, "warn", "campaigns", campaign_id, wait.message)


def stage_fetch_source(conn, job: dict) -> Decimal:
    payload = job["payload"]
    folder = config.data_dir() / "incoming" / str(uuid.uuid4())
    try:
        info: dict = {}
        try:
            path = (download_youtube(payload["url"], folder, info) if payload["kind"] == "youtube"
                    else download_to(payload["url"], folder / "source.mp4", job_progress.report))
        except Deferred as wait:
            n = int(payload.get("waits", 0)) + 1
            if n > MAX_WAITS:
                raise AppError(giving_up_message(wait.kind), "drive_quota" if wait.kind == "quota" else "fetch_interrupted") from None
            wait.until = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=WAIT_HOURS[wait.kind])
            wait.message, wait.patch = wait_message(wait.kind, wait.until, wait.got, wait.total, n), {"waits": n}
            raise
        try:
            ffmpeg.probe(path)
        except Exception:
            raise AppError("The downloaded file is not a video the system can read.", "not_a_video") from None
        if not ffmpeg.probe(path)["has_audio"]:
            raise AppError("The downloaded video has no sound track, so it cannot be transcribed. Try the link again; if it keeps "
                           "happening, download the video with sound and add it as a file.", "no_audio")
        source = campaigns.register_source(conn, Actor.worker(), payload["campaign_id"], str(path), payload["language"],
                                           permission_ref=payload["permission_ref"], origin_url=payload["url"])
        if payload["kind"] == "youtube":   # reached only after the owner confirmed the brief permits this video
            signals.record_inputs(conn, source, *youtube_signal_inputs(info, folder))
        conn.execute("update alerts set acknowledged_at = now() where type = %s and entity_id = %s and acknowledged_at is null",
                     (FOOTAGE_ALERT, payload["campaign_id"]))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return Decimal("0")
