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


# ------------------------------------------------------------------ 2. the checks the system does itself

import json

from psycopg.types.json import Jsonb

from clipping import post_checks
from clipping.alerts import registry
from clipping.db import Actor


def system(p, sql, *args):
    with p.db.session(Actor.system()) as conn:
        conn.execute(sql, args)


def set_rules(p, patch: dict):
    system(p, "update campaign_versions set rules_json = rules_json || %s", Jsonb(patch))


PREAPPROVAL = {"spec": {"items": [{"key": "submission.drafts_preapproval", "status": "stated", "value": True, "source_quote": "Drafts must be pre-approved."}]}}


def test_a_swipe_with_the_right_account_file_and_brief_lists_no_checks_at_all(posting):
    clip = swipe_clip(posting)
    result = swipe(posting, clip)
    assert len(result["targets"]) == 3 and "checks" not in result and not any(a["id"] in ("account", "file_changed", "brief_changed") for a in result["alerts"])
    options = {o["platform"]: o for o in publish_options(posting, clip)}
    assert all(o["checks"] == [] for o in options.values()) and all(o["draft_only"] is False for o in options.values())


def publish_options(p, clip):
    with p.db.session(p.owner) as conn:
        return publish.post_options(conn, p.owner, clip)["platforms"]


def test_a_changed_video_file_refuses_the_swipe_with_one_plain_sentence_and_the_clip_stays_in_the_feed(posting):
    clip = swipe_clip(posting)
    with posting.db.session(posting.owner) as conn:
        path = registry.get(conn, "storage").path(conn.execute("select file_path from clips where id = %s", (clip,)).fetchone()["file_path"])
    path.write_bytes(path.read_bytes() + b"tampered")
    with pytest.raises(post_checks.ChecksFailed) as err:
        swipe(posting, clip)
    assert err.value.code == "checks_failed" and "not the version you accepted" in str(err.value)
    assert {c["id"] for c in err.value.extra["checks"]} == {"file_changed"} and len(err.value.extra["checks"]) == 3     # one per platform
    assert posting.rows("select status from clips where id = %s", clip)[0]["status"] == "ready_for_review"
    assert posting.rows("select count(*) as n from post_targets where clip_id = %s", clip)[0]["n"] == 0


def test_a_brief_that_changed_since_the_clip_was_accepted_refuses_with_a_sentence_to_approve_again(posting):
    clip = swipe_clip(posting)
    system(posting, "update campaigns set status = 'pending_approval'")
    with pytest.raises(post_checks.ChecksFailed) as err:
        swipe(posting, clip)
    assert {c["id"] for c in err.value.extra["checks"]} == {"brief_changed"} and "Approve the campaign again" in str(err.value)


def test_a_failed_check_over_the_api_carries_its_sentences(posting):
    clip = swipe_clip(posting)
    system(posting, "update campaigns set status = 'pending_approval'")
    api._owner = posting.owner
    reply = TestClient(api.app).post(f"/api/clips/{clip}/swipe", json={"request_id": "x"})
    assert reply.status_code == 400 and reply.json()["code"] == "checks_failed" and reply.json()["checks"][0]["id"] == "brief_changed"


# ------------------------------------------------------------------ 3. the posting window is an alert with a choice

def test_outside_the_window_the_swipe_schedules_inside_it_and_says_so_with_a_choice_to_post_now(posting):
    posting.at(4, 10)
    clip = swipe_clip(posting)
    result = swipe(posting, clip)
    alert = next(a for a in result["alerts"] if a["id"] == "outside_window" and a["platform"] == "tiktok")
    assert "04:10" in alert["sentence"] and "09:00 to 22:00" in alert["sentence"] and alert["applied"] == "window"
    assert [c["id"] for c in alert["choices"]] == ["now", "window"]
    assert all(t["scheduled_at"].astimezone().hour >= 9 for t in result["targets"])


def test_the_swipe_can_post_now_outside_the_window(posting):
    posting.at(4, 10)
    clip = swipe_clip(posting)
    with posting.db.session(posting.owner) as conn:
        result = publish.swipe_confirm(conn, posting.owner, clip, "now-1", timing="now")
    assert min(t["scheduled_at"].astimezone().hour for t in result["targets"]) == 4
    assert next(a for a in result["alerts"] if a["id"] == "outside_window")["applied"] == "now"


