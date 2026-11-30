"""Intake round B1 (P36, P37, P40, P42): the real Joey x Streetbike Tommy page, the link filter, the clipper payload, the edit model,
and junk model answers for every new field. No network: the model is absent or a junk stub."""
from __future__ import annotations

from pathlib import Path

import pytest

from clipping import brief_edit, brief_links, brief_spec, brief_wiring, campaigns
from clipping.core import AppError

JOEY = (Path(__file__).parent / "data" / "joey_brief.md").read_text(encoding="utf-8")


def joey() -> dict:
    return brief_spec.build_spec(JOEY, None)


def val(spec, key):
    return brief_spec.values(spec, key)


# ------------------------------------------------------------------ extractor on the real page (rule pass alone)

def test_joey_money_fields_are_read_from_label_and_value_lines():
    s = joey()
    assert val(s, "payout.rate_per_1k") == [2] and val(s, "payout.model") == ["cpm"]
    assert val(s, "payout.min_payout") == [1] and val(s, "payout.max_per_clip") == [100]
    assert val(s, "payout.budget_total") == [2500] and val(s, "payout.budget_used") == [220] and val(s, "payout.budget_remaining") == [2280]


def test_joey_rules_that_were_missing_now_show():
    s = joey()
    assert val(s, "submission.drafts_preapproval") == [True]
    assert val(s, "sources.approved_only") == [True]
    types = {v["type"] for v in val(s, "account.requirements")}
    assert {"approved_accounts", "analytics_may_be_requested", "public_account"} <= types
    rules = " ".join(val(s, "assets.logo_rules")).lower()
    assert "intact and legible" in rules and "crop" in rules and "cover" in rules


def test_quotes_carry_no_image_addresses():
    for i in joey()["items"]:
        assert "![" not in str(i.get("source_quote") or "") and "_files/" not in str(i.get("source_quote") or "")


def test_a_field_the_brief_does_not_mention_is_not_stated_never_an_error():
    s = joey()
    assert any(i["key"] == "audience.language" and i["status"] == "unclear" and i["value"] is None for i in s["items"])
    assert s["blocking"] == []


def test_the_spec_wins_over_the_old_reader_on_payout():
    rules = {"payout": {"currency": "USD", "quotes": {}, "max_payout_per_clip": 1, "budget_total": None}}
    decisions = brief_wiring.apply(rules, joey())
    assert rules["payout"]["max_payout_per_clip"] == 100 and rules["payout"]["budget_remaining"] == 2280
    assert any("maximum payout per clip" in d["text"] for d in decisions)
    assert any(d["id"] == "drafts_preapproval" for d in decisions)


# ------------------------------------------------------------------ links

def test_only_reference_links_survive_with_their_real_addresses():
    links = brief_links.classify_all(JOEY)
    by_kind = {l["kind"]: l for l in links}
    assert {"reference_file", "example_clip", "footage"} <= set(by_kind)
    assert by_kind["footage"]["url"].startswith("https://drive.google.com/file/d/1xqpQFfGPU7DM9xbvcW-pQleEvCmUgg04")
    assert by_kind["reference_file"]["url"].endswith(".zip")
    assert len([l for l in links if l["kind"] == "example_clip"]) == 2
    assert all("_files/" not in l["url"] and not l["url"].endswith(".svg") for l in links)
    assert not any("/c/home" in l["url"] or "meetjoey" in l["url"] for l in links)


def test_the_clipper_link_list_restores_addresses_to_copied_text():
    text = "Reference materials\nEXAMPLE CLIP #1\nFOOTAGE\nBrief\nhi"
    merged = brief_links.merge_page_links(text, [
        {"label": "EXAMPLE CLIP #1", "href": "https://vimeo.com/1?utm_source=x", "section": "Reference materials"},
        {"label": "", "href": "https://cdn.example.com/icon.png"}, {"label": "FOOTAGE", "href": "javascript:void(0)"},
        {"label": "Zip", "href": "https://files.example.com/a.zip", "section": "Reference materials"}, "junk", None, {"href": 5}])
    assert "[EXAMPLE CLIP #1](https://vimeo.com/1)" in merged and "[Zip](https://files.example.com/a.zip)" in merged
    assert "icon.png" not in merged and "javascript" not in merged
    assert brief_links.merge_page_links(text, "not a list") == text


# ------------------------------------------------------------------ edit model and duplicates

def test_a_second_paste_does_not_duplicate_the_budget_row():
    s = brief_spec.validate_spec(brief_spec.build_spec("Total campaign. Nothing about money here.", None))
    for _ in range(2):
        s = brief_spec.merge_pasted(s, "https://example.com/x", "Other page without numbers")
    assert len([i for i in s["items"] if i["key"] == "payout.budget_total"]) == 1


def test_a_field_is_never_saved_blank():
    s = joey()
    item = next(i for i in s["items"] if i["key"] == "payout.max_per_clip")
    for blank in ("", "   ", None, [], {}):
        with pytest.raises(AppError) as err:
            brief_edit.apply_edit(s, "set", item_id=item["id"], value=blank)
        assert err.value.code == "blank_value"
    out = brief_edit.apply_edit(s, "set", item_id=item["id"], value="150", by="op1")
    assert brief_spec.first_value(out, "payout.max_per_clip") == 150
    edited = next(i for i in out["items"] if i["id"] == item["id"])
    assert edited["changed_by"] == "op1" and edited["changed_at"] and out["history"][-1]["action"] == "set"
    nothing = brief_edit.apply_edit(out, "not_stated", item_id=item["id"])
    assert next(i for i in nothing["items"] if i["id"] == item["id"])["status"] == "unclear"
    na = brief_edit.apply_edit(out, "not_applicable", item_id=item["id"])
    assert next(i for i in na["items"] if i["id"] == item["id"])["status"] == "not_applicable"
    assert brief_spec.first_value(na, "payout.max_per_clip") is None


