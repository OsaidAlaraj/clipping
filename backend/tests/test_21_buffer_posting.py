"""Posting through Buffer: the GraphQL adapter against a fake Buffer server (httpx.MockTransport), the one-file media host on a real
local socket, and the swipe-right flow end to end. No network, no real token."""
from __future__ import annotations

import datetime as dt
import json

import httpx
import pytest

from clipping import pipeline, publish
from clipping.adapters import buffer_publishing, media_host, publishing
from clipping.alerts import registry
from clipping.db import Actor
from test_18_post_targets import ALL, Posting, posting  # noqa: F401  (the fixture)
from test_20_swipe_confirm import swipe, swipe_clip

TOKEN = "buf-test-token-123456"


class FakeBuffer:
    """A small stateful stand-in for api.buffer.com: organizations, channels, createPost, post."""

    def __init__(self):
        self.channels = [
            {"id": "ch_ig", "name": "clipmind.official", "displayName": "ClipMind", "service": "instagram", "serviceId": "1", "isLocked": False, "isDisconnected": False},
            {"id": "ch_yt", "name": "ClipMind", "displayName": "ClipMind", "service": "youtube", "serviceId": "2", "isLocked": False, "isDisconnected": False},
            {"id": "ch_tt", "name": "clipmind", "displayName": "clipmind", "service": "tiktok", "serviceId": "3", "isLocked": False, "isDisconnected": False},
        ]
        self.posts: dict[str, dict] = {}
        self.requests: list[dict] = []
        self.create_answer = None       # override: a dict returned as createPost's value
        self.status = "scheduled"
        self.link = "https://www.instagram.com/reel/AbC123/"
        self.fail_with: httpx.Response | Exception | None = None

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        self.requests.append({"headers": dict(request.headers), "body": body})
        if self.fail_with is not None:
            if isinstance(self.fail_with, Exception):
                raise self.fail_with
            return self.fail_with
        q, v = body["query"], body["variables"]
        if "organizations" in q:
            return self.ok({"account": {"organizations": [{"id": "org1"}]}})
        if "channels(" in q:
            return self.ok({"channels": self.channels})
        if "createPost" in q:
            if self.create_answer is not None:
                return self.ok({"createPost": self.create_answer})
            pid = f"post{len(self.posts) + 1:04d}"
            self.posts[pid] = v["input"]
            return self.ok({"createPost": {"post": {"id": pid, "status": "scheduled", "dueAt": v["input"].get("dueAt")}}})
        if "post(" in q:
            return self.ok({"post": {"id": v["input"]["id"], "status": self.status, "externalLink": self.link if self.status == "sent" else None,
                                     "sentAt": None, "error": {"message": "Media could not be fetched."} if self.status == "error" else None}})
        return httpx.Response(400, json={"errors": [{"message": "unknown"}]})

    @staticmethod
    def ok(data):
        return httpx.Response(200, json={"data": data})

    def creates(self):
        return [r for r in self.requests if "createPost" in r["body"]["query"]]


@pytest.fixture
def buffer(monkeypatch):
    fake = FakeBuffer()
    monkeypatch.setenv("BUFFER_ACCESS_TOKEN", TOKEN)
    monkeypatch.setattr(buffer_publishing, "http_client", lambda timeout=0: httpx.Client(transport=httpx.MockTransport(fake)))
    monkeypatch.setattr(buffer_publishing, "expose", lambda path, ttl_s=0: media_host.Hosted("https://laptop.ts.net/m/tok.mp4", "tok", "funnel"))
    monkeypatch.delenv("CLIPPING_PUBLISH_DRY_RUN", raising=False)
    buffer_publishing._HOSTED.clear()
    return fake


@pytest.fixture
def video(tmp_path):
    path = tmp_path / "clip.mp4"
    path.write_bytes(b"0123456789" * 100)
    return str(path)


def call(db, owner, method, request):
    with db.session(owner) as conn:
        result, _ = registry.call(conn, "publishing", method, request, owner.operator_id, provider="buffer")
    return result


def send(db, owner, platform, video, handle="clipmind.official", caption="A caption #clip"):
    return call(db, owner, "publish_video", {"connection_id": None, "platform": platform, "file_path": video, "caption": caption,
                                              "options": {"privacy": "public", "paid_partnership": True}, "handle": handle})


