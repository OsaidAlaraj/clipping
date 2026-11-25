"""Brand assets: upload checks, detection, the API, the brief's required-asset rule, the quality gate and the render stage's block.
FFmpeg is real; the database is the embedded one."""
from __future__ import annotations

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from clipping import api, brand_assets, campaigns, pipeline, quality_gate
from clipping.agents import rules as agent_a
from conftest import add_accounts, approved_campaign, brief  # noqa: F401  (fixtures and helpers)
import brand_samples as bs

LOGO_BRIEF = "Requirements: Include the brand logo in the top right of every clip. Add our end card at the end of each video. No logos of competitors."


@pytest.fixture(scope="module")
def files(tmp_path_factory) -> dict[str, Path]:
    d = tmp_path_factory.mktemp("assets")
    return {"green": bs.green_logo(d / "g.mp4", seconds=1.0), "blue": bs.green_logo(d / "b.mp4", key="0000FF", seconds=1.0), "png": bs.alpha_png(d / "a.png"),
            "white": bs.white_png(d / "w.png"), "webm": bs.alpha_webm(d / "a.webm", seconds=1.0)}


@pytest.fixture
def client(db, owner):
    api._owner = owner
    return TestClient(api.app)


@pytest.fixture
def campaign_id(db, owner) -> str:
    return approved_campaign(db, owner)


def upload(client, campaign_id, path: Path, **form):
    return client.post(f"/api/campaigns/{campaign_id}/brand-assets/upload", files={"file": (path.name, path.read_bytes())}, data=form)


# ------------------------------------------------------------------ detection

def test_the_key_colour_is_found_from_the_border_pixels(files):
    green, blue = brand_assets.inspect(files["green"]), brand_assets.inspect(files["blue"])
    assert green["key_color"] and green["key_color"].upper().startswith("#00") and green["chroma_on"] and not green["has_alpha"]
    assert blue["key_color"].upper() == "#0000FF" and blue["chroma_on"] and blue["similarity"] > green["similarity"]
    assert green["media_kind"] == "video" and green["duration_s"] == pytest.approx(1.0, abs=0.1)


def test_a_file_that_already_has_alpha_is_never_keyed(files):
    for name in ("png", "webm"):
        found = brand_assets.inspect(files[name])
        assert found["has_alpha"] is True and found["key_color"] is None and found["chroma_on"] is False, name


def test_a_plain_logo_on_white_is_reported_but_not_keyed_by_default(files):
    found = brand_assets.inspect(files["white"])
    assert found["media_kind"] == "image" and found["key_color"] == "#FFFFFF" and found["chroma_on"] is False and found["has_alpha"] is False


# ------------------------------------------------------------------ upload limits and the API

def test_an_upload_is_stored_under_storage_with_its_settings(client, campaign_id, files):
    response = upload(client, campaign_id, files["green"])
    assert response.status_code == 200, response.text
    row = response.json()
    assert row["kind"] == "overlay_video" and row["chroma_on"] is True and row["key_color"].startswith("#00") and row["required"] is True
    assert row["file_key"].startswith(f"brand-assets/{campaign_id}/") and row["mode"] == "whole" and row["corner"] == "top_right"
    stored = brand_assets._storage().path(row["file_key"])
    assert stored.is_file() and "storage" in stored.parts
    assert client.get(f"/api/campaigns/{campaign_id}/brand-assets").json()["assets"][0]["id"] == row["id"]


def test_the_wrong_kind_of_file_is_refused_in_plain_words(client, campaign_id, tmp_path):
    for name, data in (("notes.txt", b"hello"), ("program.exe", b"MZ"), ("empty.png", b""), ("fake.png", b"this is not a picture"), ("fake.mp4", b"x" * 5000)):
        response = client.post(f"/api/campaigns/{campaign_id}/brand-assets/upload", files={"file": (name, data)})
        assert response.status_code in (400, 422), name
        message = response.json().get("detail") or response.json().get("error") or response.text
        assert "Traceback" not in str(message) and "ffmpeg" not in str(message).lower(), message
    assert client.get(f"/api/campaigns/{campaign_id}/brand-assets").json()["assets"] == []
    assert not list((Path(brand_assets.config.data_dir()) / "incoming").glob("asset-*")), "the temp files are removed"


def test_a_file_over_the_size_limit_is_refused(client, campaign_id, files, monkeypatch):
    monkeypatch.setattr(brand_assets, "MAX_ASSET_BYTES", 1000)
    response = upload(client, campaign_id, files["green"])
    assert response.status_code == 400 and "larger" in str(response.json())


