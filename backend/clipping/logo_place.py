"""Where a brand logo goes on one clip, how big, and which colour variant: decided per clip from the clip's own picture (P46 item 2).

What the first Joey clips showed: the logo sat mid-frame over the speaker, and the nicotine warning inside it was about 5 px tall, so it could not be
read although the brief says the warning must stay legible. Rules here, all measured, none a guess about one video:
  * legibility: the warning text inside the logo is measured (rows of the logo's alpha channel). On a 1080-wide clip its lines must be at least
    MIN_TEXT_PX tall. A logo whose warning band would need more than MAX_BAND_SHARE of the width is split: the art stays small in a corner and
    the warning band becomes its own strip, wide enough to read, in the free zone between the captions and the platform's buttons.
  * position: the art goes to the corner that overlaps the subject area and the hook band least, inside the platform's safe box.
  * variant: when the logo has a black and a white variant (reference intake keeps both with a tone), the one that contrasts with the picture
    behind the chosen spot is used; the choice and its reason go to the clip details.
Everything here is pure (numbers in, numbers out) except `analyse` (reads the PNG) and `scene_of` (reads a few frames)."""
from __future__ import annotations

from pathlib import Path

MIN_TEXT_PX = 14           # smallest line height of the warning text on a 1080-wide clip (about 1.3 % of the width)
MAX_BAND_SHARE = 0.88      # the warning strip never wider than this share of the frame width
MIN_BAND_SHARE = 0.50
BAND_Y = 0.755             # centre of the warning strip (share of height): under the caption band (to 0.70), above the platform buttons
SUBJECT = (0.22, 0.20, 0.78, 0.64)   # x0, y0, x1, y1 of the area a person or action normally fills, as shares of the frame
LIGHT_BACKDROP = 0.55      # mean luminance (0..1) above which a dark logo is used
SLOTS = ("top_right", "top_left", "bottom_right", "bottom_left")


def analyse(path: str | Path) -> dict | None:
    """The logo's parts from its alpha channel: {"w", "h", "bands": [(y0, y1)], "warning": {"y0", "y1", "x0", "x1", "line_px"} | None}.
    A band is a run of visible rows; bands closer than 3.5 % of the height are one. The warning is the last band when it is wide
    (4:1 or more) and holds text lines; `line_px` is its smallest inner text line height in the logo's own pixels. None for a non-image."""
    try:
        import numpy as np
        from PIL import Image

        im = Image.open(path).convert("RGBA")
    except Exception:
        return None
    a = np.array(im)[:, :, 3] > 40
    h, w = a.shape
    runs, start = [], None
    for y, on in enumerate(a.any(1)):
        if on and start is None:
            start = y
        elif not on and start is not None:
            runs.append([start, y])
            start = None
    if start is not None:
        runs.append([start, h])
    gap, bands = max(int(h * 0.035), 4), []
    for r in runs:
        if bands and r[0] - bands[-1][1] < gap:
            bands[-1][1] = r[1]
        else:
            bands.append(list(r))
    out = {"w": w, "h": h, "bands": [tuple(b) for b in bands], "warning": None}
    if len(bands) >= 2:
        y0, y1 = bands[-1]
        cols = np.where(a[y0:y1].any(0))[0]
        bw, bh = int(cols.max() - cols.min() + 1), y1 - y0
        if bw / max(bh, 1) >= 4:
            inset_y, inset_x = max(int(bh * 0.09), 2), max(int(bw * 0.025), 2)
            inner = a[y0 + inset_y:y1 - inset_y, cols.min() + inset_x:cols.max() + 1 - inset_x]
            lines, s = [], None
            for y, on in enumerate(inner.any(1)):
                if on and s is None:
                    s = y
                elif not on and s is not None:
                    lines.append(y - s)
                    s = None
            if s is not None:
                lines.append(len(inner) - s)
            lines = [n for n in lines if n >= 4]
            if lines:
                out["warning"] = {"y0": int(y0), "y1": int(y1), "x0": int(cols.min()), "x1": int(cols.max() + 1), "line_px": int(min(lines))}
    return out


def text_px(warning: dict, band_width_px: float) -> float:
    """The warning's smallest text line, in pixels, when its band is drawn `band_width_px` wide."""
    return warning["line_px"] * band_width_px / max(warning["x1"] - warning["x0"], 1)


def pick_variant(variants: list[dict], luma: float | None) -> tuple[dict | None, str]:
    """(variant, reason). `variants` = [{"tone": "dark" | "light" | "unknown", ...}]: the one whose tone contrasts with the backdrop luminance."""
    tones = {v.get("tone"): v for v in variants or [] if v.get("tone") in ("dark", "light")}
    if luma is None or len(tones) < 2:
        return None, "one logo file, no colour choice"
    want = "dark" if luma >= LIGHT_BACKDROP else "light"
    return tones[want], f"{want} logo, because the picture behind it is {'bright' if want == 'dark' else 'dark'} (brightness {luma:.2f})"


def _overlap(a, b) -> float:
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(w, 0) * max(h, 0)


def choose_slot(art_w: int, art_h: int, width: int, height: int, safe: tuple[int, int, int, int], avoid: list[tuple[float, float, float, float]],
                prefer: str, margin: int) -> tuple[str, tuple[int, int]]:
    """The corner of the safe box whose logo rectangle overlaps the `avoid` areas (shares of the frame: subject, hook band, caption band)
    least; the preferred corner wins a tie."""
    left, top, right, bottom = safe
    spots = {"top_right": (right - margin - art_w, top + margin), "top_left": (left + margin, top + margin),
             "bottom_right": (right - margin - art_w, bottom - margin - art_h),
             "bottom_left": (left + margin, bottom - margin - art_h)}
    zones = [(x0 * width, y0 * height, x1 * width, y1 * height) for x0, y0, x1, y1 in avoid]
    best, best_cost = prefer if prefer in spots else "top_right", None
    for name in [prefer, *SLOTS]:
        if name not in spots:
            continue
        x, y = spots[name]
        box = (x, y, x + art_w, y + art_h)
        cost = sum(_overlap(box, z) for z in zones) / max(art_w * art_h, 1)
        if best_cost is None or cost < best_cost - 0.1:    # the preferred corner keeps a near tie
            best, best_cost = name, cost
    return best, spots[best]


