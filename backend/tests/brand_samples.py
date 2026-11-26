"""Synthetic brand assets for tests and the proof sheet: a moving logo on a solid colour, an alpha PNG, a VP9 WebM with alpha.
Everything is made with ffmpeg; no real brand file is needed."""
from __future__ import annotations

from pathlib import Path

from clipping import ffmpeg

LOGO = "0xFF6A00"          # orange: no green or blue to confuse the fringe measurement


def _logo_source(seconds: float, size: int = 120) -> str:
    return f"color=c={LOGO}:s={size}x{size}:r=30:d={seconds},drawbox=x={size // 4}:y={size // 4}:w={size // 2}:h={size // 2}:c=white:t=fill,format=rgba"


def green_logo(path: Path, key: str = "00FF00", seconds: float = 2.0, size: tuple[int, int] = (480, 270), blur: float = 1.6) -> Path:
    """A logo that drifts across a flat `key` background; the blur gives the edge the same colour bleed a real keyed file has."""
    ffmpeg.run(["-f", "lavfi", "-i", f"color=c=0x{key}:s={size[0]}x{size[1]}:r=30:d={seconds}", "-f", "lavfi", "-i", _logo_source(seconds),
                "-filter_complex", f"[0][1]overlay=x='30+t*90':y='60+20*sin(t*4)',gblur=sigma={blur},format=yuv420p",
                "-c:v", "libx264", "-crf", "14", "-preset", "ultrafast", str(path)])
    return path


def logo_box(t: float, size: int = 120) -> tuple[int, int, int, int]:
    """(x, y, w, h) of the logo inside green_logo()'s frame at time t."""
    import math

    return int(30 + t * 90), int(60 + 20 * math.sin(t * 4)), size, size


def alpha_png(path: Path, size: int = 200) -> Path:
    """A round logo on real transparency."""
    c = size // 2
    ffmpeg.run(["-f", "lavfi", "-i", f"color=c={LOGO}:s={size}x{size},format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lt(hypot(X-{c},Y-{c}),{c - 10}),255,0)'",
                "-frames:v", "1", str(path)])
    return path


def white_png(path: Path, size: int = 200) -> Path:
    """A logo on an opaque white background (not a green screen)."""
    ffmpeg.run(["-f", "lavfi", "-i", f"color=c=white:s={size}x{size},drawbox=x=40:y=40:w=120:h=120:c={LOGO}:t=fill", "-frames:v", "1", str(path)])
    return path


def alpha_webm(path: Path, seconds: float = 1.5, size: int = 160) -> Path:
    """A VP9 WebM that keeps its alpha plane."""
    c = size // 2
    ffmpeg.run(["-f", "lavfi", "-i", f"color=c={LOGO}:s={size}x{size}:r=30:d={seconds},format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lt(hypot(X-{c},Y-{c}),{c - 8}),255,0)'",
                "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", "-b:v", "1M", str(path)])
    return path


def edge_green(frame, box: tuple[int, int, int, int], width: int = 3) -> float:
    """Mean green dominance (G minus the larger of R and B, never below 0) of the pixels in a ring `width` px either side of the logo's
    outline. A clean key is near 0; a naive key leaves the green bleed in the ring."""
    import cv2
    import numpy as np

    h, w = frame.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    x, y, bw, bh = box
    mask[max(y, 0):y + bh, max(x, 0):x + bw] = 1
    kernel = np.ones((3, 3), np.uint8)
    ring = cv2.dilate(mask, kernel, iterations=width).astype(bool) & ~cv2.erode(mask, kernel, iterations=width).astype(bool)
    f = frame.astype(np.int16)
    dominance = f[..., 1] - np.maximum(f[..., 0], f[..., 2])
    return float(np.clip(dominance[ring], 0, None).mean())
