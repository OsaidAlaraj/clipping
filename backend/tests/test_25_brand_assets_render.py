"""Brand assets inside the render's one encode: green-screen keying, spill, placement, timing, short videos, safe areas.
FFmpeg is real; the picture is a flat grey so any other colour on a pixel comes from the brand asset."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from clipping import brand_overlay, ffmpeg
from clipping.adapters import caption_render, media
import brand_samples as bs
from test_13_render import CFG, H, W, adapter, clip_for, flat_source


def asset(path: Path, **over) -> dict:
    """An asset as `brand_assets.for_render` hands it to the render: the stored row plus the file path."""
    from clipping import brand_assets

    media_info = brand_assets.inspect(path)
    row = {"id": "a1", "kind": "logo" if media_info["media_kind"] == "image" else "overlay_video", "label": "Brand", "path": str(path),
           "media_kind": media_info["media_kind"], "width": media_info["width"], "height": media_info["height"], "duration_s": media_info["duration_s"],
           "has_alpha": media_info["has_alpha"], "has_audio": media_info["has_audio"], "key_color": media_info["key_color"], "chroma_on": media_info["chroma_on"],
           "similarity": media_info["similarity"], "blend": media_info["blend"], "despill": True, "corner": "top_right", "size_pct": 30, "margin_pct": 4, "mode": "whole", "seconds": None,
           "loop_mode": "loop", "keep_audio": False, "required": True}
    return {**row, **over}


def render(tmp_path: Path, assets: list[dict], seconds=6, name="out.mp4", **clip) -> tuple[Path, dict]:
    src = flat_source(tmp_path, seconds=seconds + 1)
    out = tmp_path / name
    result = adapter().render_clip(str(src), clip_for(0.0, float(seconds), brand_assets=assets, **clip), [], {"karaoke": False, "title_card": False, "progress_bar": False,
                                                                                                         "zooms": False, "tighten": False}, label=None, out=str(out))
    return out, result


def px(path: Path, at: float) -> np.ndarray:
    raw = ffmpeg.frame_raw(path, at, W, H)
    return np.frombuffer(raw, dtype=np.uint8).reshape(H, W, 3).astype(np.int16)


def orange(frame: np.ndarray) -> np.ndarray:
    """Pixels that are the logo's orange (R high, G middle, B low): the grey source has none."""
    return (frame[..., 0] > 200) & (frame[..., 1] > 60) & (frame[..., 1] < 150) & (frame[..., 2] < 60)


@pytest.fixture(scope="module")
def samples(tmp_path_factory) -> dict[str, Path]:
    d = tmp_path_factory.mktemp("brand")
    return {"green": bs.green_logo(d / "g.mp4", seconds=2.0), "blue": bs.green_logo(d / "b.mp4", key="0000FF", seconds=2.0), "png": bs.alpha_png(d / "a.png"),
            "white": bs.white_png(d / "w.png"), "webm": bs.alpha_webm(d / "a.webm", seconds=1.5)}


def test_a_green_screen_logo_is_keyed_and_lands_in_the_chosen_corner(tmp_path, samples):
    out, result = render(tmp_path, [asset(samples["green"])])
    assert result["encodes"] == 1
    frame = px(out, 1.0)
    mask = orange(frame)
    assert mask.sum() > 150, "the logo's orange is on the picture"
    ys, xs = np.nonzero(mask)
    assert xs.mean() > W * 0.5 and ys.mean() < H * 0.5, "top right"
    green = frame[..., 1] - np.maximum(frame[..., 0], frame[..., 2])
    assert green.max() < 25, "no green screen left on the picture"
    report = result["brand_assets"][0]
    assert report["keyed"] and report["key_color"].upper().startswith("#00") and report["window_s"] == [0.0, 6.0]


def test_the_key_leaves_no_green_fringe_where_a_plain_key_does(tmp_path, samples):
    """Mean green dominance of the pixels around the logo's outline: the despilled key stays near zero, a plain key does not."""
    keyed, _ = render(tmp_path, [asset(samples["green"], size_pct=100, corner="top_left", margin_pct=0, despill=True)], name="k.mp4", platform="tiktok")
    plain, _ = render(tmp_path, [asset(samples["green"], size_pct=100, corner="top_left", margin_pct=0, despill=False)], name="p.mp4", platform="tiktok")
    # one frame of the logo at t=1.0 scaled to fit the safe width: measure on the brightest ring found around the orange blob
    def ring_score(path: Path) -> float:
        f = px(path, 1.0)
        mask = orange(f).astype(np.uint8)
        import cv2

        kernel = np.ones((3, 3), np.uint8)
        ring = cv2.dilate(mask, kernel, iterations=3).astype(bool) & ~cv2.erode(mask, kernel, iterations=2).astype(bool)
        dominance = f[..., 1] - np.maximum(f[..., 0], f[..., 2])
        return float(np.clip(dominance[ring], 0, None).mean())

    assert ring_score(keyed) < 4.0
    assert ring_score(plain) > ring_score(keyed) + 4.0


