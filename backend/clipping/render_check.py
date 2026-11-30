"""Render self-check: look at a few frames of the finished clip and say plainly what looks wrong. It only reports; it never blocks.
Cheap on purpose (five small gray frames and, for face-following crops, the face detector the render already uses): no model call.
Flags: empty_frame (almost no detail), edge_text (strong detail pressed against the left or right edge, like cut-off text),
subject_missing (the crop follows a speaker but no face shows in any sampled frame)."""
from __future__ import annotations

import logging
from pathlib import Path

from . import ffmpeg

log = logging.getLogger("clipping")
W, H = 108, 192
POINTS = (0.1, 0.3, 0.5, 0.7, 0.9)
EMPTY_DETAIL = 2.0          # mean absolute gradient (0..255) below this is a frame with almost nothing in it
EDGE_BAND = 3               # pixel columns at each side
EDGE_RATIO = 3.0            # edge band detail vs the frame's own, and at least EDGE_MIN of the band pixels are strong
EDGE_MIN = 0.35
FACE_CROPS = ("follow_speaker", "facecam_over_game")
MESSAGES = {"empty_frame": "Part of this clip is almost an empty picture.",
            "edge_text": "Something with sharp detail, maybe text, is cut off at the side of the picture.",
            "subject_missing": "No face shows in the sampled frames, so the main subject may be out of frame."}


def _detail(pixels: bytes):
    import numpy as np
    img = np.frombuffer(pixels, dtype=np.uint8).reshape(H, W).astype(np.int16)
    gx, gy = np.abs(np.diff(img, axis=1)), np.abs(np.diff(img, axis=0))
    return img, gx, gy


def analyse_frame(pixels: bytes) -> list[str]:
    """Flags for one gray frame (W x H raw bytes)."""
    import numpy as np
    _img, gx, gy = _detail(pixels)
    mean = (gx.mean() + gy.mean()) / 2
    if mean < EMPTY_DETAIL:
        return ["empty_frame"]
    flags = []
    for band in (gx[:, :EDGE_BAND], gx[:, -EDGE_BAND:]):
        if band.mean() > EDGE_RATIO * max(gx.mean(), 1.0) and (band > 40).mean() >= EDGE_MIN:
            flags.append("edge_text")
            break
    return flags


def _has_face(pixels_rgb: bytes, w: int, h: int) -> bool:
    import cv2
    import numpy as np
    from . import faces
    det = faces._load()
    frame = cv2.cvtColor(np.frombuffer(pixels_rgb, dtype=np.uint8).reshape(h, w, 3), cv2.COLOR_RGB2BGR)
    det.setInputSize((w, h))
    try:
        found = det.detect(frame)[1]
    finally:
        det.setInputSize((faces.FRAME_W, faces.FRAME_H))      # the detector is shared with face tracking: give it back as found
    return found is not None and len(found) > 0


def check(path: Path, duration_s: float, crop: str | None = None) -> dict:
    """{"flags": [{"code", "message", "at_s"}], "frames": n}. Never raises."""
    flags, frames, faces_seen, tried_faces = [], 0, 0, 0
    try:
        for share in POINTS:
            at = round(duration_s * share, 2)
            gray = ffmpeg.frame_raw(path, at, W, H, "gray")
            if gray is None:
                continue
            frames += 1
            for code in analyse_frame(gray):
                if not any(f["code"] == code for f in flags):
                    flags.append({"code": code, "message": MESSAGES[code], "at_s": at})
            if crop in FACE_CROPS:
                rgb = ffmpeg.frame_raw(path, at, 216, 384, "rgb24")
                if rgb is not None:
                    tried_faces += 1
                    faces_seen += _has_face(rgb, 216, 384)
        if tried_faces >= 3 and faces_seen == 0:
            flags.append({"code": "subject_missing", "message": MESSAGES["subject_missing"], "at_s": None})
    except Exception as exc:    # a check must never stop a render
        log.warning("render self-check failed: %r", exc)
    return {"flags": flags, "frames": frames}
