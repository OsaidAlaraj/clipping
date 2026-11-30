"""Reference materials: the zip is opened safely, the logo variants become ONE asset, example clips are kept as style references,
starting a campaign queues the brief's own links, and no failure there blocks the approval. The zip is the real Joey reference file."""
from __future__ import annotations

import http.server
import threading
import zipfile
from pathlib import Path

import pytest

import brand_samples as bs
from clipping import brief_refs, campaigns, ffmpeg, pipeline, ref_zip, reference_intake
from clipping.core import AppError
from conftest import approved_campaign, brief

REAL_ZIP = Path("L:/Projects/Clipping/.data/joey-ref/ref.zip")   # the zip saved from the real Joey campaign


def make_zip(path: Path, entries: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries.items():
            z.writestr(name, data)
    return path


@pytest.fixture
def real_zip():
    if not REAL_ZIP.exists():
        pytest.skip("the saved Joey reference zip is not on this machine")
    return REAL_ZIP


def test_the_real_joey_zip_gives_one_logo_with_a_dark_and_a_light_version(real_zip, tmp_path):
    files = ref_zip.extract(real_zip, tmp_path / "out")
    groups = ref_zip.logo_groups(files)
    assert len(groups) == 1 and len(groups[0]) == 2
    assert sorted(ref_zip.tone(p) for p in groups[0]) == ["dark", "light"]


def test_hostile_archives_are_refused_or_skipped(tmp_path):
    png = b"\x89PNG" + b"0" * 20
    z = make_zip(tmp_path / "a.zip", {"../evil.png": png, "/abs.png": png, "run.exe": b"MZ", "__MACOSX/x.png": png, "logo.png": png, "notes.txt": b"hi"})
    names = sorted(p.name for p in ref_zip.extract(z, tmp_path / "o1"))
    assert names == ["logo.png"] and not (tmp_path / "evil.png").exists()
    many = make_zip(tmp_path / "m.zip", {f"{i}.png": png for i in range(ref_zip.MAX_FILES + 1)})
    with pytest.raises(AppError) as err:
        ref_zip.extract(many, tmp_path / "o2")
    assert err.value.code == "zip_too_many"
    bomb = make_zip(tmp_path / "b.zip", {"big.png": b"\0" * (50 << 20)})
    with pytest.raises(AppError) as err:
        ref_zip.extract(bomb, tmp_path / "o3")
    assert err.value.code == "zip_bomb"
    (tmp_path / "n.zip").write_bytes(b"not a zip")
    with pytest.raises(AppError) as err:
        ref_zip.extract(tmp_path / "n.zip", tmp_path / "o4")
    assert err.value.code == "bad_zip"


def test_reference_links_are_sorted_by_what_they_are():
    rules = {"spec": {"items": [], "links": [
        {"url": "https://drive.google.com/file/d/1xqpQFfGPU7DM9xbvcW-pQleEvCmUgg04/view?usp=sharing", "text": "YouTube Video File (FOOTAGE FOR CLIPPING)"},
        {"url": "https://files.example.com/references/assets/ab12.zip", "text": "drive-download.zip"},
        {"url": "https://vimeo.com/123456", "text": "EXAMPLE CLIP #1"},
        {"url": "https://vimeo.com/654321", "text": "EXAMPLE CLIP #2"},
        {"url": "https://cdn.example.com/thumb.png", "text": ""}, {"url": "https://instagram.com/meetjoey", "text": "instagram"},
        {"url": "https://drive.google.com/drive/folders/abc", "text": "folder"}]}}
    refs = brief_refs.references(rules)
    assert len(refs["footage"]) == 1 and len(refs["zip"]) == 1 and len(refs["example"]) == 2
    assert brief_refs.is_footage_of_brief(rules, "https://drive.google.com/uc?id=1xqpQFfGPU7DM9xbvcW-pQleEvCmUgg04")
    assert not brief_refs.is_footage_of_brief(rules, "https://drive.google.com/file/d/OTHERFILEID123456/view")


class _Files(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture
def server(tmp_path, monkeypatch):
    monkeypatch.setenv("CLIPPING_ALLOW_LOCAL_FETCH", "1")
    root = tmp_path / "www"
    root.mkdir()
    if REAL_ZIP.exists():
        (root / "ref.zip").write_bytes(REAL_ZIP.read_bytes())
    ffmpeg.make_fixture(root / "footage.mp4", seconds=5)
    handler = lambda *a, **k: _Files(*a, directory=str(root), **k)  # noqa: E731
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", root
    srv.shutdown()


def test_starting_a_campaign_fetches_footage_opens_the_zip_and_keeps_the_examples(db, owner, server, real_zip):
    base, _ = server
    campaign_id = approved_campaign(db, owner)
    rules = {"spec": {"items": [], "links": [{"url": f"{base}/footage.mp4", "text": "FOOTAGE"}, {"url": f"{base}/ref.zip", "text": "drive-download.zip"},
                                             {"url": "https://vimeo.com/123456", "text": "EXAMPLE CLIP #1"}]}}
    with db.session(owner) as conn:
        queued = reference_intake.start(conn, campaigns.get_campaign(conn, campaign_id), rules)
        again = reference_intake.start(conn, campaigns.get_campaign(conn, campaign_id), rules)
    assert queued == {"footage": 1, "zip": 1, "example": 1} and again == {"footage": 0, "zip": 0, "example": 0}
    while pipeline.process_one(db):
        pass
    with db.session(owner) as conn:
        source = conn.execute("select permission_ref from source_assets").fetchone()
        assets = conn.execute("select kind, variants, origin from brand_assets").fetchall()
        styles = conn.execute("select url, status from style_references").fetchall()
        failed = conn.execute("select type, error, status from jobs where status <> 'done'").fetchall()
        msgs = conn.execute("select message from alerts where type = 'reference_logo'").fetchall()
    assert not failed and not msgs, (failed, msgs)
    assert source["permission_ref"].startswith("From the campaign brief")
    assert len(assets) == 1 and assets[0]["origin"] == "reference_zip" and assets[0]["kind"] == "logo"
    assert sorted(v["tone"] for v in assets[0]["variants"]) == ["dark", "light"] and [v["primary"] for v in assets[0]["variants"]].count(True) == 1
    assert styles == [{"url": "https://vimeo.com/123456", "status": "link_only"}]


def test_a_zip_with_no_logo_or_several_logos_warns_without_stopping(db, owner, server, tmp_path):
    base, root = server
    a, b = bs.alpha_png(tmp_path / "a.png"), bs.white_png(tmp_path / "b.png")
    make_zip(root / "none.zip", {"readme.txt": b"hi"})
    make_zip(root / "two.zip", {"Brand logo.png": a.read_bytes(), "Other logo.png": b.read_bytes()})
    campaign_id = approved_campaign(db, owner)
    with db.session(owner) as conn:
        reference_intake.take_zip(conn, owner.operator_id, {"campaign_id": campaign_id, "url": f"{base}/none.zip", "kind": "zip"})
        none_alerts = conn.execute("select message from alerts where type = 'reference_logo'").fetchall()
        conn.execute("update alerts set acknowledged_at = now()")
        reference_intake.take_zip(conn, owner.operator_id, {"campaign_id": campaign_id, "url": f"{base}/two.zip", "kind": "zip"})
        two_alerts = conn.execute("select message from alerts where type = 'reference_logo' and acknowledged_at is null").fetchall()
        assets = conn.execute("select count(*) as n from brand_assets").fetchone()["n"]
    assert len(none_alerts) == 1 and "no logo" in none_alerts[0]["message"]
    assert len(two_alerts) == 1 and "more than one logo" in two_alerts[0]["message"] and assets == 1


def test_a_failure_while_queueing_never_blocks_the_approval(db, owner, monkeypatch):
    monkeypatch.setattr(reference_intake, "start", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    with db.session(owner) as conn:
        cid = campaigns.intake(conn, owner, "content_rewards", "X", brief("01"))["campaign"]["id"]
        assert campaigns.approve(conn, owner, cid)["status"] == "approved"