def test_removing_a_ban_never_turns_it_into_permission():
    s = brief_spec.validate_spec({"items": [
        {"id": "b1", "key": "content.forbidden", "value": "purchased views", "status": "stated", "source_quote": "No purchased views"}]})
    for action in ("ignore", "delete", "not_applicable"):
        with pytest.raises(AppError) as err:
            brief_edit.apply_edit(s, action, item_id="b1")
        assert err.value.code == "ban_stays"
    s["items"][0]["dismissed"] = True   # even a client that sets the flag itself
    assert brief_spec.values(s, "content.forbidden") == ["purchased views"]
    allowed = brief_edit.apply_edit(s, "allow_anyway", item_id="b1", by="op1")
    assert brief_spec.values(allowed, "content.forbidden") == []
    assert allowed["history"][-1]["action"] == "allow_anyway"


def test_ignore_keeps_a_rule_visible_but_unused():
    s = joey()
    item = next(i for i in s["items"] if i["key"] == "hook.constraints" or i["key"] == "assets.logo_rules")
    key = item["key"]
    out = brief_edit.apply_edit(s, "ignore", item_id=item["id"])
    assert any(i["id"] == item["id"] and i.get("ignored") for i in out["items"])
    assert item["value"] not in brief_spec.values(out, key)
    back = brief_edit.apply_edit(out, "restore", item_id=item["id"])
    assert item["value"] in brief_spec.values(back, key)


def test_a_stated_item_with_a_blank_value_comes_back_as_not_stated():
    s = brief_spec.validate_spec({"items": [{"id": "x", "key": "payout.budget_total", "value": "  ", "status": "stated"}]})
    assert s["items"][0]["status"] == "unclear"


# ------------------------------------------------------------------ junk model answers for every new key

JUNK = [None, "text", 7, 3.5, True, [], ["a"], [1, {"x": 1}], {}, {"a": [1]}, {"type": ["x"], "detail": {}}]
NEW_KEYS = ["payout.budget_used", "payout.budget_remaining", "submission.drafts_preapproval", "sources.approved_only",
            "assets.logo_rules", "account.requirements", "sources.forbidden_class", "payout.max_per_clip"]


@pytest.mark.parametrize("key", NEW_KEYS)
def test_junk_model_values_never_raise_for_new_fields(key):
    quote = "Min payout $1.00 and drafts pre-approval before posting"
    for value in JUNK:
        for raw in ({"items": [{"key": key, "value": value, "quote": quote, "confidence": value}]}, {"items": [value]}, value, {"items": value}):
            out = brief_spec.validate_llm(raw, quote)
            assert isinstance(out, list)


def test_a_public_account_is_not_filed_as_a_branded_page():
    quote = "Public Instagram account required."
    out = brief_spec.validate_llm({"items": [{"key": "account.requirements", "value": {"type": "branded_page", "detail": "Public"},
                                              "quote": quote}]}, quote)
    assert out and out[0]["value"]["type"] == "other"


def test_the_old_reader_is_given_a_schema():
    from clipping.agents import rules as agent_a

    assert "max_payout_per_clip" in agent_a.RULES_SCHEMA["payout"] and agent_a.RULES_SCHEMA["payout"]["max_payout_per_clip"].count("MAXIMUM")


# ------------------------------------------------------------------ real model, opt in (CLIPPING_REAL_MODEL=1, Azure keys in the main .env)

@pytest.mark.skipif(__import__("os").environ.get("CLIPPING_REAL_MODEL") != "1", reason="calls the real model")
def test_joey_through_the_real_model_and_intake_on_a_throwaway_database(db, owner, monkeypatch):
    from clipping import brief_reader, config
    from clipping.adapters.vendors import AzureOpenAILLM

    config.load_dotenv(Path(config.env("CLIPPING_ENV_FILE", "L:/Projects/Clipping/.env")))
    llm = AzureOpenAILLM({"config_json": {}})

    class Real:
        def call(self, conn, stage, method, request, owner_id=None):
            return llm.complete_json(request["task"], request["payload"]), 0

    real = Real()
    spec = brief_reader.read_brief(None, real, JOEY, None, read_links=False)
    monkeypatch.setattr(campaigns, "registry", real)
    with db.session(owner) as conn:
        result = campaigns.intake(conn, owner, "content_rewards", "Joey", JOEY, spec=spec)
        version = result["version"]
        rules = version["rules_json"]
        assert float(version["max_payout_per_clip"]) == 100 and float(version["budget_total"]) == 2500
        assert float(version["budget_remaining"]) == 2280 and float(version["rate_per_1k"]) == 2
        assert rules["platforms_allowed"] == ["instagram_reels"]
        assert any(d["id"] == "drafts_preapproval" for d in rules["spec_decisions"])
        out = campaigns.edit_brief_field(conn, owner, result["campaign"]["id"], "set", key="payout.max_per_clip", value="120")
        assert out["payout"]["max_payout_per_clip"] == 120
        row = conn.execute("select max_payout_per_clip from campaign_versions where id = %s", (version["id"],)).fetchone()
        assert float(row["max_payout_per_clip"]) == 120
