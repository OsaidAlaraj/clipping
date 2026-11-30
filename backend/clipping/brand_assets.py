"""Brand-supplied assets: the logo, overlay video, end card or mandatory line a campaign wants on every clip.

The brand often uploads its logo as a video on a solid green (or blue) background. The owner uploads that file on the campaign
page; this module checks it, finds the background colour from the border pixels of a few frames and stores the chroma settings
and the placement. `brand_overlay` turns the stored row into filters inside the render's one encode.

Limits follow the footage upload (sources.py): a size cap, a type check by content (not only by name), a plain error for
anything else. Files live under storage/brand-assets/<campaign>/."""
from __future__ import annotations

import logging
import re
import subprocess
import uuid
from pathlib import Path

from . import config, ffmpeg
from .adapters import vendors
from .core import AppError, audit

log = logging.getLogger(__name__)

MAX_ASSET_BYTES = 200 * 1024 ** 2          # a logo clip is small; 200 MB is generous
MAX_ASSET_SECONDS = 120.0
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp")
VIDEO_SUFFIXES = (".mp4", ".mov", ".m4v", ".webm", ".mkv")
KINDS = ("logo", "overlay_video", "end_card", "text")
CORNERS = ("top_left", "top_center", "top_right", "middle_left", "center", "middle_right", "bottom_left", "bottom_center", "bottom_right")
MODES = ("whole", "intro", "end_card", "first_n", "last_n", "every_n")
LOOPS = ("loop", "hold", "once")
EDITABLE = ("label", "kind", "chroma_on", "similarity", "blend", "despill", "corner", "size_pct", "margin_pct", "mode", "seconds",
            "loop_mode", "keep_audio", "body_text", "required", "key_color")
ALPHA_FORMATS = re.compile(r"^(?:yuva|rgba|bgra|argb|abgr|gbrap|ya8|ya16|pal8$)")   # pal8 can carry a transparent colour: checked on pixels
TEXT_MAX = 140


# ------------------------------------------------------------------ inspection

def _stream_info(path: Path) -> dict:
    """What `ffmpeg -i` says about the first video stream: codec, pixel format, size, duration, alpha flag."""
    proc = subprocess.run([ffmpeg.exe(), "-hide_banner", "-nostdin", "-i", str(path)], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=120)
    err = proc.stderr
    line = next((ln for ln in err.splitlines() if "Video:" in ln), None)
    if line is None:
        raise AppError("That file has no picture. Upload a video or an image.", "not_media")
    codec = re.search(r"Video:\s*(\w+)", line)
    pix = re.search(r"Video:\s*\w+[^,]*,\s*([a-z0-9_]+)", line)
    size = re.search(r",\s*(\d{2,5})x(\d{2,5})[\s,\[]", line + " ")
    dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
    seconds = int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3)) if dur else None
    still = bool(re.search(r"Input #0, (?:png_pipe|jpeg_pipe|webp_pipe|image2|bmp_pipe|gif)", err)) or seconds is None
    alpha_tag = bool(re.search(r"alpha_mode\s*:\s*1", err))
    return {"codec": codec.group(1) if codec else None, "pix_fmt": pix.group(1) if pix else "", "width": int(size.group(1)) if size else None,
            "height": int(size.group(2)) if size else None, "duration_s": seconds, "still": still, "alpha_tag": alpha_tag,
            "has_audio": "Audio:" in err}


def decode_args(info: dict) -> list[str]:
    """Input options that keep the transparency of a VP8/VP9 WebM: ffmpeg's native VP9 decoder drops the alpha plane."""
    if info.get("alpha_tag") and info.get("codec") in ("vp8", "vp9"):
        return ["-c:v", "libvpx-vp9" if info["codec"] == "vp9" else "libvpx"]
    return []


def _raw_frame(path: Path, info: dict, at_s: float, width: int, height: int) -> bytes | None:
    args = [ffmpeg.exe(), "-hide_banner", "-nostdin", "-v", "error", *decode_args(info), "-ss", f"{max(at_s, 0):.3f}", "-i", str(path), "-frames:v", "1",
            "-vf", f"scale={width}:{height}:flags=area", "-pix_fmt", "rgba", "-f", "rawvideo", "-"]
    proc = subprocess.run(args, capture_output=True, timeout=120)
    return proc.stdout if proc.returncode == 0 and len(proc.stdout) == width * height * 4 else None