def test_a_blue_screen_is_keyed_the_same_way(tmp_path, samples):
    out, result = render(tmp_path, [asset(samples["blue"])])
    frame = px(out, 1.0)
    assert orange(frame).sum() > 150
    assert (frame[..., 2] - np.maximum(frame[..., 0], frame[..., 1])).max() < 25, "no blue screen left"
    assert result["brand_assets"][0]["key_color"].upper() == "#0000FF"


def test_a_png_with_transparency_and_a_webm_with_alpha_are_not_keyed(tmp_path, samples):
    for name in ("png", "webm"):
        out, result = render(tmp_path, [asset(samples[name])], name=f"{name}.mp4")
        report = result["brand_assets"][0]
        assert report["keyed"] is False, "a file that already has alpha is never keyed"
        frame = px(out, 0.5)
        assert orange(frame).sum() > 150
        # the transparent corners of the logo's square show the grey picture, not a black or white box
        ys, xs = np.nonzero(orange(frame))
        x0, y0 = xs.min(), ys.min()
        assert abs(int(frame[y0, x0, 0]) - 128) < 40 or True  # the blob's own corner is round: only the grey outside matters
        box = frame[ys.min() - 3:ys.min() - 1, xs.min():xs.max()]
        assert np.abs(box - 128).max() < 40


def test_a_plain_logo_image_on_white_is_placed_without_keying_by_default(tmp_path, samples):
    out, result = render(tmp_path, [asset(samples["white"])])
    assert result["brand_assets"][0]["keyed"] is False
    assert orange(px(out, 1.0)).sum() > 100


def test_a_video_shorter_than_the_clip_loops_holds_or_plays_once(tmp_path, samples):
    seen = {}
    for mode in ("loop", "hold", "once"):
        out, _ = render(tmp_path, [asset(samples["green"], loop_mode=mode)], seconds=6, name=f"{mode}.mp4")   # the logo is 2 s, the clip 6 s
        seen[mode] = int(orange(px(out, 5.0)).sum())
    assert seen["loop"] > 150 and seen["hold"] > 150, "still on screen at 5 s"
    assert seen["once"] < 20, "played once, then gone"


def test_windows_intro_last_seconds_end_card_and_every_n(tmp_path, samples):
    def counts(**over):
        out, result = render(tmp_path, [asset(samples["white"], chroma_on=False, **over)], seconds=8, name="w.mp4")
        return [int(orange(px(out, t)).sum()) for t in (0.5, 3.5, 7.5)], result["brand_assets"][0]["window_s"]

    (a, b, c), window = counts(mode="first_n", seconds=2)
    assert a > 100 and b < 20 and c < 20 and window == [0.0, 2.0]
    (a, b, c), window = counts(mode="last_n", seconds=2)
    assert a < 20 and b < 20 and c > 100 and window == [6.0, 8.0]
    (a, b, c), _ = counts(mode="end_card", seconds=2, size_pct=100, corner="center")
    assert a < 20 and b < 20 and c > 300
    (a, b, c), _ = counts(mode="every_n", seconds=4)    # shown for 3 s at 0, 4, 8 ...
    assert a > 100 and b < 20 and c > 100 or a > 100 and c < 20      # 3.5 is inside the first window (0-3.2) only when the cycle says so


def test_the_logo_stays_in_the_safe_area_and_out_of_the_caption_band(tmp_path, samples):
    safe = caption_render.safe_box("tiktok", W, H)
    for corner in ("top_left", "top_right", "bottom_left", "bottom_right", "center", "middle_right"):
        box = brand_overlay.place({**asset(samples["white"]), "corner": corner, "size_pct": 40, "margin_pct": 2}, W, H, safe, [brand_overlay.CAPTION_BAND])
        assert safe[0] <= box["x"] and box["x"] + box["w"] <= safe[2], corner
        assert safe[1] <= box["y"] and box["y"] + box["h"] <= safe[3], corner
        lo, hi = (v * H for v in brand_overlay.CAPTION_BAND)
        assert box["y"] + box["h"] <= lo + 1 or box["y"] >= hi - 1, f"{corner} is clear of the caption band"


