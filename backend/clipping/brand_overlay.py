"""Brand assets inside the render's one encode: the filters and extra inputs that lay a brand's logo, overlay video or end card on a clip.

`build()` turns the campaign's stored assets into (extra ffmpeg inputs, filter-graph text, applied-report). The graph text goes between the
reframe/zoom/tighten chain and the caption burn-in, so captions and the hook title are drawn on top of the brand picture and the clip is
still encoded exactly once. Placement stays inside the platform's safe box (caption_render.SAFE) and out of the hook and caption bands."""
from __future__ import annotations

from pathlib import Path

CAPTION_BAND = (0.46, 0.70)                     # share of the height: the lower caption block (centre 0.58 / 0.60, two lines, a pad)
HOOK_BANDS = {"top": (0.08, 0.26), "middle": (0.42, 0.58), "bottom": (0.54, 0.70)}
DEFAULT_SHOW_S = 3.0                            # how long a still image is shown in intro / every-N modes
FPS = 30


def _even(n: float) -> int:
    return max(2, int(round(n / 2)) * 2)


def window(asset: dict, duration: float) -> tuple[float, float]:
    """(start, end) in the clip's own seconds for the first time the asset is on screen."""
    mode, n = asset["mode"], asset.get("seconds")
    shown = float(n) if n else float(asset.get("duration_s") or DEFAULT_SHOW_S)
    if mode == "whole":
        return 0.0, duration
    if mode in ("intro", "first_n"):
        return 0.0, min(shown, duration)
    if mode in ("end_card", "last_n"):
        return max(duration - shown, 0.0), duration
    return 0.0, min(float(asset.get("duration_s") or DEFAULT_SHOW_S), float(n or DEFAULT_SHOW_S), duration)   # every_n: the length of one showing


def enable_expr(asset: dict, duration: float) -> str | None:
    start, end = window(asset, duration)
    if asset["mode"] == "whole":
        return None
    if asset["mode"] == "every_n":
        every = max(float(asset.get("seconds") or DEFAULT_SHOW_S), 1.0)
        show = min(float(asset.get("duration_s") or DEFAULT_SHOW_S), every * 0.8)
        return f"lt(mod(t\\,{every:.2f})\\,{show:.2f})"
    return f"between(t\\,{start:.3f}\\,{end + 0.05:.3f})"