# ------------------------------------------------------------------ the adapter

def test_instagram_reel_is_created_once_with_channel_video_url_reel_type_and_a_due_time_about_a_minute_ahead(db, owner, video, buffer):
    result = send(db, owner, "instagram_reels", video)
    assert result == {"state": "processing", "platform_post_id": "post0001", "url": None, "reason": None}
    [create] = buffer.creates()
    sent = create["body"]["variables"]["input"]
    assert sent["channelId"] == "ch_ig" and sent["text"] == "A caption #clip" and sent["schedulingType"] == "automatic"
    assert sent["assets"] == [{"video": {"url": "https://laptop.ts.net/m/tok.mp4"}}]
    assert sent["metadata"] == {"instagram": {"type": "reel", "shouldShareToFeed": True}} and sent["mode"] == "customScheduled"
    due = dt.datetime.strptime(sent["dueAt"], "%Y-%m-%dT%H:%M:%S.000Z").replace(tzinfo=dt.timezone.utc)
    assert 40 <= (due - dt.datetime.now(dt.timezone.utc)).total_seconds() <= 80
    assert create["headers"]["authorization"] == f"Bearer {TOKEN}"


def test_youtube_and_tiktok_use_their_own_channel_and_metadata(db, owner, video, buffer):
    send(db, owner, "youtube_shorts", video, handle="ClipMind", caption="Title line\nmore")
    send(db, owner, "tiktok", video, handle="@clipmind")
    yt, tt = (c["body"]["variables"]["input"] for c in buffer.creates())
    assert yt["channelId"] == "ch_yt" and yt["metadata"]["youtube"]["title"] == "Title line" and yt["metadata"]["youtube"]["type"] == "short"
    assert tt["channelId"] == "ch_tt" and "tiktok" in tt["metadata"]


def test_a_full_channel_is_a_failed_post_with_a_plain_sentence(db, owner, video, buffer):
    buffer.create_answer = {"message": "You have reached the limit of scheduled posts for this channel."}
    result = send(db, owner, "instagram_reels", video)
    assert result["state"] == "failed" and "10 queued posts per channel" in result["reason"]


def test_a_refusal_from_buffer_is_failed_and_closes_the_public_link(db, owner, video, buffer, monkeypatch):
    closed = []
    monkeypatch.setattr(buffer_publishing, "release", lambda hosted: closed.append(hosted))
    buffer.create_answer = {"message": "Video format not supported"}
    result = send(db, owner, "instagram_reels", video)
    assert result["state"] == "failed" and "Video format not supported" in result["reason"] and len(closed) == 1


def test_no_matching_channel_fails_before_anything_is_hosted_or_sent(db, owner, video, buffer, monkeypatch):
    hosted = []
    monkeypatch.setattr(buffer_publishing, "expose", lambda *a, **k: hosted.append(1))
    buffer.channels = [c for c in buffer.channels if c["service"] != "tiktok"]
    result = send(db, owner, "tiktok", video)
    assert result["state"] == "failed" and "No usable TikTok channel" in result["reason"] and not hosted and not buffer.creates()


def test_two_channels_with_no_handle_match_is_ambiguous_not_a_guess(db, owner, video, buffer):
    buffer.channels.append({**buffer.channels[0], "id": "ch_ig2", "name": "other", "displayName": "other", "serviceId": "9"})
    result = send(db, owner, "instagram_reels", video, handle="nobody")
    assert result["state"] == "failed" and "which Buffer Instagram channel" in result["reason"] and not buffer.creates()


def test_dry_run_finds_the_channel_but_never_hosts_or_creates(db, owner, video, buffer, monkeypatch):
    monkeypatch.setenv("CLIPPING_PUBLISH_DRY_RUN", "1")
    result = send(db, owner, "instagram_reels", video)
    assert result["state"] == "failed" and result["reason"].startswith("Dry run:") and "Nothing was sent" in result["reason"]
    assert not buffer.creates()


