"""F2: frame look, sponsor cards, logo placement. Pure logic plus one real-FFmpeg logo render; no model files needed."""
from __future__ import annotations

import numpy as np
import pytest
from PIL import Image, ImageDraw

from clipping import brand_overlay, frame_look, logo_place, moment_rank as rank, profiles, sponsor_cards
from clipping.adapters import caption_render, media


# ------------------------------------------------------------------ sponsor cards

def test_spans_ignore_single_frames_and_bridge_one_gap():
    flagged = [False, True, False, False, True, True, False, True, True, False, False]
    spans = sponsor_cards.spans_from(flagged)
    assert spans == [{"start": 8.0, "end": 18.0}]           # the lone frame at 1 is a flash; 4,5,_,7,8 is one span


def test_flags_find_strip_bar_and_end_card():
    g = np.full((360, 640), 120, np.uint8)
    assert sponsor_cards.flags(g) == (False, False, False)
    strip = g.copy()
    strip[:43] = 240
    strip[10:14, 50:300] = 20
    assert sponsor_cards.flags(strip)[0]
    bar = g.copy()
    bar[317:] = 5
    bar[330:335, 50:300] = 250
    assert sponsor_cards.flags(bar)[1]
    assert sponsor_cards.flags(np.zeros((360, 640), np.uint8))[2]


SPANS = [{"start": 56.0, "end": 78.0}, {"start": 452.0, "end": 460.0}]


def test_plan_keeps_trims_crops_and_sets_aside():
    assert sponsor_cards.plan(SPANS, 100, 130, 15)["action"] == "keep"
    t = sponsor_cards.plan(SPANS, 41.5, 77.3, 5)                    # the Joey clip 1: its tail is the title card
    assert (t["action"], t["start"], t["end"]) == ("trim", 41.5, 56.0)
    c = sponsor_cards.plan(SPANS, 418.6, 463.8, 5)                  # a strip inside: crop the source between the bars
    assert c["action"] == "crop" and not c["alert"]
    assert sponsor_cards.plan(SPANS, 60, 75, 5)["action"] == "set_aside"
    short = sponsor_cards.plan(SPANS, 44, 60, 15)                   # clean part 12 s < 15 s, card share 4/16 < 0.4: kept, cropped, alert
    assert short["action"] == "crop" and short["alert"]


def test_band_crop_leaves_out_the_strips():
    top, height = media.band_of({"source_band": list(sponsor_cards.BAND)}, 3840, 2160)
    assert top == 258 and top + height <= 2160 * 0.88 + 2 and height % 2 == 0
    assert media.band_of({}, 3840, 2160) is None and media.band_of({"source_band": [0.4, 0.5]}, 3840, 2160) is None
    graph = media.layout_banded({"source_band": [0.12, 0.88]}, "follow_speaker", 3840, 2160, 1080, 1920, 0.5)
    assert graph.startswith("[0:v]crop=3840:") and "[band]" in graph and graph.count("[0:v]") == 1


# ------------------------------------------------------------------ frame look

def test_peaks_are_apart_and_best_first():
    scores = [0.1, 0.9, 0.95, 0.2, 0.1, 0.6, 0.1, 0.1, 0.8]
    assert frame_look.peaks(scores, 0.5, 4.0, 2.0) == [2, 8, 5]
    assert frame_look.peaks(scores, 0.99, 4.0, 2.0) == []


def test_prompt_sets_are_config_with_a_default():
    assert frame_look.prompts_for("sports")["label"] != frame_look.prompts_for("podcast")["label"]
    d = frame_look.prompts_for(None)
    assert d["hits"] and d["rest"] and 0 < d["min_score"] < 1


def test_step_grows_for_long_sources():
    assert frame_look.step_for(600) == 2.0 and frame_look.step_for(2000) == 3.0


def test_action_feature_reads_the_series():
    words = [{"text": "hello", "start": 1.0, "end": 1.4}]
    ep = rank.Episode(words, 30.0, "en", None)
    assert "action" not in rank.window_features(ep, 0, 20, 10, 40)[0]
    ep.add_series("action", [0.0] * 10 + [0.9] + [0.0] * 19)
    f, ev = rank.window_features(ep, 0, 20, 10, 40)
    assert f["action"] == 0.9 and ev["action"]
    assert rank.window_features(ep, 20, 30, 5, 40)[0]["action"] == 0.0
    assert "action" in profiles.FEATURES and profiles.DEFAULTS["weights"]["action"] == 0.0


# ------------------------------------------------------------------ logo placement