def test_choosing_post_now_after_the_swipe_moves_the_waiting_posts_but_never_before_the_undo_window(posting):
    import datetime as dt

    posting.unpin()                                                       # the real clock: the undo hold is measured from the accept time
    hour = dt.datetime.now().astimezone().hour
    window = {"start": f"{(hour + 3) % 24:02d}:00", "end": f"{(hour + 5) % 24:02d}:00"}     # a window that is not open now
    system(posting, "update accounts set posting_window = %s", Jsonb(window))
    clip = swipe_clip(posting)
    swipe(posting, clip)
    now = dt.datetime.now(dt.timezone.utc)
    before = [r["scheduled_at"] for r in posting.rows("select scheduled_at from post_targets")]
    assert all((t - now).total_seconds() > 2 * 3600 for t in before)
    with posting.db.session(posting.owner) as conn:
        moved = publish.set_timing(conn, posting.owner, clip, "now")["targets"]
    assert len(moved) == 3
    first = min(m["scheduled_at"] for m in moved)
    assert 5 < (first - now).total_seconds() < 90                         # after the 10 s undo window, not hours later
    jobs = posting.rows("select run_after, payload->>'target_id' as t from jobs where type = 'publish'")
    assert {str(j["t"]): j["run_after"] for j in jobs} == {m["id"]: m["scheduled_at"] for m in moved}
    with pytest.raises(Exception, match="post now"):
        with posting.db.session(posting.owner) as conn:
            publish.set_timing(conn, posting.owner, clip, "later")


def test_the_timing_choice_works_over_the_api(posting):
    posting.at(4, 10)
    clip = swipe_clip(posting)
    api._owner = posting.owner
    client = TestClient(api.app)
    assert client.post(f"/api/clips/{clip}/swipe", json={"request_id": "t1"}).status_code == 200
    assert client.post(f"/api/clips/{clip}/post-timing", json={"timing": "now"}).status_code == 200


# ------------------------------------------------------------------ 4. drafts that need pre-approval

def test_a_pre_approval_campaign_swipe_saves_a_buffer_draft_says_so_and_never_publishes(posting, buffer, monkeypatch):
    set_rules(posting, PREAPPROVAL)
    clip = swipe_clip(posting)
    route_buffer(monkeypatch, buffer)
    result = swipe(posting, clip)
    assert "drafts approved before anything is posted" in result["notice"] and all(t["draft_only"] for t in result["targets"])
    for row in posting.rows("select id from post_targets"):
        posting.run_stage(pipeline.stage_publish, row["id"])
    sent = [c["body"]["variables"]["input"] for c in buffer.creates()]
    assert len(sent) == 3 and all(i["saveToDraft"] is True and i["mode"] == "addToQueue" and "dueAt" not in i for i in sent)
    states = {r["platform"]: r for r in posting.rows("select platform, state, reason from post_targets")}
    assert {s["state"] for s in states.values()} == {"draft"} and "Nothing is published" in states["instagram_reels"]["reason"]
    assert posting.posts() == []                                                    # no post row until a public link exists
    assert any("Saved as a draft in Buffer" in r["message"] for r in posting.rows("select message from alerts"))


def test_without_the_rule_the_post_is_scheduled_not_a_draft(posting, buffer, monkeypatch):
    clip = swipe_clip(posting)
    route_buffer(monkeypatch, buffer)
    assert swipe(posting, clip)["notice"] is None
    for row in posting.rows("select id from post_targets"):
        posting.run_stage(pipeline.stage_publish, row["id"])
    assert all("saveToDraft" not in c["body"]["variables"]["input"] and "dueAt" in c["body"]["variables"]["input"] for c in buffer.creates())


def test_a_pre_approval_campaign_is_never_posted_directly_by_a_route_that_cannot_save_drafts(posting):
    set_rules(posting, PREAPPROVAL)
    clip = swipe_clip(posting)
    swipe(posting, clip)
    for row in posting.rows("select id from post_targets"):
        posting.run_stage(pipeline.stage_publish, row["id"])
    assert posting.calls() == []                                                    # the fake platform was never called
    states = posting.rows("select state, reason from post_targets")
    assert {s["state"] for s in states} == {"cancelled"} and all("draft" in s["reason"] for s in states)


def test_the_post_options_say_the_campaign_needs_drafts(posting):
    set_rules(posting, PREAPPROVAL)
    clip = swipe_clip(posting)
    with posting.db.session(posting.owner) as conn:
        options = publish.post_options(conn, posting.owner, clip)
    assert "drafts approved" in options["notice"] and all(p["draft_only"] for p in options["platforms"])