def test_rate_limit_bad_token_and_missing_token_are_plain_failures_nothing_queued(db, owner, video, buffer, monkeypatch):
    buffer.fail_with = httpx.Response(429, headers={"Retry-After": "600"}, json={})
    assert "request limit" in send(db, owner, "instagram_reels", video)["reason"]
    buffer.fail_with = httpx.Response(401, json={})
    assert "rejected the access token" in send(db, owner, "instagram_reels", video)["reason"]
    monkeypatch.delenv("BUFFER_ACCESS_TOKEN")
    assert "BUFFER_ACCESS_TOKEN is missing" in send(db, owner, "instagram_reels", video)["reason"]


def test_an_unreadable_answer_after_the_post_was_sent_is_needs_check_never_a_guess(db, owner, video, buffer):
    buffer.create_answer = {"post": {"status": "scheduled"}}                  # no id
    assert send(db, owner, "instagram_reels", video)["state"] == "needs_check"
    buffer.create_answer = None
    original = buffer.__call__

    def boom(request):
        if "createPost" in json.loads(request.content)["query"]:
            raise httpx.ReadTimeout("slow")
        return original(request)

    buffer.__class__.__call__, saved = (lambda self, r: boom(r)), buffer.__class__.__call__
    try:
        assert send(db, owner, "instagram_reels", video)["state"] == "needs_check"
    finally:
        buffer.__class__.__call__ = saved


def test_the_token_never_appears_in_any_result(db, owner, video, buffer):
    buffer.fail_with = httpx.Response(500, text=f"boom {TOKEN}")
    assert TOKEN not in json.dumps(send(db, owner, "instagram_reels", video))


def test_status_sent_is_published_with_the_link_scheduled_is_processing_error_is_failed(db, owner, buffer):
    ask = lambda: call(db, owner, "check_status", {"connection_id": None, "platform": "instagram_reels", "platform_post_id": "post0001"})
    assert ask()["state"] == "processing"
    buffer.status = "sent"
    assert ask() == {"state": "published", "platform_post_id": "post0001", "url": buffer.link, "reason": None}
    buffer.status = "error"
    failed = ask()
    assert failed["state"] == "failed" and "Media could not be fetched." in failed["reason"]
    buffer.status = "weird"
    assert ask()["state"] == "needs_check"


# ------------------------------------------------------------------ the media host

def _get(url, **kw):
    return httpx.get(url, **kw)


@pytest.fixture
def local_host(tmp_path, monkeypatch):
    monkeypatch.setenv("CLIPPING_FUNNEL_ORIGIN", "https://laptop.example.ts.net")
    monkeypatch.setenv("CLIPPING_FUNNEL_PORT", "0")
    media_host.stop_server()
    server = media_host.start_server(0)
    yield f"http://127.0.0.1:{server.server_address[1]}"
    media_host.stop_server()


def test_the_host_serves_only_the_registered_clip_by_its_random_path_with_range_support(tmp_path, local_host):
    clip, other = tmp_path / "a.mp4", tmp_path / "secret.txt"
    clip.write_bytes(bytes(range(100)))
    other.write_text("private")
    hosted = media_host.expose(clip)
    assert hosted.url.startswith("https://laptop.example.ts.net/m/") and hosted.url.endswith(".mp4") and len(hosted.token) >= 40
    path = "/m/" + hosted.token + ".mp4"
    full = _get(local_host + path)
    assert full.status_code == 200 and full.content == clip.read_bytes() and full.headers["content-type"] == "video/mp4"
    part = _get(local_host + path, headers={"Range": "bytes=10-19"})
    assert part.status_code == 206 and part.content == bytes(range(10, 20)) and part.headers["content-range"] == "bytes 10-19/100"
    assert _get(local_host + path, headers={"Range": "bytes=500-"}).status_code == 416
    for wrong in ("/", "/m/", "/m/nope.mp4", "/m/" + "a" * 30 + ".mp4", "/secret.txt", "/m/../secret.txt", f"/m/{hosted.token}.txt"):
        assert _get(local_host + wrong).status_code == 404
    assert _get(local_host + path).status_code == 200
    media_host.release(hosted)
    assert _get(local_host + path).status_code == 404


