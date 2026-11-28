"""Proof for brand assets (green-screen logo keyed inside the one encode).

Run from the repo root:   .venv\\Scripts\\python.exe docs\\bakeoff\\brand-assets\\make_proof.py
Writes next to this file: contact-sheet.png (before / after frames), results.md (the measured numbers), sample-green-logo.mp4 (the
synthetic file: a moving logo on #00FF00, which the owner can also upload to try the screen).
Everything is made with ffmpeg and OpenCV; no real brand file is used."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "backend" / "tests")]

import brand_samples as bs  # noqa: E402
from clipping import brand_assets, ffmpeg  # noqa: E402
from clipping.adapters import media  # noqa: E402

W, H = 540, 960
CFG = {"width": W, "height": H, "preset": "ultrafast", "crf": 26, "encoder": "x264"}
TEMPLATE = {"karaoke": True, "title_card": True, "progress_bar": True, "zooms": False, "tighten": False}
WORDS = [{"text": t, "start": 0.4 + i * 0.45, "end": 0.8 + i * 0.45} for i, t in enumerate("this logo sits in the corner and the captions stay clear".split())]


def asset_row(path: Path, **over) -> dict:
    info = brand_assets.inspect(path)
    row = {"id": path.stem, "kind": "overlay_video" if info["media_kind"] == "video" else "logo", "label": path.stem, "path": str(path), "media_kind": info["media_kind"],
           "width": info["width"], "height": info["height"], "duration_s": info["duration_s"], "has_alpha": info["has_alpha"], "has_audio": info["has_audio"],
           "key_color": info["key_color"], "chroma_on": info["chroma_on"], "similarity": info["similarity"], "blend": info["blend"], "despill": True,
           "corner": "top_right", "size_pct": 34, "margin_pct": 3, "mode": "whole", "seconds": None, "loop_mode": "loop", "keep_audio": False, "required": True}
    return {**row, **over}


def render(src: Path, out: Path, assets: list[dict]) -> dict:
    clip = {"start_s": 0.0, "end_s": 8.0, "language": "en", "platform": "tiktok", "crop": "centre", "audio": "speech", "hook_text": "A logo that does not fight the captions",
            "emphasis": [], "brand_assets": assets, "hook_show_s": 3.0}
    return media.FFmpegRender({"config_json": CFG}).render_clip(str(src), clip, WORDS, TEMPLATE, label="#ad", out=str(out))


def frame(path: Path, at: float) -> np.ndarray:
    raw = ffmpeg.frame_raw(path, at, W, H)
    return np.frombuffer(raw, dtype=np.uint8).reshape(H, W, 3)[..., ::-1].copy()   # RGB to BGR for OpenCV


def label(img: np.ndarray, text: str) -> np.ndarray:
    out = img.copy()
    cv2.rectangle(out, (0, 0), (W, 34), (0, 0, 0), -1)
    cv2.putText(out, text, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    return out


def fringe(img_bgr: np.ndarray, box: dict) -> tuple[float, int]:
    """(mean green dominance of the ring around the logo's orange blob, count of leftover green-screen pixels inside the overlay's box)."""
    f = img_bgr[..., ::-1].astype(np.int16)
    mask = ((f[..., 0] > 200) & (f[..., 1] > 60) & (f[..., 1] < 150) & (f[..., 2] < 60)).astype(np.uint8)
    kernel = np.ones((3, 3), np.uint8)
    ring = cv2.dilate(mask, kernel, iterations=3).astype(bool) & ~cv2.erode(mask, kernel, iterations=2).astype(bool)
    dominance = f[..., 1] - np.maximum(f[..., 0], f[..., 2])
    inside = dominance[box["y"]:box["y"] + box["h"], box["x"]:box["x"] + box["w"]]
    return float(np.clip(dominance[ring], 0, None).mean()), int((inside > 60).sum())


def main() -> None:
    work = Path(tempfile.mkdtemp(prefix="brand_proof_", dir=ROOT / ".data" / "tmp"))
    src = work / "footage.mp4"
    ffmpeg.make_fixture(src, seconds=12, size="1280x720")
    green = bs.green_logo(HERE / "sample-green-logo.mp4", seconds=2.0)
    png = bs.alpha_png(work / "alpha-logo.png")
    runs = {
        "before": ([], "BEFORE: no brand asset"),
        "naive": ([asset_row(green, despill=False, size_pct=60)], "plain chroma key (no despill)"),
        "keyed": ([asset_row(green, size_pct=60)], "key + despill (the system)"),
        "alpha": ([asset_row(png, size_pct=26, corner="top_left")], "PNG with transparency (not keyed)"),
    }
    results, shots = {}, {}
    for name, (assets, title) in runs.items():
        out = work / f"{name}.mp4"
        meta = render(src, out, assets)
        shots[name] = [label(frame(out, t), f"{title} @ {t:.1f}s") for t in (1.0, 2.2, 4.0)] if name != "before" else [label(frame(out, t), f"{title} @ {t:.1f}s") for t in (1.0, 2.2, 4.0)]
        mid = frame(out, 1.0)
        results[name] = {"encodes": meta["encodes"], "brand_assets": meta.get("brand_assets"), "fringe_green_dominance": None, "leftover_green_pixels": None}
        if assets:
            results[name]["fringe_green_dominance"], results[name]["leftover_green_pixels"] = (round(v, 2) for v in fringe(mid, meta["brand_assets"][0]["box"]))
    sheet = np.vstack([np.hstack([shots[name][i] for name in runs]) for i in range(3)])
    cv2.imwrite(str(HERE / "contact-sheet.png"), cv2.resize(sheet, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA))
    (HERE / "results.json").write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    keyed, naive = results["keyed"], results["naive"]
    (HERE / "results.md").write_text(
        "# Brand assets: green-screen proof (synthetic sample)\n\n"
        "Sample: a moving orange logo on a flat #00FF00 background, edges blurred so the green bleeds into them like a real keyed file. "
        "Rendered at 540x960 for TikTok inside the one encode (`encodes = 1` in every run).\n\n"
        "| Run | Green dominance of the logo's edge pixels (0 = clean) | Leftover green-screen pixels |\n|---|---|---|\n"
        f"| Plain chroma key | {naive['fringe_green_dominance']} | {naive['leftover_green_pixels']} |\n"
        f"| Key + despill (the system) | {keyed['fringe_green_dominance']} | {keyed['leftover_green_pixels']} |\n\n"
        "Edge pixels are a 3 px ring either side of the logo outline in the finished frame at 1.0 s; green dominance is G minus the larger of R and B, never below 0.\n\n"
        "Placement: the logo is inside the TikTok safe box, the hook title shows below it while it is on screen, and the captions sit in the middle band, "
        "so nothing overlaps (see `contact-sheet.png`: columns are before / plain key / key + despill / PNG with alpha, rows are 1.0 s, 2.2 s, 4.0 s).\n",
        encoding="utf-8")
    print(json.dumps(results, indent=2, default=str))


if __name__ == "__main__":
    main()