def _frames(path: Path, info: dict, count: int = 4, width: int = 160):
    """A few small RGBA frames spread across the file (numpy arrays, height x width x 4)."""
    import numpy as np

    height = max(16, round(width * (info["height"] or width) / (info["width"] or width)))
    duration = info["duration_s"] or 0.0
    times = [0.0] if info["still"] or duration <= 0.2 else [duration * (i + 0.5) / count for i in range(count)]
    out = []
    for at in times:
        raw = _raw_frame(path, info, at, width, height)
        if raw:
            out.append(np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 4))
    return out


def detect_alpha(frames: list, info: dict) -> bool:
    """Real transparency: the pixel format can carry it AND some pixel is not opaque."""
    if not (ALPHA_FORMATS.match(info.get("pix_fmt") or "") or info.get("alpha_tag")):
        return False
    return any(int(f[..., 3].min()) < 250 for f in frames)


def detect_key_colour(frames: list) -> dict:
    """Find a solid background from the border pixels of the frames. Returns {"hex", "share", "keyable"}; hex is None when the
    border is not one flat colour. `keyable` means a saturated green or blue (what a green screen is) - a flat white or black
    border is reported but not keyed by default."""
    import numpy as np

    rings = []
    for f in frames:
        h, w = f.shape[:2]
        t = max(2, int(min(h, w) * 0.06))
        rgb = f[..., :3].astype(np.int16)
        mask = np.zeros((h, w), bool)
        mask[:t, :] = mask[-t:, :] = True
        mask[:, :t] = mask[:, -t:] = True
        rings.append(rgb[mask])
    if not rings:
        return {"hex": None, "share": 0.0, "keyable": False}
    ring = np.concatenate(rings)
    median = np.median(ring, axis=0)
    close = float((np.abs(ring - median).sum(axis=1) < 90).mean())      # how much of the border is that one colour (compression noise allowed)
    r, g, b = (int(v) for v in median)
    if close < 0.8:
        return {"hex": None, "share": round(close, 2), "keyable": False}
    saturated = max(r, g, b) - min(r, g, b) >= 90 and max(r, g, b) >= 100
    return {"hex": f"#{r:02X}{g:02X}{b:02X}", "share": round(close, 2), "keyable": saturated and (g >= max(r, b) or b >= max(r, g))}