def place(asset: dict, width: int, height: int, safe: tuple[int, int, int, int], bands: list[tuple[float, float]]) -> dict:
    """Pixel box {x, y, w, h, adjusted} for the asset: in the safe box, out of the bands. A full-frame end card ignores both."""
    aspect = (asset.get("height") or 1) / max(asset.get("width") or 1, 1)
    full = asset["kind"] == "end_card" and asset["size_pct"] >= 95
    if full:
        w = _even(min(width, height / aspect))
        h = _even(w * aspect)
        return {"x": (width - w) // 2, "y": (height - h) // 2, "w": w, "h": h, "adjusted": False}
    left, top, right, bottom = safe
    margin = int(width * asset["margin_pct"] / 100)
    w = _even(width * asset["size_pct"] / 100)
    adjusted = False
    for _ in range(5):                                            # shrink until it fits the safe box
        h = _even(w * aspect)
        if w <= right - left - 2 * margin and h <= bottom - top - 2 * margin:
            break
        w, adjusted = _even(w * 0.9), True
    row, _, col = asset["corner"].rpartition("_") if "_" in asset["corner"] else ("middle", "", "center")
    col = col if col in ("left", "right", "center") else "center"
    row = row if row in ("top", "middle", "bottom") else "middle"

    def corner_xy(w: int, h: int) -> tuple[int, int]:
        x = {"left": left + margin, "center": (left + right - w) // 2, "right": right - margin - w}[col]
        y = {"top": top + margin, "middle": (top + bottom - h) // 2, "bottom": bottom - margin - h}[row]
        return x, y

    h = _even(w * aspect)
    x, y = corner_xy(w, h)
    for _ in range(6):
        hit = next(((lo * height, hi * height) for lo, hi in bands if y < hi * height and y + h > lo * height), None)
        if hit is None:
            break
        adjusted = True
        options = [v for v in (hit[0] - h - margin, hit[1] + margin) if top <= v and v + h <= bottom]
        if options:
            y = int(min(options, key=lambda v: abs(v - y)))
        else:                                                    # no room at this size: a little smaller, from the corner again
            w = _even(w * 0.85)
            h = _even(w * aspect)
            x, y = corner_xy(w, h)
    return {"x": int(x), "y": int(y), "w": int(w), "h": int(h), "adjusted": adjusted}


def _key_chain(asset: dict) -> list[str]:
    """Filters that make the asset's flat background transparent. Nothing when the file has alpha or keying is off."""
    if asset.get("has_alpha") or not asset.get("chroma_on") or not asset.get("key_color"):
        return []
    colour = "0x" + asset["key_color"].lstrip("#").upper()
    r, g, b = (int(asset["key_color"].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    chain = [f"chromakey=color={colour}:similarity={float(asset['similarity']):.3f}:blend={float(asset['blend']):.3f}"]
    if asset.get("despill", True) and (g >= max(r, b) or b >= max(r, g)):
        kind = "green" if g >= b else "blue"
        chain += ["format=gbrap", f"despill=type={kind}:mix=0.8:expand=0.2", "format=rgba"]   # the key colour bled into the edge is pulled out
    return chain


def input_args(asset: dict) -> list[str]:
    """ffmpeg input options for the asset's file: a still is looped, a short video loops or holds per the setting."""
    path = asset["path"]
    if asset["media_kind"] == "image":
        return ["-loop", "1", "-framerate", str(FPS), "-i", path]
    from . import brand_assets   # imported here: brand_assets reaches the adapters, which import the render

    info = brand_assets._stream_info(Path(path))
    args = brand_assets.decode_args(info)
    if asset.get("loop_mode", "loop") == "loop":
        args += ["-stream_loop", "-1"]
    return [*args, "-i", path]


def _smart(asset: dict, width: int, height: int, safe: tuple, bands: list, luma_at) -> dict | None:
    """Per-clip logo placement (logo_place): corner clear of the subject and the captions, a legible warning, the black or white variant by the
    brightness behind it. None when the asset is not a still logo whose file can be analysed: the fixed placement then applies."""
    from . import logo_place

    if asset.get("kind") != "logo" or asset.get("media_kind") != "image" or not asset.get("path"):
        return None
    info = logo_place.analyse(asset["path"])
    avoid = [logo_place.SUBJECT, *[(0.0, lo, 1.0, hi) for lo, hi in bands]]
    placed = logo_place.plan(info, asset, width, height, safe, avoid, luma_at)
    if not placed["parts"]:
        return None
    chosen, reason = logo_place.pick_variant(asset.get("variants") or [], placed.get("luma"))
    paths = {v["tone"]: v for v in asset.get("variants") or [] if v.get("path")}
    use = paths.get(chosen["tone"]) if chosen else None
    swapped = bool(use and Path(use["path"]).is_file())
    used = {**asset, "path": use["path"]} if swapped else asset
    tone = chosen["tone"] if swapped else next((v.get("tone") for v in asset.get("variants") or [] if v.get("primary")), None)
    return {**placed, "asset": used, "variant": tone, "variant_reason": reason if swapped else "one logo file, no colour choice"}


def chain_for(asset: dict, index: int, box: dict, start: float, label: str, crop: tuple | None = None) -> str:
    cut = [f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}"] if crop else []
    filters = ["format=rgba", *cut, *_key_chain(asset), f"scale={box['w']}:{box['h']}:flags=bicubic", "format=rgba",
               f"setpts=PTS-STARTPTS+{start:.3f}/TB"]
    return f"[{index}:v]" + ",".join(filters) + f"[{label}]"


def build(assets: list[dict], first_input: int, last: str, duration: float, width: int, height: int, platform: str | None,
          hook_text: str | None, hook_position: str | None, hook_show_s: float | None, hook_from_s: float | None,
          has_audio: bool, luma_at=None) -> tuple[list[str], str, str, list[dict], list[dict]]:
    """(extra input args, graph text, last label, applied report, mixed-in audio inputs).
    The graph text starts with ';' and follows the label `last`; it may be empty. Text assets are not handled here (they are subtitle lines)."""
    from .adapters import caption_render

    safe = caption_render.safe_box(platform, width, height)
    graph, inputs, applied, audio_inputs = "", [], [], []
    index = first_input
    current = last
    for asset in assets:
        report = {"id": asset["id"], "kind": asset["kind"], "label": asset.get("label"), "required": bool(asset.get("required"))}
        if asset["kind"] == "text" or not asset.get("path"):
            continue
        bands = [CAPTION_BAND]
        hook_band = HOOK_BANDS.get(hook_position or "top", HOOK_BANDS["top"])
        s, e = window(asset, duration)
        hook_from = float(hook_from_s or 0.0)
        if hook_text and s < hook_from + (hook_show_s or 5.0) + 0.6 and e > hook_from:
            bands.append(hook_band)
        placed = _smart(asset, width, height, safe, bands, luma_at)
        pieces = placed["parts"] if placed else [{"crop": None, "box": place(asset, width, height, safe, bands), "role": "logo"}]
        asset = placed["asset"] if placed else asset
        start = window(asset, duration)[0] if asset["mode"] != "every_n" else 0.0
        enable = enable_expr(asset, duration)
        first_index = index
        for piece in pieces:
            box = piece["box"]
            ov, out = f"bo{index}", f"bv{index}"
            graph += ";" + chain_for(asset, index, box, start, ov, piece["crop"])
            eof = "pass" if asset.get("loop_mode") == "once" and asset["media_kind"] == "video" else "repeat"
            graph += f";[{current}][{ov}]overlay=x={box['x']}:y={box['y']}:eof_action={eof}" + (f":enable='{enable}'" if enable else "") + f"[{out}]"
            inputs += input_args(asset)
            current = out
            index += 1
        index = first_index
        box = pieces[0]["box"]
        report.update(box=box, keyed=bool(_key_chain(asset)), key_color=asset.get("key_color") if _key_chain(asset) else None,
                      window_s=[round(s, 2), round(e, 2)], mode=asset["mode"], safe_box=list(safe))
        if placed:
            report["placement"] = {"notes": placed["notes"], "slot": placed["slot"], "warning_text_px": placed["text_px"], "split": placed["split"],
                                   "variant": placed["variant"], "variant_reason": placed["variant_reason"], "parts": [p["box"] for p in pieces]}
        applied.append(report)
        if asset.get("keep_audio") and has_audio and asset["media_kind"] == "video" and asset.get("has_audio"):
            audio_inputs.append({"index": index, "start": start})
        index += len(pieces)
    return inputs, graph, current, applied, audio_inputs


TEXT_SIZE = 0.03                   # text height as a share of the frame height
TEXT_Y = 0.76                      # centre line: below the caption band, above the platform's bottom interface


def text_events(assets: list[dict], duration: float, width: int, height: int) -> tuple[list[str], list[dict]]:
    """Subtitle lines for the brand's required text (a sponsor line, a disclaimer). They are drawn by the same subtitle pass as the captions,
    so the text is escaped like every other piece of user text and never enters the filter graph."""
    from .adapters import media

    lines, applied = [], []
    for asset in assets:
        text = " ".join(str(asset.get("body_text") or "").split())
        if asset["kind"] != "text" or not text:
            continue
        start, end = window(asset, duration)
        size = media.fit_size(media._esc(text), width * 0.84, int(height * TEXT_SIZE), max_lines=2)
        lines.append(f"Dialogue: 2,{media._ts(start)},{media._ts(end + 1.0 if asset['mode'] == 'whole' else end)},Caption,,0,0,0,,"
                     rf"{{\an5\pos({width // 2},{int(height * TEXT_Y)})\fs{size}\bord{max(size // 10, 2)}\shad0}}{media._esc(text)}")
        applied.append({"id": asset["id"], "kind": "text", "label": asset.get("label"), "required": bool(asset.get("required")),
                        "window_s": [round(start, 2), round(end, 2)], "mode": asset["mode"], "text": text})
    return lines, applied