def plan(info: dict | None, asset: dict, width: int, height: int, safe: tuple[int, int, int, int], avoid: list[tuple[float, float, float, float]],
         luma_at) -> dict:
    """The placement of one logo. `info` is `analyse()` of its file; `luma_at(box)` gives the mean luminance (0..1) behind a pixel box
    (x0, y0, x1, y1), or None when the clip's picture is not known. Returns {"parts": [{"crop": (x, y, w, h) | None, "box": {x, y, w, h}}],
    "slot", "notes": [...], "text_px", "split"}; `parts` is empty when the file cannot be analysed (the caller then uses the old placement)."""
    if not info or not info.get("bands"):
        return {"parts": [], "slot": None, "notes": [], "text_px": None, "split": False}
    scale_w = width / 1080
    notes: list[str] = []
    warn = info["warning"]
    margin = int(width * asset.get("margin_pct", 4) / 100)
    want_w = width * asset.get("size_pct", 22) / 100
    parts: list[dict] = []
    achieved = None
    if warn:
        top_h = warn["y0"]
        art_crop = (0, 0, info["w"], max(top_h, 1))
        art_w = int(want_w)
        art_h = int(art_w * art_crop[3] / art_crop[2])
        needed = MIN_TEXT_PX * scale_w * (warn["x1"] - warn["x0"]) / warn["line_px"]          # band width that makes the text legible
        fits_whole = needed <= want_w * (warn["x1"] - warn["x0"]) / info["w"] and needed <= MAX_BAND_SHARE * width
        if fits_whole:                                                                         # the logo is already big enough as one piece
            art_crop, art_w, art_h = None, int(want_w), int(want_w * info["h"] / info["w"])
            achieved = text_px(warn, art_w * (warn["x1"] - warn["x0"]) / info["w"])
        else:
            band_w = int(min(max(needed, MIN_BAND_SHARE * width), MAX_BAND_SHARE * width))
            band_h = int(band_w * (warn["y1"] - warn["y0"]) / (warn["x1"] - warn["x0"]))
            bx = (width - band_w) // 2
            by = int(height * BAND_Y - band_h / 2)
            achieved = text_px(warn, band_w)
            parts.append({"crop": (warn["x0"], warn["y0"], warn["x1"] - warn["x0"], warn["y1"] - warn["y0"]),
                          "box": {"x": bx, "y": by, "w": band_w, "h": band_h}, "role": "warning"})
            notes.append(f"The warning text is shown as its own strip ({achieved / scale_w:.0f} px tall text on a 1080 px clip) because inside the logo it would be about "
                         f"{text_px(warn, want_w * (warn['x1'] - warn['x0']) / info['w']) / scale_w:.0f} px")
        avoid = [*avoid, (bx / width, by / height, (bx + band_w) / width, (by + band_h) / height)] if not fits_whole else avoid
    else:
        art_crop, art_w = None, int(want_w)
        art_h = int(art_w * info["h"] / info["w"])
    slot, (x, y) = choose_slot(art_w, art_h, width, height, safe, avoid, asset.get("corner", "top_right"), margin)
    parts.insert(0, {"crop": art_crop, "box": {"x": int(x), "y": int(y), "w": art_w, "h": art_h}, "role": "logo"})
    notes.insert(0, f"Logo in the {slot.replace('_', ' ')} corner, clear of the subject area and the captions")
    luma = luma_at((x, y, x + art_w, y + art_h)) if luma_at else None
    return {"parts": parts, "slot": slot, "notes": notes, "text_px": None if achieved is None else round(achieved / scale_w, 1), "split": len(parts) > 1,
            "luma": None if luma is None else round(luma, 3)}


def scene_of(src: Path, start: float, end: float, out_w: int, out_h: int, focus_x: float | None):
    """A coarse luminance picture of how the clip looks after the 9:16 crop: 3 frames across the clip, each reduced to a 18 x 32 grid,
    averaged. Returns a callable `luma_at(box)` for plan(), or None when no frame could be read."""
    import numpy as np

    from . import ffmpeg

    grids = []
    for frac in (0.2, 0.5, 0.8):
        raw = ffmpeg.frame_raw(src, start + (end - start) * frac, 320, 180, "gray")
        if raw is None:
            continue
        g = np.frombuffer(raw, dtype=np.uint8).reshape(180, 320).astype(np.float32) / 255.0
        cw = int(round(180 * out_w / out_h))
        x0 = int(min(max((focus_x if focus_x is not None else 0.5) * 320 - cw / 2, 0), 320 - cw))
        crop = g[:, x0:x0 + cw]
        grids.append(crop)
    if not grids:
        return None
    mean = np.mean(grids, axis=0)

    def luma_at(box) -> float:
        h, w = mean.shape
        x0, y0 = int(max(box[0], 0) / out_w * w), int(max(box[1], 0) / out_h * h)
        x1, y1 = max(int(box[2] / out_w * w), x0 + 1), max(int(box[3] / out_h * h), y0 + 1)
        return float(mean[y0:y1, x0:x1].mean())

    return luma_at