def suggest_chroma(key_hex: str | None) -> dict:
    """Starting similarity and blend for a key colour. Blue screens carry more chroma noise after compression than green ones, so they start wider."""
    if key_hex:
        r, g, b = (int(key_hex.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        if b > g and b > r:
            return {"similarity": 0.32, "blend": 0.12}
    return {"similarity": 0.20, "blend": 0.10}


def inspect(path: Path) -> dict:
    """Everything stored about a file: media kind, size, duration, alpha, the detected key colour."""
    info = _stream_info(path)
    if not info["width"] or not info["height"]:
        raise AppError("That file is not an image or video the system can read.", "not_media")
    if not info["still"] and (info["duration_s"] or 0) > MAX_ASSET_SECONDS:
        raise AppError(f"The overlay video is longer than {int(MAX_ASSET_SECONDS)} seconds. Upload the short logo clip.", "too_long")
    frames = _frames(path, info)
    if not frames:
        raise AppError("That file is not an image or video the system can read.", "not_media")
    alpha = detect_alpha(frames, info)
    key = {"hex": None, "share": 0.0, "keyable": False} if alpha else detect_key_colour(frames)
    return {"media_kind": "image" if info["still"] else "video", "width": info["width"], "height": info["height"],
            "duration_s": None if info["still"] else round(info["duration_s"] or 0.0, 3), "has_alpha": alpha, "key_color": key["hex"],
            "chroma_on": bool(key["keyable"]), "has_audio": info["has_audio"], "key_share": key["share"], **suggest_chroma(key["hex"])}


# ------------------------------------------------------------------ upload

def save_upload(stream, filename: str | None) -> Path:
    """Write an uploaded asset to disk in 1 MB chunks. Only images and videos, at most 200 MB."""
    suffix = Path(filename or "").suffix.lower()
    if suffix not in IMAGE_SUFFIXES + VIDEO_SUFFIXES:
        raise AppError("Upload an image (PNG, JPG, WebP) or a video (MP4, MOV, WebM).", "bad_type")
    dest = config.data_dir() / "incoming" / f"asset-{uuid.uuid4()}{suffix}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    with open(dest, "wb") as fh:
        while True:
            chunk = stream.read(1 << 20)
            if not chunk:
                break
            size += len(chunk)
            if size > MAX_ASSET_BYTES:
                fh.close()
                dest.unlink(missing_ok=True)
                raise AppError("The file is larger than 200 MB.", "too_large")
            fh.write(chunk)
    if size == 0:
        dest.unlink(missing_ok=True)
        raise AppError("The file is empty.", "empty")
    return dest


def _storage():
    return vendors.LocalStorage({"config_json": {}})


def _default_kind(media: dict) -> str:
    return "logo" if media["media_kind"] == "image" else "overlay_video"


def add_from_upload(conn, actor, campaign_id, path: Path, filename: str | None, kind: str | None = None, label: str | None = None,
                    required: bool = True, owner_id=None) -> dict:
    """Check an uploaded file and attach it to the campaign. The temp file is always removed."""
    try:
        campaign = conn.execute("select id from campaigns where id = %s", (campaign_id,)).fetchone()
        if campaign is None:
            raise AppError("Campaign not found.", "not_found")
        try:
            media = inspect(path)
        except AppError:
            raise
        except Exception:
            log.exception("brand asset inspection failed for %s", filename)
            raise AppError("That file is not an image or video the system can read.", "not_media") from None
        kind = kind if kind in KINDS and kind != "text" else _default_kind(media)
        if kind == "overlay_video" and media["media_kind"] == "image":
            kind = "logo"
        if kind == "logo" and media["media_kind"] == "video":
            kind = "overlay_video"
        asset_id = uuid.uuid4()
        key = f"brand-assets/{campaign_id}/{asset_id}{path.suffix.lower()}"
        _storage().put(key, str(path))
        mode = "end_card" if kind == "end_card" else "whole"
        corner = "center" if kind == "end_card" else "top_right"
        size = 100 if kind == "end_card" else 22
        row = conn.execute(
            """insert into brand_assets (id, campaign_id, kind, label, file_key, filename, media_kind, bytes, width, height, duration_s, has_alpha, has_audio,
                                         key_color, chroma_on, similarity, blend, corner, size_pct, mode, seconds, required, owner_operator_id, sort_order)
               values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, coalesce(%s, app.operator_id()),
                       (select coalesce(max(sort_order), 0) + 1 from brand_assets where campaign_id = %s)) returning *""",
            (asset_id, campaign_id, kind, (label or Path(filename or "").stem or "Brand asset")[:60], key, (filename or path.name)[:120], media["media_kind"],
             path.stat().st_size, media["width"], media["height"], media["duration_s"], media["has_alpha"], media["has_audio"], media["key_color"], media["chroma_on"],
             media["similarity"], media["blend"], corner, size, mode, 3 if kind == "end_card" else None, required, owner_id, campaign_id)).fetchone()
        audit(conn, "brand_asset.added", "brand_assets", asset_id, {"kind": kind, "media": media["media_kind"], "key_color": media["key_color"], "alpha": media["has_alpha"]})
        return present(row)
    finally:
        path.unlink(missing_ok=True)


def add_text(conn, actor, campaign_id, text: str, label: str | None = None, required: bool = True) -> dict:
    text = " ".join((text or "").split())
    if not text:
        raise AppError("Write the line the brand requires.", "empty")
    if len(text) > TEXT_MAX:
        raise AppError(f"Keep the line under {TEXT_MAX} characters.", "too_long")
    if conn.execute("select 1 from campaigns where id = %s", (campaign_id,)).fetchone() is None:
        raise AppError("Campaign not found.", "not_found")
    row = conn.execute(
        """insert into brand_assets (campaign_id, kind, label, body_text, corner, size_pct, mode, required, sort_order)
           values (%s, 'text', %s, %s, 'bottom_center', 80, 'whole', %s, (select coalesce(max(sort_order), 0) + 1 from brand_assets where campaign_id = %s)) returning *""",
        (campaign_id, (label or "Required text")[:60], text, required, campaign_id)).fetchone()
    audit(conn, "brand_asset.added", "brand_assets", row["id"], {"kind": "text"})
    return present(row)


# ------------------------------------------------------------------ read and edit

def present(row: dict) -> dict:
    """The row as the web page needs it (numbers as floats, a signed link to the file)."""
    out = {k: (float(v) if hasattr(v, "as_tuple") else v) for k, v in dict(row).items()}
    out["id"], out["campaign_id"] = str(row["id"]), str(row["campaign_id"])
    out["file_url"] = _storage().get_signed_url(row["file_key"]) if row.get("file_key") else None
    out["preview_url"] = None
    for k in ("owner_operator_id", "created_by"):
        out.pop(k, None)
    return out


def listing(conn, campaign_id) -> list[dict]:
    return [present(r) for r in conn.execute("select * from brand_assets where campaign_id = %s order by sort_order, created_at", (campaign_id,)).fetchall()]


def get(conn, asset_id) -> dict:
    row = conn.execute("select * from brand_assets where id = %s", (asset_id,)).fetchone()
    if row is None:
        raise AppError("Brand asset not found.", "not_found")
    return row


def update(conn, actor, asset_id, changes: dict) -> dict:
    row = get(conn, asset_id)
    fields = {k: v for k, v in (changes or {}).items() if k in EDITABLE and (v is not None or k in ("seconds", "key_color"))}
    _validate(fields, row)
    if not fields:
        return present(row)
    sets = ", ".join(f"{k} = %s" for k in fields)
    updated = conn.execute(f"update brand_assets set {sets} where id = %s returning *", (*fields.values(), asset_id)).fetchone()   # noqa: S608 (names are from EDITABLE)
    audit(conn, "brand_asset.changed", "brand_assets", asset_id, {"fields": sorted(fields)})
    return present(updated)


def _validate(fields: dict, row: dict) -> None:
    def bad(msg: str):
        raise AppError(msg, "bad_value")

    ranges = {"similarity": (0.01, 0.6), "blend": (0.0, 0.5), "size_pct": (5, 100), "margin_pct": (0, 20)}
    for key, (low, high) in ranges.items():
        if key in fields and not (isinstance(fields[key], (int, float)) and not isinstance(fields[key], bool) and low <= fields[key] <= high):
            bad(f"{key.replace('_', ' ').capitalize()} must be between {low} and {high}.")
    for key, allowed in (("corner", CORNERS), ("mode", MODES), ("loop_mode", LOOPS), ("kind", KINDS)):
        if key in fields and fields[key] not in allowed:
            bad("That setting is not one of the allowed choices.")
    if fields.get("kind") == "text" and row["kind"] != "text" or fields.get("kind") not in (None, "text") and row["kind"] == "text":
        bad("A text asset cannot become a picture or the other way round.")
    if "key_color" in fields and fields["key_color"] is not None and not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(fields["key_color"])):
        bad("The key colour must look like #00FF00.")
    if "seconds" in fields and fields["seconds"] is not None and not (isinstance(fields["seconds"], (int, float)) and 0 < fields["seconds"] <= 120):
        bad("Seconds must be between 0 and 120.")
    if "body_text" in fields:
        text = " ".join(str(fields["body_text"]).split())
        if not text or len(text) > TEXT_MAX:
            bad(f"The line must be 1 to {TEXT_MAX} characters.")
        fields["body_text"] = text
    mode = fields.get("mode", row["mode"])
    seconds = fields.get("seconds", row["seconds"])
    if mode in ("first_n", "last_n", "every_n") and not seconds:
        fields.setdefault("seconds", 3)


def delete(conn, actor, asset_id) -> dict:
    row = get(conn, asset_id)
    conn.execute("delete from brand_assets where id = %s", (asset_id,))
    for key in (row.get("file_key"), f"brand-assets/{row['campaign_id']}/preview-{asset_id}.png"):
        if key:
            try:
                _storage().path(key).unlink(missing_ok=True)
            except Exception:   # a leftover file is harmless; the row is the truth
                log.warning("could not remove %s", key)
    audit(conn, "brand_asset.removed", "brand_assets", asset_id, {"kind": row["kind"]})
    return {"ok": True}


def for_render(conn, campaign_id) -> list[dict]:
    """The assets the render applies: rows with the file's local path added."""
    out = []
    for row in conn.execute("select * from brand_assets where campaign_id = %s order by sort_order, created_at", (campaign_id,)).fetchall():
        item = {k: (float(v) if hasattr(v, "as_tuple") else v) for k, v in dict(row).items()}
        item["id"] = str(row["id"])
        item["path"] = str(_storage().path(row["file_key"])) if row["file_key"] else None
        item["variants"] = [{**v, "path": str(_storage().path(v["file_key"]))} for v in (row.get("variants") or []) if isinstance(v, dict) and v.get("file_key")]
        out.append(item)
    return out


# ------------------------------------------------------------------ what the brief requires, and whether it was applied

REQUIRED_KINDS = {"logo": ("logo", "overlay_video"), "watermark": ("logo", "overlay_video"), "overlay": ("overlay_video", "logo"),
                  "end_card": ("end_card",), "sponsor_tag": ("text", "logo")}
NAMES = {"logo": "brand logo", "watermark": "brand watermark", "overlay": "brand overlay video", "end_card": "end card", "sponsor_tag": "sponsor tag"}
NAMES_AR = {"logo": "شعار العلامة", "watermark": "علامة العلامة التجارية المائية", "overlay": "فيديو العلامة", "end_card": "بطاقة النهاية", "sponsor_tag": "وسم الراعي"}


def requirements(rules: dict | None) -> list[dict]:
    """The assets the brief requires on every clip: [{type, quote}], from the typed rule (agents/rules.required_assets) and the
    reader's `assets.logo` item (brief_spec). Forbidden logos are not requirements."""
    from . import brief_wiring

    found = {r["type"]: dict(r) for r in (rules or {}).get("required_assets") or [] if isinstance(r, dict) and r.get("type") in REQUIRED_KINDS}
    spec = brief_wiring.asset_requirements(rules)
    if spec.get("requirement") == "required" and "logo" not in found and "watermark" not in found:
        found["logo"] = {"type": "logo", "quote": None, "type_hint": spec.get("type")}
    return list(found.values())


def missing(conn, campaign_id, rules: dict | None) -> list[str]:
    """Types the brief requires that no attached asset covers (empty when all are covered)."""
    have = {r["kind"] for r in conn.execute("select kind from brand_assets where campaign_id = %s", (campaign_id,)).fetchall()}
    return [r["type"] for r in requirements(rules) if not have.intersection(REQUIRED_KINDS[r["type"]])]


def missing_sentence(types: list[str], lang: str = "en") -> str:
    names = [(NAMES_AR if lang == "ar" else NAMES)[t] for t in types]
    if lang == "ar":
        return f"هذه الحملة تتطلب {' و'.join(names)}. ارفعه من صفحة الحملة."
    joined = " and ".join(names)
    return f"This campaign requires the {joined}. Upload it on the campaign page."


def compliance(requirements_: list[dict], attached: list[dict], applied: list[dict] | None) -> dict:
    """What the quality gate needs: the types still missing from the campaign, and the required attached assets the render did not apply.
    `applied` is render_meta["brand_assets"]; None means the render did not report (an old clip)."""
    have = {a["kind"] for a in attached}
    missing_types = [r["type"] for r in requirements_ if not have.intersection(REQUIRED_KINDS[r["type"]])]
    done = {a["id"] for a in applied or []}
    not_applied = [a["id"] for a in attached if a.get("required") and a["id"] not in done] if applied is not None else []
    return {"required": [r["type"] for r in requirements_], "missing": missing_types, "not_applied": not_applied,
            "missing_names": [NAMES[t] for t in missing_types], "missing_names_ar": [NAMES_AR[t] for t in missing_types]}


# ------------------------------------------------------------------ preview for the campaign page

PREVIEW_WIDTH = 360


def preview(conn, asset_id) -> dict:
    """A transparent PNG of the asset with its current key settings, for the page's live frame. Cached by the settings, so moving the
    sliders makes one small ffmpeg call per distinct value and everything else (corner, size) is drawn by the page itself."""
    import hashlib

    from . import brand_overlay

    row = get(conn, asset_id)
    if not row["file_key"]:
        return {"url": None}
    chain = brand_overlay._key_chain({k: (float(v) if hasattr(v, "as_tuple") else v) for k, v in dict(row).items()})
    tag = hashlib.sha1("|".join(chain).encode()).hexdigest()[:10]
    key = f"brand-assets/{row['campaign_id']}/preview-{asset_id}-{tag}.png"
    out = _storage().path(key)
    if not out.is_file():
        src = _storage().path(row["file_key"])
        info = _stream_info(src)
        duration = float(row["duration_s"] or 0)
        at = 0.0 if row["media_kind"] == "image" else min(duration * 0.4, max(duration - 0.1, 0.0))
        for old in out.parent.glob(f"preview-{asset_id}-*.png"):
            old.unlink(missing_ok=True)
        out.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg.run([*decode_args(info), "-ss", f"{at:.3f}", "-i", str(src), "-frames:v", "1", "-vf",
                    ",".join(["format=rgba", *chain, f"scale={PREVIEW_WIDTH}:-2", "format=rgba"]), str(out)])
    return {"url": _storage().get_signed_url(key)}