# ------------------------------------------------------------------ 5. the caption

DISCLOSURE = "#ad"
RULES = {"content_rules": [{"text": "Tag @meetjoey and @street_bike_tommy in every caption", "category": "caption", "requirement": "required"},
                           {"text": "Use #joeyxtommy", "category": "caption", "requirement": "required"}],
         "disclosure": {"required_by_brief": True}}


def test_the_required_disclosure_goes_first_and_missing_mentions_and_tags_are_added_nothing_else():
    text, added = post_checks.complete_caption("Spare parts boat. Chase speed? @meetjoey", RULES, DISCLOSURE)
    assert text == "#ad Spare parts boat. Chase speed? @meetjoey @street_bike_tommy #joeyxtommy"
    assert added == ["#ad", "@street_bike_tommy", "#joeyxtommy"]


def test_a_complete_caption_is_left_alone_and_a_disclosure_in_the_wrong_place_moves_to_the_front():
    ok = "#ad Fast boat @meetjoey @street_bike_tommy #joeyxtommy"
    assert post_checks.complete_caption(ok, RULES, DISCLOSURE) == (ok, [])
    text, _ = post_checks.complete_caption("Fast boat #ad @meetjoey @street_bike_tommy #joeyxtommy", RULES, DISCLOSURE)
    assert text.startswith("#ad Fast boat") and text.count("#ad") == 1


def test_no_disclosure_is_added_when_the_brief_does_not_require_one():
    text, added = post_checks.complete_caption("Fast boat", {"content_rules": []}, DISCLOSURE)
    assert text == "Fast boat" and added == []


def test_the_caption_comes_back_in_full_with_what_was_added_and_the_owner_can_edit_it(posting):
    clip = swipe_clip(posting)
    set_rules(posting, {"content_rules": RULES["content_rules"]})
    ig = next(o for o in publish_options(posting, clip) if o["platform"] == "instagram_reels")
    assert ig["caption"]["editable"] and "@meetjoey" in ig["caption"]["text"] and "#joeyxtommy" in ig["caption"]["text"]
    assert ig["caption"]["length"] == len(ig["caption"]["text"]) and ig["caption"]["limit"] == 2200
    api._owner = posting.owner
    client = TestClient(api.app)
    assert client.put(f"/api/clips/{clip}/caption", json={"text": "My own words only"}).status_code == 200
    ig = next(o for o in publish_options(posting, clip) if o["platform"] == "instagram_reels")
    assert "My own words only" in ig["caption"]["text"] and "@meetjoey" in ig["caption"]["text"]   # the brief's requirements still ride along
    assert client.put(f"/api/clips/{clip}/caption", json={"text": "  "}).status_code == 400


def test_the_worker_sends_the_completed_caption(posting, buffer, monkeypatch):
    set_rules(posting, {"content_rules": RULES["content_rules"]})
    clip = swipe_clip(posting)
    route_buffer(monkeypatch, buffer)
    swipe(posting, clip)
    for row in posting.rows("select id from post_targets"):
        posting.run_stage(pipeline.stage_publish, row["id"])
    texts = [c["body"]["variables"]["input"]["text"] for c in buffer.creates()]
    assert len(texts) == 3 and all("@meetjoey" in t and "@street_bike_tommy" in t and "#joeyxtommy" in t for t in texts)


def test_a_caption_too_long_for_the_platform_is_an_alert_not_a_lock(posting):
    clip = swipe_clip(posting)
    api._owner = posting.owner
    TestClient(api.app).put(f"/api/clips/{clip}/caption", json={"text": "x" * 2300})
    result = swipe(posting, clip)
    assert any(a["id"] == "caption_too_long" and a["platform"] == "instagram_reels" and "2200" in a["sentence"] for a in result["alerts"])
    assert len(result["targets"]) == 3


def test_hashtags_are_not_invented_from_vague_words():
    from clipping import caption_lab

    talk = "This is kind of my spare parts boat. Would you chase more horsepower or keep it simple? A little around the start, horsepower matters, the boat matters."
    tags = caption_lab.hashtag_candidates(talk, "en")
    assert "#little" not in tags and "#around" not in tags and "#start" not in tags
    assert "#horsepower" in tags and "#boat" in tags