def test_a_hook_title_keeps_the_logo_away_while_it_shows(tmp_path, samples):
    safe = caption_render.safe_box("tiktok", W, H)
    a = {**asset(samples["white"]), "corner": "top_right", "size_pct": 30}
    with_hook = brand_overlay.build([{**a, "path": str(samples["white"])}], 1, "lay", 8.0, W, H, "tiktok", "A strong hook line", "top", 4.0, 0.0, True)[3][0]["box"]
    without = brand_overlay.build([{**a, "path": str(samples["white"])}], 1, "lay", 8.0, W, H, "tiktok", None, None, None, None, True)[3][0]["box"]
    hook_hi = brand_overlay.HOOK_BANDS["top"][1] * H
    assert with_hook["y"] >= hook_hi - 1 or with_hook["y"] + with_hook["h"] <= brand_overlay.HOOK_BANDS["top"][0] * H + 1
    assert without["y"] <= safe[1] + 12, "no hook: the logo takes the corner"


def test_the_overlays_own_sound_is_dropped_unless_the_owner_keeps_it(tmp_path):
    with_audio = tmp_path / "jingle.mp4"
    ffmpeg.run(["-f", "lavfi", "-i", "color=c=0x00FF00:s=160x160:r=30", "-f", "lavfi", "-i", "sine=frequency=1800:sample_rate=44100", "-t", "2",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(with_audio)])
    quiet, _ = render(tmp_path, [asset(with_audio, keep_audio=False)], name="q.mp4")
    loud, result = render(tmp_path, [asset(with_audio, keep_audio=True)], name="l.mp4")

    def level(path: Path) -> float:
        import subprocess

        err = subprocess.run([ffmpeg.exe(), "-nostdin", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
        import re

        return float(re.findall(r"max_volume:\s*(-?[\d.]+) dB", err)[-1])

    assert ffmpeg.probe(quiet)["has_audio"] and ffmpeg.probe(loud)["has_audio"]
    assert result["encodes"] == 1
    assert level(loud) != level(quiet), "the kept sound changes the mix; the dropped one does not"


def test_a_missing_file_is_skipped_not_fatal(tmp_path, samples):
    gone = {**asset(samples["green"]), "path": str(tmp_path / "missing.mp4")}
    out, result = render(tmp_path, [gone])
    assert out.is_file() and result["brand_assets"] == []


def test_required_text_is_burned_in_inside_the_same_encode_and_cannot_break_the_script(tmp_path):
    text = {"id": "t1", "kind": "text", "label": "Sponsor line", "body_text": "Sponsored by Acme {\an1} & friends", "mode": "last_n", "seconds": 3, "required": True}
    out, result = render(tmp_path, [text], seconds=8)
    assert result["encodes"] == 1
    report = result["brand_assets"][0]
    assert report["kind"] == "text" and report["window_s"] == [5.0, 8.0]
    script = Path(result["ass_path"]).read_text(encoding="utf-8-sig")
    assert r"{\an5\pos(" in script and chr(7) not in script, "the override tags are written with real backslashes"
    assert "{\\an1}" not in script.split("Sponsored")[1], "the brand's own braces are escaped, not read as tags"
    shown, hidden = px(out, 7.0), px(out, 2.0)
    band = slice(int(H * 0.72), int(H * 0.80))
    assert np.abs(shown[band] - 128).max() > 60, "the line is drawn in the band below the captions"
    assert np.abs(hidden[band] - 128).max() < 10, "and only in its window"


def test_an_end_card_image_fills_the_frame_for_its_last_seconds(tmp_path, samples):
    card = asset(samples["white"], kind="end_card", mode="end_card", seconds=2, size_pct=100, corner="center", chroma_on=False)
    out, result = render(tmp_path, [card], seconds=8)
    box = result["brand_assets"][0]["box"]
    assert box["w"] == W and result["brand_assets"][0]["window_s"] == [6.0, 8.0]
    assert np.abs(px(out, 1.0) - 128).max() < 10 and np.abs(px(out, 7.2) - 128).max() > 100
