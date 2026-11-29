"""A public HTTPS address for ONE clip file, for services (Buffer) that fetch the video from a URL.

Two hosts, picked by CLIPPING_MEDIA_HOST:
- `funnel` (default): a tiny local web server that serves only `/m/<random token>.mp4` for the few clips registered with it, each
  for a short time. Tailscale Funnel publishes that one local port (`tailscale funnel --bg 8788`, a one-time owner step). Any other
  path, an unknown or expired token, and every other file on the disk answer 404. The token is 32 random bytes in the path.
- `r2`: the file is uploaded to the owner's Cloudflare R2 bucket under a random key and deleted after the post is sent.

Neither host ever exposes the storage folder, the app or the database."""
from __future__ import annotations

import re
import secrets
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .. import config

DEFAULT_PORT = 8788
DEFAULT_TTL_S = 3 * 3600          # Buffer fetches the file when it publishes (about a minute after we send it)
PATH_RE = re.compile(r"^/m/([A-Za-z0-9_-]{20,64})\.mp4$")
RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")
CHUNK = 1 << 20


class MediaHostError(Exception):
    """The owner-readable reason a clip could not be made reachable. Never contains a secret."""


@dataclass
class Hosted:
    url: str
    token: str
    host: str


# ====================================================================== funnel host

class _Registry:
    """token -> (file, expires_at). Held in memory only: a restart forgets every link, which is the safe direction."""

    def __init__(self):
        self.lock = threading.Lock()
        self.items: dict[str, tuple[Path, float]] = {}

    def add(self, path: Path, ttl_s: float) -> str:
        token = secrets.token_urlsafe(32)
        with self.lock:
            self._purge()
            self.items[token] = (path, time.monotonic() + ttl_s)
        return token

    def get(self, token: str) -> Path | None:
        with self.lock:
            self._purge()
            item = self.items.get(token)
        return item[0] if item else None

    def drop(self, token: str) -> None:
        with self.lock:
            self.items.pop(token, None)

    def _purge(self) -> None:
        now = time.monotonic()
        for token in [t for t, (_, expires) in self.items.items() if expires <= now]:
            del self.items[token]


REGISTRY = _Registry()


class _Handler(BaseHTTPRequestHandler):
    server_version = "clip"
    sys_version = ""

    def log_message(self, *args):          # the request line holds the token: never log it
        pass

    def _file(self) -> Path | None:
        match = PATH_RE.match(self.path.split("?", 1)[0])
        path = REGISTRY.get(match.group(1)) if match else None
        return path if path and path.is_file() else None

    def _not_found(self):
        self.send_response(404)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_HEAD(self):
        self._serve(send_body=False)

    def do_GET(self):
        self._serve(send_body=True)

    def _serve(self, send_body: bool):
        path = self._file()
        if path is None:
            return self._not_found()
        size = path.stat().st_size
        start, end, status = 0, size - 1, 200
        if (spec := self.headers.get("Range")) and (m := RANGE_RE.match(spec.strip())) and (m.group(1) or m.group(2)):
            if m.group(1):
                start = int(m.group(1))
                end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
            else:
                start = max(size - int(m.group(2)), 0)
            if start > end or start >= size:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            status = 206
        length = end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        if not send_body:
            return
        try:
            with path.open("rb") as handle:
                handle.seek(start)
                left = length
                while left > 0 and (block := handle.read(min(CHUNK, left))):
                    self.wfile.write(block)
                    left -= len(block)
        except (BrokenPipeError, ConnectionError):
            pass


_server: ThreadingHTTPServer | None = None
_server_lock = threading.Lock()


def start_server(port: int | None = None) -> ThreadingHTTPServer:
    """Start the local file server once per process, on 127.0.0.1 only (Tailscale Funnel is what makes it public)."""
    global _server
    with _server_lock:
        if _server is None:
            want = DEFAULT_PORT if port is None else port
            try:
                _server = ThreadingHTTPServer(("127.0.0.1", want), _Handler)
            except OSError:
                raise MediaHostError(f"The local media server could not start: port {want} is busy. Close the other program or set CLIPPING_FUNNEL_PORT.") from None
            threading.Thread(target=_server.serve_forever, name="clip-media-host", daemon=True).start()
        return _server


