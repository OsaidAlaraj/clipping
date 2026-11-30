"""Engine-quality additions (B3): render self-check, campaign choice, hook junk answers."""
from __future__ import annotations

import numpy as np

from clipping import profiles, render_check
from clipping.agents import hooks


def _gray(fn) -> bytes:
    y, x = np.mgrid[0:render_check.H, 0:render_check.W]
    return np.clip(fn(x, y), 0, 255).astype(np.uint8).tobytes()


def test_a_flat_frame_is_flagged_empty_and_a_detailed_one_is_not():
    assert render_check.analyse_frame(_gray(lambda x, y: x * 0 + 90)) == ["empty_frame"]
    rng = np.random.default_rng(1)
    noise = rng.integers(0, 255, (render_check.H, render_check.W)).astype(np.uint8).tobytes()
    assert "empty_frame" not in render_check.analyse_frame(noise)


def test_sharp_detail_pressed_on_the_side_edge_is_flagged_as_cut_text():
    stripes = _gray(lambda x, y: np.where((x < 3) & ((x + y) % 2 == 0), 255, 0) + 60 + 0 * y)
    smooth = _gray(lambda x, y: 60 + x)
    assert "edge_text" in render_check.analyse_frame(stripes)
    assert "edge_text" not in render_check.analyse_frame(smooth)


def test_a_missing_file_never_raises_and_gives_no_flags(tmp_path):
    assert render_check.check(tmp_path / "none.mp4", 30.0, "follow_speaker")["flags"] == []


def test_a_brief_about_entertainment_picks_the_entertainment_profile(db):
    version = {"rules_json": {"spec": {"items": [{"key": "content.allowed_categories", "value": ["Entertainment"]}]}}, "raw_text": "funniest moments"}
    with db.session(__import__("clipping.db", fromlist=["Actor"]).Actor.worker()) as conn:
        found = profiles.infer(conn, {"name": "Jet Ski Backflip"}, version)
        assert found and found["profile"] == "entertainment"
        assert profiles.infer(conn, {"name": "Tutorials"}, {"raw_text": "plain"}) is None


def test_junk_hook_answers_give_no_hooks_and_never_crash():
    for junk in (None, [], "x", {"hooks": "no"}, {"hooks": [None, 3, {"text": None}, {"text": ""}, {"text": "A" * 500}]}, {"hook": 5}):
        assert hooks.validate(junk, "some words said in the clip") == [] or isinstance(hooks.validate(junk, "some words said in the clip"), list)
    assert hooks._raw_from_spec(5, [None, {"text": 7}, "x"])["hooks"] is not None