def test_a_long_video_is_refused(client, campaign_id, files, monkeypatch):
    monkeypatch.setattr(brand_assets, "MAX_ASSET_SECONDS", 0.5)
    assert upload(client, campaign_id, files["green"]).status_code == 400


def test_settings_are_validated_and_saved(client, campaign_id, files):
    row = upload(client, campaign_id, files["green"]).json()
    ok = client.patch(f"/api/brand-assets/{row['id']}", json={"corner": "bottom_left", "size_pct": 35, "mode": "last_n", "seconds": 4, "similarity": 0.3, "required": False})
    assert ok.status_code == 200 and ok.json()["corner"] == "bottom_left" and ok.json()["seconds"] == 4 and ok.json()["required"] is False
    for bad in ({"corner": "nowhere"}, {"size_pct": 400}, {"similarity": 5}, {"mode": "sometimes"}, {"key_color": "green"}, {"seconds": -1}):
        assert client.patch(f"/api/brand-assets/{row['id']}", json=bad).status_code == 400, bad
    assert client.patch(f"/api/brand-assets/{row['id']}", json={"mode": "every_n"}).json()["seconds"] == 4   # N already set stays


def test_a_mode_that_needs_seconds_gets_a_default(client, campaign_id, files):
    row = upload(client, campaign_id, files["png"]).json()
    assert client.patch(f"/api/brand-assets/{row['id']}", json={"mode": "first_n"}).json()["seconds"] == 3


def test_delete_removes_the_row_and_the_file(client, campaign_id, files):
    row = upload(client, campaign_id, files["png"]).json()
    path = brand_assets._storage().path(row["file_key"])
    assert client.delete(f"/api/brand-assets/{row['id']}").status_code == 200
    assert not path.exists() and client.get(f"/api/campaigns/{campaign_id}/brand-assets").json()["assets"] == []


def test_a_text_asset_has_a_length_limit_and_cannot_become_a_picture(client, campaign_id):
    ok = client.post(f"/api/campaigns/{campaign_id}/brand-assets/text", json={"text": "  Sponsored by Acme  "})
    assert ok.status_code == 200 and ok.json()["body_text"] == "Sponsored by Acme" and ok.json()["kind"] == "text" and ok.json()["file_key"] is None
    assert client.post(f"/api/campaigns/{campaign_id}/brand-assets/text", json={"text": "x" * 500}).status_code == 400
    assert client.post(f"/api/campaigns/{campaign_id}/brand-assets/text", json={"text": "   "}).status_code == 400
    assert client.patch(f"/api/brand-assets/{ok.json()['id']}", json={"kind": "logo"}).status_code == 400


def test_an_unknown_campaign_is_a_plain_not_found(client, files):
    assert upload(client, "00000000-0000-0000-0000-000000000000", files["png"]).status_code in (404, 400)


# ------------------------------------------------------------------ the brief's required-asset rule

def test_the_brief_rule_records_what_must_be_on_every_clip():
    found = {a["type"]: a for a in agent_a.required_assets(LOGO_BRIEF + " Use the provided green screen overlay video. A sponsor tag is required.")}
    assert set(found) == {"logo", "end_card", "overlay", "sponsor_tag"}
    assert found["logo"]["quote"].startswith("Requirements: Include the brand logo")
    assert "No logos" not in " ".join(a["quote"] for a in found.values())


def test_removing_a_platform_watermark_or_forbidding_logos_is_not_a_requirement():
    assert agent_a.required_assets("Remove the TikTok watermark first. No logos of any kind. Please don't add any logo.") == []
    assert agent_a.required_assets("Do not remove the watermark.") == []


def test_an_arabic_brief_asks_for_the_logo_too():
    assert [a["type"] for a in agent_a.required_assets("ضع الشعار في الزاوية العلوية في كل مقطع.")] == ["logo"]


def test_the_rules_json_carries_the_typed_rule(db, owner):
    with db.session(owner) as conn:
        result = campaigns.intake(conn, owner, "content_rewards", "Logo brief", brief("01") + "\n" + LOGO_BRIEF)
        version = conn.execute("select rules_json from campaign_versions where id = %s", (result["campaign"]["current_version_id"],)).fetchone()
    types = [a["type"] for a in version["rules_json"]["required_assets"]]
    assert "logo" in types and "end_card" in types


def test_requirements_read_the_reader_spec_too():
    spec_rules = {"spec": {"items": [{"key": "assets.logo", "value": {"requirement": "required", "link": None}, "status": "confirmed", "quote": "Add the logo"}]}}
    assert brand_assets.requirements(None) == []
    assert brand_assets.requirements({"required_assets": [{"type": "end_card", "quote": "x"}]})[0]["type"] == "end_card"
    assert brand_assets.requirements({"assets": None, **spec_rules}) is not None


