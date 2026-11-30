"""Footage download: ranged chunks, resume, the true cause of a refusal, waiting instead of failing, real progress.
The server is a real HTTP server on loopback (a fake of Google Drive: its plain GET answers an HTML page, its ranges answer the video)."""
from __future__ import annotations

import datetime as dt
import http.server
import threading
import time
from pathlib import Path

import pytest

from clipping import fetch, ffmpeg, pipeline, progress, sources
from clipping.core import AppError, Deferred
from conftest import approved_campaign

MB = 1 << 20
QUOTA_PAGE = b"<html><head><title>Google Drive - Quota exceeded</title></head><body>Sorry, you can't view or download this file at this time.</body></html>"
PRIVATE_PAGE = b"<html><body>You need access. Request access, or switch to an account with access. Sign in to Google</body></html>"


class FakeDrive(http.server.BaseHTTPRequestHandler):
    """Class attributes set per test: body, plain (what a GET without Range answers), ranged (what a Range answers), drop_first."""
    body = b""
    plain = "page"          # page (QUOTA_PAGE) | file | private
    ranged = "file"         # file | quota | private | ignore (200 with the whole file)
    drops_left = 0          # ranged answers that stop halfway before this many have been served
    seen: list = []

    def log_message(self, *args):
        pass

    def _page(self, data: bytes):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        cls, rng = type(self), self.headers.get("Range")
        cls.seen.append(rng)
        if rng is None:
            if cls.plain == "page":
                return self._page(QUOTA_PAGE)
            if cls.plain == "private":
                return self._page(PRIVATE_PAGE)
        elif cls.ranged == "quota":
            return self._page(QUOTA_PAGE)
        elif cls.ranged == "private":
            return self._page(PRIVATE_PAGE)
        data = cls.body
        if rng and cls.ranged != "ignore":
            start, end = rng.removeprefix("bytes=").split("-")
            start, end = int(start), min(int(end), len(data) - 1)
            if start >= len(data):
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{len(data)}")
                self.end_headers()
                return
            part = data[start:end + 1]
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{len(data)}")
        else:
            start, part = 0, data
            self.send_response(200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(len(part)))
        self.end_headers()
        if cls.drops_left > 0 and len(part) > 1000:
            cls.drops_left -= 1
            self.wfile.write(part[: len(part) // 2])
            self.wfile.flush()
            time.sleep(0.3)   # let the half body arrive before the connection is cut (Windows drops unsent data on reset)
            self.close_connection = True
            self.connection.shutdown(2)   # the connection drops halfway through the body
            return
        self.wfile.write(part)


@pytest.fixture
def drive(monkeypatch, tmp_path):
    monkeypatch.setenv("CLIPPING_ALLOW_LOCAL_FETCH", "1")
    monkeypatch.setattr(fetch, "CHUNK", MB)
    monkeypatch.setattr(fetch, "_sleep", lambda s: None)
    FakeDrive.seen = []
    FakeDrive.body = bytes(range(256)) * (3 * MB // 256) + b"tail-bytes"   # a little over 3 MB, a short last chunk
    FakeDrive.plain, FakeDrive.ranged, FakeDrive.drops_left = "page", "file", 0
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeDrive)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/file", tmp_path / "x.part"
    server.shutdown()


def test_ranged_chunks_get_the_file_when_a_plain_get_only_gets_the_quota_page(drive):
    url, part = drive
    calls = []
    fetch.download(url, part, lambda done, total, unit, **extra: calls.append((done, total, unit, extra)), drive=True)
    assert part.read_bytes() == FakeDrive.body
    assert all(r and r.startswith("bytes=") for r in FakeDrive.seen)       # never a plain GET
    done, total, unit, extra = calls[-1]
    assert (done, total, unit) == (len(FakeDrive.body), len(FakeDrive.body), "bytes") and "speed" in extra


def test_a_retry_resumes_from_the_bytes_already_on_disk(drive):
    url, part = drive
    part.write_bytes(FakeDrive.body[: MB + 777])
    fetch.download(url, part, drive=True)
    assert part.read_bytes() == FakeDrive.body
    assert FakeDrive.seen[0] == f"bytes={MB + 777}-{2 * MB + 776}"


def test_a_complete_partial_file_is_accepted(drive):
    url, part = drive
    part.write_bytes(FakeDrive.body)
    fetch.download(url, part, drive=True)
    assert part.read_bytes() == FakeDrive.body


def test_a_connection_that_drops_midway_continues_where_it_stopped(drive):
    url, part = drive
    FakeDrive.drops_left = 2
    fetch.download(url, part, drive=True)
    assert part.read_bytes() == FakeDrive.body


def test_a_connection_that_keeps_dropping_waits_and_keeps_the_partial_file(drive):
    url, part = drive
    FakeDrive.drops_left = 99
    with pytest.raises(Deferred) as wait:
        fetch.download(url, part, drive=True)
    assert wait.value.kind == "dropped" and part.exists() and 0 < part.stat().st_size < len(FakeDrive.body), (FakeDrive.seen, part.stat().st_size)


def test_drive_quota_is_a_wait_never_the_wrong_sharing_advice(drive):
    url, part = drive
    FakeDrive.ranged = "quota"
    part.write_bytes(FakeDrive.body[:MB])
    with pytest.raises(Deferred) as wait:
        fetch.download(url, part, drive=True)
    assert wait.value.kind == "quota" and part.stat().st_size == MB     # nothing lost


def test_a_private_drive_file_says_to_share_it(drive):
    url, part = drive
    FakeDrive.ranged = "private"
    with pytest.raises(AppError) as err:
        fetch.download(url, part, drive=True)
    assert "not shared with everyone" in str(err.value) and err.value.code == "not_a_file"


def test_another_host_that_answers_a_page_gets_a_neutral_sentence(drive):
    url, part = drive
    FakeDrive.ranged = "private"
    with pytest.raises(AppError) as err:
        fetch.download(url, part, drive=False)
    assert "web page, not a video" in str(err.value) and "viewable" not in str(err.value)


def test_a_host_that_ignores_ranges_still_delivers_the_whole_file(drive):
    url, part = drive
    FakeDrive.ranged = "ignore"
    fetch.download(url, part, drive=False)
    assert part.read_bytes() == FakeDrive.body


def test_drives_virus_scan_page_is_followed_through_its_form(drive):
    url, part = drive
    base = url.rsplit("/", 1)[0]
    html = (f'<html><body>Google Drive can\'t scan this file for viruses.<form id="download-form" action="{base}/file" method="get">'
            '<input type="hidden" name="id" value="abc"><input type="hidden" name="confirm" value="t"><input type="hidden" name="uuid" value="u-1">'
            "</form></body></html>").encode()
    assert fetch.classify_page(html.decode(), True) == "form"
    assert fetch.confirm_form_url(html.decode(), url) == f"{base}/file?id=abc&confirm=t&uuid=u-1"


def test_page_classes():
    assert fetch.classify_page("<title>Google Drive - Quota exceeded</title>", True) == "quota"
    assert fetch.classify_page("Too many users have viewed or downloaded this file recently", True) == "quota"
    assert fetch.classify_page("You need access", True) == "private"
    assert fetch.classify_page("Sorry, the file you have requested does not exist.", True) == "missing"
    assert fetch.classify_page("Quota exceeded", False) == "page"      # only Drive's pages are read as Drive's


# ------------------------------------------------------------------ the job: waiting, telling the owner, progress

def _queue(db, owner):
    campaign_id = approved_campaign(db, owner)
    with db.session(owner) as conn:
        sources.queue_link(conn, owner, campaign_id, "https://cdn.example.com/Havasu.mp4", "en", "P-1")
    return campaign_id


def test_quota_puts_the_job_back_with_a_time_and_one_plain_alert(db, owner, monkeypatch):
    campaign_id = _queue(db, owner)
    monkeypatch.setattr(sources, "download_to", lambda *a, **k: (_ for _ in ()).throw(Deferred("quota", got=5 * MB, total=100 * MB)))
    assert pipeline.process_one(db)
    with db.session(owner) as conn:
        job = conn.execute("select status, error, run_after, payload from jobs where type = 'fetch_source'").fetchone()
        alerts = conn.execute("select message, severity, entity_id from alerts where type = 'footage_waiting'").fetchall()
        items = progress.overview(conn, owner)["items"]
    assert job["status"] == "queued" and job["payload"]["waits"] == 1
    assert job["run_after"] > dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=2)
    assert "Google Drive limits downloads of this file today" in job["error"] and "make a copy" in job["error"].lower()
    assert "viewable" not in job["error"] and len(alerts) == 1 and str(alerts[0]["entity_id"]) == campaign_id
    waiting = next(i for i in items if i["id"].startswith("fetch-"))
    assert waiting["state"] == "active" and "limits downloads" in waiting["note"]
    assert not pipeline.process_one(db)       # nothing runs before the time


def test_after_the_last_wait_the_job_fails_with_the_manual_way(db, owner, monkeypatch):
    _queue(db, owner)
    with db.session(owner) as conn:
        conn.execute("update jobs set payload = payload || '{\"waits\": 8}' where type = 'fetch_source'")
    monkeypatch.setattr(sources, "download_to", lambda *a, **k: (_ for _ in ()).throw(Deferred("quota", got=0, total=None)))
    pipeline.process_one(db)
    with db.session(owner) as conn:
        job = conn.execute("select status, error from jobs where type = 'fetch_source'").fetchone()
    assert job["status"] == "failed" and "copy of it in your own Drive" in job["error"]


def test_a_finished_fetch_closes_the_waiting_alert(db, owner, monkeypatch, tmp_path):
    campaign_id = _queue(db, owner)
    monkeypatch.setattr(sources, "download_to", lambda *a, **k: (_ for _ in ()).throw(Deferred("dropped", got=MB, total=9 * MB)))
    pipeline.process_one(db)
    video = ffmpeg.make_fixture(tmp_path / "v.mp4", seconds=4)
    monkeypatch.setattr(sources, "download_to", lambda url, dest, report=None: (dest.parent.mkdir(parents=True, exist_ok=True), Path(__import__("shutil").copy(video, dest)))[1])
    with db.session(owner) as conn:
        conn.execute("update jobs set run_after = now() where type = 'fetch_source'")
    pipeline.process_one(db)
    with db.session(owner) as conn:
        assert conn.execute("select count(*) as n from source_assets").fetchone()["n"] == 1, conn.execute("select status, error from jobs").fetchall()
        assert conn.execute("select count(*) as n from alerts where type = 'footage_waiting' and acknowledged_at is null").fetchone()["n"] == 0


def test_progress_reports_mb_speed_and_time_left():
    shown = progress.fetch_progress({"done": 52 * MB, "total": 946 * MB, "unit": "bytes", "speed": int(0.7 * MB)})
    assert (shown["done_mb"], shown["total_mb"], shown["speed_mbps"]) == (52.0, 946.0, 0.7)
    assert shown["eta_s"] == round((946 - 52) * MB / int(0.7 * MB)) and shown["pct"] == 5
    assert shown["detail"] == "52.0 of 946.0 MB, 0.7 MB/s"
    assert progress.fetch_progress(None) is None


def test_a_running_download_shows_in_the_progress_api(db, owner):
    campaign_id = _queue(db, owner)
    from psycopg.types.json import Jsonb
    with db.session(owner) as conn:
        conn.execute("update jobs set status = 'running', progress = %s where type = 'fetch_source'",
                     (Jsonb({"done": 10 * MB, "total": 100 * MB, "unit": "bytes", "speed": MB, "share": 0.1, "eta_s": 90}),))
        item = next(i for i in progress.overview(conn, owner)["items"] if i["id"].startswith("fetch-"))
    assert item["fetch"]["detail"] == "10.0 of 100.0 MB, 1.0 MB/s" and item["eta_s"] == 90 and item["video"] == "Havasu.mp4"
    assert item["campaign_id"] == campaign_id
