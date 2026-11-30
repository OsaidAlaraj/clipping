"""Sponsor and ad cards inside a source video, found before a clip is cut so a warning is never sliced by the vertical crop.

Found by R2 on the Joey video (docs/research/engine-oss.md section 4, P46 item 3): the sponsor's own "WARNING" strip, its URL bar and the end card ended up
inside two clips and the 9:16 crop cut the text in half, which is a compliance risk. Three cheap pixel rules on one frame every 2 s
(no model), on a 640x360 grey picture:
  strip     the top 12 % is near white (> 85 % of its pixels) with some dark text in it: a warning strip
  bar       the bottom 12 % is near black (> 80 %) with some white text in it: a URL / "visit" bar
  end card  the whole frame is mostly black (> 75 %)
A run of at least two flagged frames is a span; a single flagged frame is a bright sky or a flash and is ignored.
Measured on the Joey video (tuned on it, so generalisation is only checked on the other kept sources: no false spans there).

`plan()` turns the spans into a decision for one clip window: keep, trim to the clean part, crop the source between the bars (the picture
inside the strips is kept, the strips are not), or set aside when most of the window is the card."""
from __future__ import annotations

import json
from pathlib import Path

from . import config, ffmpeg

STEP_S = 2.0
FRAME_W, FRAME_H = 640, 360
TOP, BOTTOM = 0.12, 0.88            # the strip and the bar sit in the outer 12 % of the height
MIN_RUN = 2                         # flagged frames in a row that make a span
MAX_GAP = 1                         # one clean frame inside a run does not end it
VERSION = "sponsor-v2"
END_CARD_S = 12.0                   # a mostly-black frame is an end card only in the last seconds of the source
BAND = (TOP, BOTTOM)                # the part of the source height kept when the strips are cropped away
MOSTLY = 0.6                        # a window this much sponsor card is set aside, not trimmed
TOO_MUCH = 0.4                      # ... and so is one that cannot be trimmed to min_len and has this much of it


def flags(gray) -> tuple[bool, bool, bool]:
    """(warning strip, url bar, mostly-black frame) of one grey frame (rows x cols, uint8). Only the strip AND the bar together make a
    sponsor card: a dark stage or a night shot has a black bottom with a watermark in it (the second video this was tried on, a stand-up
    show, gave 44 false spans when either one was enough); a black frame counts only in the last seconds (see `scan`)."""
    h = gray.shape[0]
    top, bot = gray[:int(TOP * h)], gray[int(BOTTOM * h):]
    warn = (top > 225).mean() > 0.85 and (top < 90).mean() > 0.01
    bar = (bot < 25).mean() > 0.8 and (bot > 200).mean() > 0.02
    end = (gray < 25).mean() > 0.75
    return bool(warn), bool(bar), bool(end)


def is_card(f: tuple[bool, bool, bool], seconds: float, duration_s: float) -> bool:
    warn, bar, black = f
    return (warn and bar) or (black and seconds >= duration_s - END_CARD_S)


def spans_from(flagged: list[bool], step_s: float = STEP_S) -> list[dict]:
    """Runs of flagged frames (at least MIN_RUN, a gap of MAX_GAP clean frames allowed inside) as [{"start", "end"}] in seconds."""
    runs: list[tuple[int, int]] = []
    first = last = None
    for i, on in enumerate(flagged):
        if on:
            first = i if first is None else first
            last = i
        elif first is not None and i - last > MAX_GAP:
            runs.append((first, last))
            first = last = None
    if first is not None:
        runs.append((first, last))
    return [{"start": round(a * step_s, 2), "end": round((b + 1) * step_s, 2)} for a, b in runs if b - a + 1 >= MIN_RUN]


