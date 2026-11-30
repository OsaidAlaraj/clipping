"""Publishing round P1 (2026-11-30): Buffer channel links, automatic checks, alerts with a choice, drafts pre-approval, the caption.
Fake Buffer only (the FakeBuffer of test_21); no real post is ever created."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from clipping import api, buffer_link, pipeline, publish
from test_18_post_targets import ALL, Posting, posting  # noqa: F401  (the fixture)
from test_20_swipe_confirm import swipe, swipe_clip
from test_21_buffer_posting import FakeBuffer, TOKEN, buffer, route_buffer, send, video  # noqa: F401

IG = {"id": "ch_ig", "name": "clipmind.official", "displayName": "ClipMind", "service": "instagram", "serviceId": "1", "isLocked": False, "isDisconnected": False}


def acct(handle, platform, **more):
    return {"id": f"id-{handle}", "handle": handle, "platform": platform, "buffer_channel_id": None, **more}


# ------------------------------------------------------------------ 1. linking accounts to Buffer channels

def test_the_plan_adopts_the_instagram_placeholder_and_removes_the_other_placeholders():
    accounts = [acct("sample_owner_ig", "instagram_reels"), acct("sample_owner_yt", "youtube_shorts"), acct("j", "tiktok")]
    planned = buffer_link.plan([IG], accounts, {"id-sample_owner_ig": 4, "id-j": 2})
    assert [(x["account"], x["handle"], x["channel_id"]) for x in planned["adopt"]] == [("sample_owner_ig", "clipmind.official", "ch_ig")]
    assert {x["account"]: x["how"].split(" ")[0] for x in planned["remove"]} == {"sample_owner_yt": "deleted", "j": "retired"}
    text = " ".join(buffer_link.describe(planned))
    assert "Turn the placeholder @sample_owner_ig into @clipmind.official" in text and "Remove the placeholder @j" in text


def test_a_channel_matching_an_account_handle_is_linked_not_adopted_and_locked_channels_are_skipped():
    accounts = [acct("clipmind.official", "instagram_reels"), acct("sample_owner_ig", "instagram_reels")]
    locked = {**IG, "id": "ch_x", "name": "other", "isLocked": True}
    planned = buffer_link.plan([IG, locked, {**IG, "id": "ch_p", "service": "pinterest"}], accounts)
    assert [x["channel_id"] for x in planned["link"]] == ["ch_ig"] and not planned["adopt"] and not planned["create"]
    assert [x["account"] for x in planned["remove"]] == ["sample_owner_ig"] and len(planned["skipped"]) == 2


def test_a_channel_with_no_account_and_no_placeholder_creates_the_account():
    planned = buffer_link.plan([IG], [acct("real_yt", "youtube_shorts")])
    assert [x["handle"] for x in planned["create"]] == ["clipmind.official"] and not planned["remove"]


def test_applying_links_the_account_shows_in_the_api_and_a_second_run_changes_nothing(posting):
    owner = posting.owner
    with posting.db.session(owner) as conn:
        accounts = conn.execute("select * from accounts").fetchall()
        refs = buffer_link.references_of(conn, [str(a["id"]) for a in accounts])
        planned = buffer_link.plan([IG], [{**a, "handle": a["handle"]} for a in accounts], refs)
    assert [x["channel_id"] for x in planned["adopt"] + planned["create"]] == ["ch_ig"]      # own_ig is not named like the channel
    with posting.db.session(owner) as conn:
        buffer_link.apply(conn, owner.operator_id, planned)
    api._owner = owner
    accounts = {a["handle"]: a for a in TestClient(api.app).get("/api/reference").json()["accounts"]}
    linked = [a for a in accounts.values() if a["buffer"]["linked"]]
    assert len(linked) == 1 and linked[0]["handle"] == "clipmind.official" and linked[0]["buffer"]["channel_id"] == "ch_ig"
    assert all(not a["buffer"]["linked"] and "Not linked" in a["buffer"]["sentence"] for a in accounts.values() if a not in linked)
    with posting.db.session(owner) as conn:
        again = buffer_link.plan([IG], conn.execute("select * from accounts").fetchall())
    assert not (again["link"] or again["adopt"] or again["create"]) and len(again["already"]) == 1


def test_the_worker_sends_to_the_linked_channel_even_when_the_handle_matches_nothing(db, owner, video, buffer):
    buffer.channels.append({**IG, "id": "ch_ig2", "name": "second", "displayName": "second", "serviceId": "7"})
    from clipping.alerts import registry

    with db.session(owner) as conn:
        result, _ = registry.call(conn, "publishing", "publish_video", {
            "connection_id": None, "platform": "instagram_reels", "file_path": video, "caption": "hi", "options": {},
            "handle": "nobody", "buffer_channel_id": "ch_ig2"}, owner.operator_id, provider="buffer")
    assert result["state"] == "processing" and buffer.creates()[0]["body"]["variables"]["input"]["channelId"] == "ch_ig2"


def test_a_linked_channel_that_is_gone_fails_with_a_plain_sentence_and_sends_nothing(db, owner, video, buffer):
    from clipping.alerts import registry

    with db.session(owner) as conn:
        result, _ = registry.call(conn, "publishing", "publish_video", {
            "connection_id": None, "platform": "instagram_reels", "file_path": video, "caption": "hi", "options": {},
            "handle": "x", "buffer_channel_id": "ch_missing"}, owner.operator_id, provider="buffer")
    assert result["state"] == "failed" and "linked to this Instagram account is gone" in result["reason"] and not buffer.creates()


def test_list_channels_is_read_only_and_never_returns_the_token(db, owner, buffer):
    from clipping.adapters.buffer_publishing import BufferPublishing

    channels = BufferPublishing({}).list_channels()
    assert [c["id"] for c in channels] == ["ch_ig", "ch_yt", "ch_tt"] and TOKEN not in str(channels)
    assert not buffer.creates() and all("mutation" not in r["body"]["query"] for r in buffer.requests)