def stop_server() -> None:
    global _server
    with _server_lock:
        if _server is not None:
            _server.shutdown()
            _server.server_close()
            _server = None


def _funnel_origin() -> str:
    """The public https origin Funnel serves: CLIPPING_FUNNEL_ORIGIN, else this laptop's Tailscale name."""
    given = config.env("CLIPPING_FUNNEL_ORIGIN")
    if given:
        return given.rstrip("/")
    exe = shutil.which("tailscale") or r"C:\Program Files\Tailscale\tailscale.exe"
    try:
        import json

        out = subprocess.run([exe, "status", "--json"], capture_output=True, text=True, timeout=10).stdout
        name = (json.loads(out).get("Self") or {}).get("DNSName", "").rstrip(".")
    except Exception:
        name = ""
    if not name:
        raise MediaHostError("Tailscale Funnel is not ready: set CLIPPING_FUNNEL_ORIGIN in .env to your https://<laptop>.<tailnet>.ts.net address.")
    return f"https://{name}"


def _expose_funnel(path: Path, ttl_s: float) -> Hosted:
    origin = _funnel_origin()
    port = int(config.env("CLIPPING_FUNNEL_PORT", str(DEFAULT_PORT)))
    start_server(port)
    token = REGISTRY.add(path, ttl_s)
    return Hosted(f"{origin}/m/{token}.mp4", token, "funnel")


# ====================================================================== R2 host

def _r2_client():
    import boto3

    return boto3.client("s3", endpoint_url=f"https://{config.env('R2_ACCOUNT_ID')}.r2.cloudflarestorage.com",
                        aws_access_key_id=config.env("R2_ACCESS_KEY_ID"), aws_secret_access_key=config.env("R2_SECRET_ACCESS_KEY"),
                        region_name="auto")


def _expose_r2(path: Path) -> Hosted:
    missing = [n for n in ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET", "R2_PUBLIC_BASE") if not config.env(n)]
    if missing:
        raise MediaHostError("Cloudflare R2 is not set up yet: " + ", ".join(missing) + " must be in .env.")
    token = secrets.token_urlsafe(32)
    key = f"clips/{token}.mp4"
    try:
        _r2_client().upload_file(str(path), config.env("R2_BUCKET"), key, ExtraArgs={"ContentType": "video/mp4"})
    except Exception as exc:
        raise MediaHostError(f"The video could not be uploaded to Cloudflare R2 ({type(exc).__name__}).") from None
    return Hosted(f"{config.env('R2_PUBLIC_BASE').rstrip('/')}/{key}", token, "r2")


# ====================================================================== public

def host_name() -> str:
    return (config.env("CLIPPING_MEDIA_HOST", "funnel") or "funnel").lower()


def expose(path: str | Path, ttl_s: float = DEFAULT_TTL_S) -> Hosted:
    """Make one file reachable at a public https URL. Raises MediaHostError with a plain sentence."""
    path = Path(path)
    if not path.is_file():
        raise MediaHostError("The video file is missing.")
    name = host_name()
    if name == "funnel":
        return _expose_funnel(path, ttl_s)
    if name == "r2":
        return _expose_r2(path)
    raise MediaHostError(f"CLIPPING_MEDIA_HOST must be funnel or r2, not {name[:20]}.")


def release(hosted: Hosted | None) -> None:
    """Stop serving the file now (Funnel) or delete it from the bucket (R2). Never raises."""
    if hosted is None:
        return
    try:
        if hosted.host == "funnel":
            REGISTRY.drop(hosted.token)
        elif hosted.host == "r2":
            _r2_client().delete_object(Bucket=config.env("R2_BUCKET"), Key=f"clips/{hosted.token}.mp4")
    except Exception:
        pass