def scan(path: Path, file_hash: str, duration_s: float) -> dict:
    """The sponsor spans of a source ({"spans": [...], "step_s", "seconds"}), `duration_s` long; read from the cache when this file was scanned before.
    Keyframes only (the grid repeats the last keyframe), so a 4K source costs a fraction of a full decode."""
    import time

    import numpy as np

    cache = config.data_dir() / "cache" / "sponsor_cards"
    cache.mkdir(parents=True, exist_ok=True)
    key = cache / f"{file_hash[:32]}-{VERSION}.json"
    if key.exists():
        return json.loads(key.read_text(encoding="utf-8"))
    t0 = time.perf_counter()
    flagged: list[bool] = []
    size = FRAME_W * FRAME_H
    data = b""
    if ffmpeg.probe(path).get("width") is not None:
        for piece in ffmpeg._stream(["-skip_frame", "nokey", "-i", str(path), "-an", "-sn", "-vf",
                                     f"fps=1/{STEP_S:g},scale={FRAME_W}:{FRAME_H}:flags=fast_bilinear,format=gray", "-f", "rawvideo"], size):
            data += piece
            while len(data) >= size:
                flagged.append(is_card(flags(np.frombuffer(data[:size], dtype=np.uint8).reshape(FRAME_H, FRAME_W)), len(flagged) * STEP_S, duration_s))
                data = data[size:]
    out = {"spans": spans_from(flagged), "step_s": STEP_S, "frames": len(flagged), "seconds": round(time.perf_counter() - t0, 1)}
    key.write_text(json.dumps(out), encoding="utf-8")
    return out


def plan(spans: list[dict], start: float, end: float, min_len: float) -> dict:
    """What to do with the window [start, end]: {"action", "start", "end", "sponsor_s", "note", "alert"}.
    keep      no span touches it
    trim      an edge of the window is inside a span, so it is cut back to the clean part (when that is still min_len long)
    crop      a span sits inside what is kept: the source is cropped between the bars (BAND) before the 9:16 reframe; `alert` is set
              when the clean part was too short to trim to and the clip keeps some of the card
    set_aside most of the window is the card (MOSTLY), or trimming leaves less than min_len and the card is a big part of it"""
    inside = [(max(s["start"], start), min(s["end"], end)) for s in spans if s["end"] > start and s["start"] < end]
    inside = [(a, b) for a, b in inside if b - a > 0.01]
    total = sum(b - a for a, b in inside)
    share = total / max(end - start, 1e-9)
    result = {"action": "keep", "start": start, "end": end, "sponsor_s": round(total, 2), "note": None, "alert": False}
    if not inside:
        return result
    if share >= MOSTLY:
        return {**result, "action": "set_aside", "note": f"{total:.0f} s of it is the source's own sponsor card"}
    new_start, new_end = start, end
    for a, b in inside:                                   # an edge inside a span moves to the span's far side
        if a <= new_start + 0.01:
            new_start = max(new_start, b)
        if b >= new_end - 0.01:
            new_end = min(new_end, a)
    if new_end - new_start < min_len:                     # trimming leaves too little
        if share >= TOO_MUCH:
            return {**result, "action": "set_aside", "note": f"only {max(new_end - new_start, 0):.0f} s is clean of the source's sponsor card"}
        return {**result, "action": "crop", "alert": True,
                "note": f"{total:.0f} s of the source's sponsor card is still in it (the clean part is too short to trim to); the source is cropped between the bars"}
    changed = (new_start, new_end) != (start, end)
    inner = [(a, b) for a, b in inside if a > new_start + 0.01 and b < new_end - 0.01]
    removed = (new_start - start) + (end - new_end)
    note = f"cut back to the clean part ({removed:.1f} s of the source's sponsor card removed)" if changed else None
    if inner:
        tail = "the source is cropped between the bars so a warning is never sliced"
        return {**result, "action": "crop", "start": round(new_start, 3), "end": round(new_end, 3), "note": f"{note}; {tail}" if note else tail}
    return {**result, "action": "trim" if changed else "keep", "start": round(new_start, 3), "end": round(new_end, 3), "note": note}