def make_logo(path, art=(0, 0, 0, 255)):
    """A logo like the Joey one: art on top, a wide warning box under it with two text lines (alpha only matters)."""
    im = Image.new("RGBA", (2000, 1100), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((300, 50, 1700, 600), fill=art)
    d.rectangle((50, 760, 1950, 1050), outline=art, width=10)
    d.rectangle((120, 800, 1880, 870), fill=art)               # text line 1, 70 px
    d.rectangle((120, 920, 1880, 975), fill=art)               # text line 2, 55 px
    im.save(path)
    return path


def test_analyse_finds_the_warning_and_its_text_height(tmp_path):
    info = logo_place.analyse(make_logo(tmp_path / "l.png"))
    w = info["warning"]
    assert w and w["y0"] == 760 and 50 <= w["line_px"] <= 60 and len(info["bands"]) == 2
    assert logo_place.analyse(tmp_path / "missing.png") is None


def test_plan_splits_an_unreadable_warning_and_clears_the_subject(tmp_path):
    info = logo_place.analyse(make_logo(tmp_path / "l.png"))
    safe = caption_render.safe_box("instagram_reels", 1080, 1920)
    asset = {"size_pct": 22, "margin_pct": 4, "corner": "top_right"}
    p = logo_place.plan(info, asset, 1080, 1920, safe, [logo_place.SUBJECT, (0, 0.46, 1, 0.70)], lambda box: 0.2)
    assert p["split"] and p["text_px"] >= logo_place.MIN_TEXT_PX
    art, band = p["parts"][0]["box"], p["parts"][1]["box"]
    left, top, right, bottom = safe
    for b in (art, band):
        assert left <= b["x"] and b["x"] + b["w"] <= right and top <= b["y"] and b["y"] + b["h"] <= bottom
    sx0, sy0, sx1, sy1 = (v * s for v, s in zip(logo_place.SUBJECT, (1080, 1920, 1080, 1920)))
    assert not (art["x"] < sx1 and art["x"] + art["w"] > sx0 and art["y"] < sy1 and art["y"] + art["h"] > sy0)       # off the subject
    assert not (0.46 * 1920 < art["y"] + art["h"] and art["y"] < 0.70 * 1920) and not (0.46 * 1920 < band["y"] + band["h"] and band["y"] < 0.70 * 1920)  # off the captions
    big = logo_place.plan(info, {**asset, "size_pct": 90}, 1080, 1920, safe, [], None)
    assert not big["split"] and big["text_px"] >= logo_place.MIN_TEXT_PX                # large enough already: one piece


def test_variant_follows_the_backdrop():
    both = [{"tone": "light", "primary": True}, {"tone": "dark"}]
    assert logo_place.pick_variant(both, 0.8)[0]["tone"] == "dark"
    assert logo_place.pick_variant(both, 0.2)[0]["tone"] == "light"
    assert logo_place.pick_variant(both[:1], 0.8)[0] is None and logo_place.pick_variant(both, None)[0] is None


def test_logo_renders_split_with_legible_warning(tmp_path):
    """Real ffmpeg: a flat mid-grey clip, a black logo and a white one. The bright backdrop picks the black one; the warning strip is drawn where the
    plan says and its text rows are at least MIN_TEXT_PX tall in the encoded frame."""
    from test_25_brand_assets_render import asset, px, render

    black = make_logo(tmp_path / "black.png", (0, 0, 0, 255))
    white = make_logo(tmp_path / "white.png", (255, 255, 255, 255))
    a = asset(black, corner="top_right", size_pct=22, has_alpha=True, chroma_on=False)
    a["variants"] = [{"tone": "light", "path": str(white), "primary": True}, {"tone": "dark", "path": str(black)}]
    out, result = render(tmp_path, [a], seconds=4)
    placement = result["brand_assets"][0]["placement"]
    assert placement["split"] and placement["variant"] in ("dark", "light") and placement["warning_text_px"] >= logo_place.MIN_TEXT_PX
    box = placement["parts"][1]
    frame = px(out, 1.0)
    y0, y1 = box["y"], box["y"] + box["h"]                 # the render's own pixels: px() reads the encoded frame at the same size
    region = frame[y0:y1, :, :].sum(axis=2)
    assert region.min() < 100 or region.max() > 600            # the strip is on the picture (a flat grey sums to ~384)


def test_a_dark_stage_is_not_a_sponsor_card():
    """The stand-up show that gave 44 false spans: a black bottom with a white watermark and a dark frame are not a card by themselves."""
    stage = np.full((360, 640), 30, np.uint8)
    stage[317:] = 5
    stage[325:335, 300:600] = 250                                   # the watermark: bar rule true, no strip on top
    f = sponsor_cards.flags(stage)
    assert f[1] and not sponsor_cards.is_card(f, 600.0, 2000.0)
    black = np.zeros((360, 640), np.uint8)
    assert not sponsor_cards.is_card(sponsor_cards.flags(black), 600.0, 2000.0) and sponsor_cards.is_card(sponsor_cards.flags(black), 1995.0, 2000.0)


def test_centre_style_crops_the_middle_even_when_a_face_is_known():
    g = media.layout_graph("centre", 3840, 2160, 1080, 1920, 0.1)
    assert "crop=1214:2160:1313:0" in g or "crop=1216:2160:1312:0" in g          # the middle 31.6 % of a 4K frame, not the face at 10 %