# ------------------------------------------------------------------ compliance

def test_the_gate_blocks_a_clip_when_a_required_asset_is_missing_or_not_applied():
    required = [{"type": "logo", "quote": "q"}]
    missing = quality_gate.evaluate({"brand": brand_assets.compliance(required, [], [])})
    assert missing["status"] == "fail" and missing["reasons"][0]["code"] == "brand_asset_missing"
    assert missing["reasons"][0]["en"] == "This campaign requires the brand logo. Upload it on the campaign page."
    assert "شعار" in missing["reasons"][0]["ar"]
    attached = [{"id": "a1", "kind": "logo", "required": True}]
    not_applied = quality_gate.evaluate({"brand": brand_assets.compliance(required, attached, [])})
    assert [r["code"] for r in not_applied["reasons"]] == ["brand_asset_not_applied"]
    fine = quality_gate.evaluate({"brand": brand_assets.compliance(required, attached, [{"id": "a1"}])})
    assert fine["status"] == "pass"
    assert quality_gate.swipe_blockers(missing) and quality_gate.swipe_blockers(not_applied)


def test_an_old_clip_without_a_report_is_not_failed_for_not_applying():
    result = brand_assets.compliance([{"type": "logo", "quote": None}], [{"id": "a1", "kind": "logo", "required": True}], None)
    assert result["not_applied"] == [] and result["missing"] == []


def test_the_render_stage_blocks_with_the_plain_sentence_until_the_logo_is_uploaded(db, owner, footage):
    add_accounts(db, owner)
    with db.session(owner) as conn:
        result = campaigns.intake(conn, owner, "content_rewards", "Needs a logo", brief("01") + "\n" + LOGO_BRIEF)
        campaigns.approve(conn, owner, result["campaign"]["id"])
        cid = str(result["campaign"]["id"])
        campaigns.register_source(conn, owner, cid, footage, "en", permission_ref="TEST-PERMISSION-1")
    pipeline.run_until_idle(db)
    with db.session(owner) as conn:
        failed = conn.execute("select error from jobs where type = 'render' and status = 'failed' limit 1").fetchone()
        clips = conn.execute("select count(*) as n from clips where file_path is not null").fetchone()["n"]
    assert failed is not None and "This campaign requires the brand logo and end card. Upload it on the campaign page." in str(failed["error"])
    assert clips == 0


def test_with_the_assets_attached_every_clip_carries_them_and_the_gate_has_no_brand_complaint(db, owner, footage, files):
    add_accounts(db, owner)
    api._owner = owner
    client = TestClient(api.app)
    with db.session(owner) as conn:
        result = campaigns.intake(conn, owner, "content_rewards", "Has a logo", brief("01") + "\n" + LOGO_BRIEF)
        campaigns.approve(conn, owner, result["campaign"]["id"])
        cid = str(result["campaign"]["id"])
        campaigns.register_source(conn, owner, cid, footage, "en", permission_ref="TEST-PERMISSION-1")
    assert upload(client, cid, files["green"], kind="logo").status_code == 200
    assert upload(client, cid, files["white"], kind="end_card").status_code == 200
    pipeline.run_until_idle(db)
    with db.session(owner) as conn:
        clips = conn.execute("select render_meta from clips where file_path is not null").fetchall()
    assert clips, "clips were rendered"
    for clip in clips:
        meta = clip["render_meta"]
        assert {a["kind"] for a in meta["brand_assets"]} == {"overlay_video", "end_card"}
        assert not [r for r in (meta["gate"] or {}).get("reasons", []) if r["code"].startswith("brand_asset")]


def test_the_preview_is_a_keyed_transparent_png_that_follows_the_settings(client, campaign_id, files):
    row = upload(client, campaign_id, files["green"]).json()
    first = client.get(f"/api/brand-assets/{row['id']}/preview").json()["url"]
    assert first and "/api/media/brand-assets/" in first
    png = client.get(first)
    assert png.status_code == 200 and png.content[:4] == b"\x89PNG"
    client.patch(f"/api/brand-assets/{row['id']}", json={"similarity": 0.4})
    second = client.get(f"/api/brand-assets/{row['id']}/preview").json()["url"]
    assert second != first, "a new key setting makes a new preview"
    client.patch(f"/api/brand-assets/{row['id']}", json={"corner": "bottom_left"})
    assert client.get(f"/api/brand-assets/{row['id']}/preview").json()["url"].split("?")[0] == second.split("?")[0], "moving it does not redo the key"
    text = client.post(f"/api/campaigns/{campaign_id}/brand-assets/text", json={"text": "hi"}).json()
    assert client.get(f"/api/brand-assets/{text['id']}/preview").json() == {"url": None}