def test_a_link_stops_working_after_its_time(tmp_path, local_host):
    clip = tmp_path / "a.mp4"
    clip.write_bytes(b"x" * 10)
    hosted = media_host.expose(clip, ttl_s=0.05)
    import time

    time.sleep(0.15)
    assert _get(local_host + "/m/" + hosted.token + ".mp4").status_code == 404


def test_a_missing_file_or_unset_host_gives_a_plain_error(tmp_path, monkeypatch):
    with pytest.raises(media_host.MediaHostError, match="missing"):
        media_host.expose(tmp_path / "nope.mp4")
    monkeypatch.setenv("CLIPPING_MEDIA_HOST", "r2")
    clip = tmp_path / "a.mp4"
    clip.write_bytes(b"x")
    for name in ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET", "R2_PUBLIC_BASE"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(media_host.MediaHostError, match="R2_ACCOUNT_ID"):
        media_host.expose(clip)
    monkeypatch.setenv("CLIPPING_MEDIA_HOST", "ftp")
    with pytest.raises(media_host.MediaHostError, match="funnel or r2"):
        media_host.expose(clip)


# ------------------------------------------------------------------ swipe-right end to end

def route_buffer(monkeypatch, buffer):
    monkeypatch.setenv("CLIPPING_USE_FAKES", "0")
    monkeypatch.setenv("CLIPPING_POSTING_ROUTE", "buffer")
    assert publish.via_buffer()


def test_only_a_swipe_confirm_queues_posts_and_each_platform_goes_to_buffer_with_its_own_result(posting, buffer, monkeypatch):
    clip = swipe_clip(posting)
    route_buffer(monkeypatch, buffer)
    assert posting.rows("select count(*) as n from post_targets")[0]["n"] == 0
    assert not buffer.creates()                                           # nothing happens before the owner's swipe
    result = swipe(posting, clip)
    assert [t["platform"] for t in result["targets"]] == ALL and not any(t["manual"] for t in result["targets"])
    assert not buffer.creates()                                           # queued for later: the Undo window comes first
    posting.force_state_all = None
    for row in posting.rows("select id from post_targets"):
        posting.run_stage(pipeline.stage_publish, row["id"])
    states = {r["platform"]: r["state"] for r in posting.rows("select platform, state from post_targets")}
    assert states == {p: "processing" for p in ALL} and len(buffer.creates()) == 3
    buffer.status = "sent"
    for row in posting.rows("select id, platform, platform_post_id from post_targets where platform = 'instagram_reels'"):
        posting.run_stage(pipeline.stage_post_status, row["id"])
    done = posting.targets()
    assert done["instagram_reels"]["state"] == "published" and done["instagram_reels"]["url"] == buffer.link


def test_one_platform_failing_is_recorded_on_its_own_target_in_plain_words_and_the_others_still_go(posting, buffer, monkeypatch):
    clip = swipe_clip(posting)
    route_buffer(monkeypatch, buffer)
    buffer.channels = [c for c in buffer.channels if c["service"] != "tiktok"]
    swipe(posting, clip)
    for row in posting.rows("select id from post_targets"):
        posting.run_stage(pipeline.stage_publish, row["id"])
    targets = posting.targets()
    assert targets["tiktok"]["state"] == "failed" and "No usable TikTok channel" in targets["tiktok"]["reason"]
    assert targets["instagram_reels"]["state"] == "processing" and targets["youtube_shorts"]["state"] == "processing"


def test_undo_before_the_send_cancels_everything_and_nothing_reaches_buffer(posting, buffer, monkeypatch):
    clip = swipe_clip(posting)
    route_buffer(monkeypatch, buffer)
    result = swipe(posting, clip)
    with posting.db.session(posting.owner) as conn:
        publish.swipe_undo(conn, posting.owner, clip, result["review"]["id"])
    for row in posting.rows("select id from post_targets"):
        posting.run_stage(pipeline.stage_publish, row["id"])
    assert not buffer.creates() and {r["state"] for r in posting.rows("select state from post_targets")} == {"cancelled"}


def test_with_the_fakes_on_nothing_changes_the_routing(posting, monkeypatch):
    monkeypatch.setenv("CLIPPING_POSTING_ROUTE", "buffer")
    assert publishing.provider_name() == "fake" and not publish.via_buffer()
