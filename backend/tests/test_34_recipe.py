"""The controls resolver (recipe.py): order of the levels, campaign locks that can only be narrowed, the master Auto switch, the
migration, the API, and that the pipeline runs what the resolver says. Fakes only; FFmpeg is real."""
from __future__ import annotations

import copy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from clipping import api, config, moment_rank, moments, pipeline, profiles, recipe
from clipping.core import AppError
from clipping.db import Actor, Jsonb


def logo_spec(version: dict, requirement: str) -> dict:
    version = copy.deepcopy(version)
    spec = version["rules_json"].setdefault("spec", {"items": []})
    spec["items"] = [i for i in spec["items"] if i["key"] != "assets.logo"] + [
        {"key": "assets.logo", "value": {"requirement": requirement}, "status": "stated", "source_quote": "x"}]
    return version


def length_spec(version: dict, low=None, high=None) -> dict:
    version = copy.deepcopy(version)
    spec = version["rules_json"].setdefault("spec", {"items": []})
    spec["items"] = [i for i in spec["items"] if i["key"] not in ("length.min_s", "length.max_s")]
    for key, value in (("length.min_s", low), ("length.max_s", high)):
        if value:
            spec["items"].append({"key": key, "value": value, "status": "stated", "source_quote": "x"})
    return version


class World:
    """One produced video, one of its clips, and an account, with helpers to set recipes."""

    def __init__(self, produced):
        self.p, self.db, self.owner = produced, produced.db, produced.owner
        with self.db.session(self.owner) as conn:
            self.source = conn.execute("select * from source_assets where id = %s", (produced.source_id,)).fetchone()
            self.clip = conn.execute("select * from clips where candidate_id in (select id from candidates where source_id = %s) order by created_at limit 1",
                                     (produced.source_id,)).fetchone()
            self.account = conn.execute("select id from accounts where owner_operator_id = %s order by created_at limit 1", (self.owner.operator_id,)).fetchone()
            if self.account is None:
                self.account = conn.execute("insert into accounts (platform, handle, owner_operator_id, verified) values ('tiktok', 'w_tt', %s, true) returning id",
                                            (self.owner.operator_id,)).fetchone()
            self.version = conn.execute("select * from campaign_versions where id = %s", (self.clip["campaign_version_id"],)).fetchone()

    def put(self, level: str, ref_id, body: dict):
        with self.db.session(self.owner) as conn:
            return recipe.put_level(conn, self.owner, level, ref_id, body)

    def rows(self, **over) -> dict:
        with self.db.session(self.owner) as conn:
            clip = conn.execute("select * from clips where id = %s", (self.clip["id"],)).fetchone()
            ctx = recipe.build_context(conn, clip=clip, account_id=self.account["id"], **over)
            return recipe.by_key(recipe.resolve(conn, ctx))


@pytest.fixture
def world(produced) -> World:
    return World(produced)


# ------------------------------------------------------------------ resolution order

def test_with_nothing_set_every_decision_is_auto_from_the_system(world):
    rows = world.rows()
    assert set(rows) == {s.key for s in recipe.SPECS}
    assert all(r["mode"] == "auto" and r["source"] == "system" and r["locked"] is False and r["reason"] for r in rows.values())
    assert rows["tighten"]["value"] is True and rows["cutoff"]["value"] == moment_rank.THRESHOLD_PERCENTILE


def test_the_order_is_account_then_project_then_clip(world):
    world.put("account", world.account["id"], {"settings": {"tighten": {"mode": "off"}, "zoom": {"mode": "off"}, "music": {"mode": "off"}}})
    rows = world.rows()
    assert (rows["tighten"]["mode"], rows["tighten"]["source"], rows["tighten"]["value"]) == ("off", "account", False)
    world.put("project", world.source["id"], {"settings": {"tighten": {"mode": "on"}, "zoom": {"mode": "on"}}})
    rows = world.rows()
    assert (rows["tighten"]["mode"], rows["tighten"]["source"], rows["tighten"]["value"]) == ("on", "project", True)
    assert rows["music"]["source"] == "account"                 # not set by the project: the account's choice still shows through
    world.put("clip", world.clip["id"], {"settings": {"tighten": {"mode": "off"}}})
    rows = world.rows()
    assert (rows["tighten"]["source"], rows["tighten"]["value"]) == ("clip", False)
    assert rows["zoom"]["source"] == "project" and rows["zoom"]["value"] is True


def test_a_level_left_out_of_a_save_goes_back_to_auto(world):
    world.put("project", world.source["id"], {"settings": {"zoom": {"mode": "off"}, "music": {"mode": "off"}}})
    world.put("project", world.source["id"], {"settings": {"zoom": {"mode": "off"}}})
    rows = world.rows()
    assert rows["zoom"]["source"] == "project" and rows["music"]["mode"] == "auto"


def test_the_master_auto_switch_ignores_its_own_level_and_the_broader_ones(world):
    world.put("account", world.account["id"], {"settings": {"zoom": {"mode": "off"}}})
    world.put("project", world.source["id"], {"auto": True, "settings": {"tighten": {"mode": "off"}}})
    rows = world.rows()
    assert rows["tighten"]["mode"] == "auto" and rows["zoom"]["mode"] == "auto"       # neither the project's nor the account's choice counts
    world.put("clip", world.clip["id"], {"settings": {"zoom": {"mode": "on"}}})          # a narrower level still counts
    assert world.rows()["zoom"]["source"] == "clip"
    with world.db.session(world.owner) as conn:
        assert recipe.effective(conn, recipe.context_for(conn, "project", world.source["id"]))["auto"] is True


def test_clearing_a_level_makes_it_inherit_again(world):
    world.put("account", world.account["id"], {"settings": {"zoom": {"mode": "off"}}})
    world.put("project", world.source["id"], {"auto": True})
    assert world.rows()["zoom"]["mode"] == "auto"
    with world.db.session(world.owner) as conn:
        assert recipe.clear_level(conn, world.owner, "project", world.source["id"])["exists"] is False
    assert world.rows()["zoom"]["source"] == "account"


def test_the_clip_editors_own_layout_pick_counts_as_the_clips_choice(world):
    with world.db.session(world.owner) as conn:
        conn.execute("update clips set render_meta = render_meta || '{\"layout\": \"split\", \"hook_position\": \"middle\"}' where id = %s", (world.clip["id"],))
    rows = world.rows()
    assert (rows["layout"]["value"], rows["layout"]["source"]) == ("split", "clip")
    assert (rows["hook_style"]["value"], rows["hook_style"]["source"]) == ("middle", "clip")


# ------------------------------------------------------------------ campaign rules: locks narrow, never widen

def test_a_required_logo_is_locked_on_and_a_write_against_it_is_refused(world):
    locked = world.rows(version=logo_spec(world.version, "required"))["brand"]
    assert (locked["mode"], locked["value"], locked["source"], locked["locked"]) == ("on", True, "campaign_rule", True)
    forbidden = world.rows(version=logo_spec(world.version, "forbidden"))["brand"]
    assert (forbidden["mode"], forbidden["value"], forbidden["locked"]) == ("off", False, True)
    with world.db.session(world.owner) as conn:      # the brief on file for this campaign says nothing about a logo: stored recipes are not refused
        conn.execute("update campaign_versions set rules_json = %s where id = %s", (Jsonb(logo_spec(world.version, "required")["rules_json"]), world.version["id"]))
    with pytest.raises(AppError, match="fixed by the campaign"):
        world.put("project", world.source["id"], {"settings": {"brand": {"mode": "off"}}})
    world.put("project", world.source["id"], {"settings": {"brand": {"mode": "on"}}})            # agreeing with the lock is fine


def test_the_resolver_enforces_a_lock_even_when_a_stale_row_fights_it(world):
    with world.db.session(world.owner) as conn:      # written before the brief changed, or straight into the table
        conn.execute("insert into recipes (level, ref_id, owner_operator_id, auto, settings) values ('clip', %s, %s, false, %s)",
                     (world.clip["id"], world.owner.operator_id, Jsonb({"brand": {"mode": "off"}})))
    row = world.rows(version=logo_spec(world.version, "required"))["brand"]
    assert (row["value"], row["source"], row["locked"]) == (True, "campaign_rule", True)


def test_clip_length_can_only_be_narrowed_inside_the_campaigns_range(world):
    version = length_spec(world.version, low=20, high=45)
    auto = world.rows(version=version)["length"]
    assert auto["limits"] == {"min_s": 20.0, "max_s": 45.0} and auto["source"] == "campaign_rule" and auto["locked"] is False
    assert 20 <= auto["value"]["min_s"] < auto["value"]["max_s"] <= 45
    world.put("project", world.source["id"], {"settings": {"length": {"mode": "value", "value": {"min_s": 25, "max_s": 40}}}})
    narrowed = world.rows(version=version)["length"]
    assert narrowed["value"] == {"min_s": 25.0, "max_s": 40.0} and narrowed["source"] == "project"
    with world.db.session(world.owner) as conn:
        conn.execute("update campaign_versions set rules_json = %s where id = %s", (Jsonb(version["rules_json"]), world.version["id"]))
    with pytest.raises(AppError, match="allows clips of 20 to 45"):                                    # wider than the campaign: refused
        world.put("project", world.source["id"], {"settings": {"length": {"mode": "value", "value": {"min_s": 10, "max_s": 60}}}})
    with world.db.session(world.owner) as conn:      # a stale wider row is clamped, and the row says so
        conn.execute("update recipes set settings = %s where level = 'project'", (Jsonb({"length": {"mode": "value", "value": {"min_s": 10.0, "max_s": 60.0}}}),))
    clamped = world.rows(version=version)["length"]
    assert clamped["value"] == {"min_s": 20.0, "max_s": 45.0} and clamped["source"] == "campaign_rule" and "narrowed" in clamped["reason"]


def test_bad_values_are_refused_with_a_sentence(world):
    for key, entry in (("nope", {"mode": "on"}), ("music", {"mode": "value", "value": 1}), ("clips", {"mode": "value", "value": 0}),
                       ("camera", {"mode": "value", "value": "sideways"}), ("length", {"mode": "value", "value": {"min_s": 50, "max_s": 20}}),
                       ("caption_style", {"mode": "value", "value": "comic_sans"})):
        with pytest.raises(AppError):
            world.put("project", world.source["id"], {"settings": {key: entry}})


# ------------------------------------------------------------------ presets and the migration

def test_the_built_in_presets_exist_and_copy_into_a_level(world):
    with world.db.session(world.owner) as conn:
        names = [p["name"] for p in recipe.presets(conn, world.owner)]
        assert {"Podcast", "Stream", "Gaming", "Mine"} <= set(names)
        recipe.put_mine(conn, world.owner, {"settings": {"zoom": {"mode": "off"}}})
        assert recipe.get_preset(conn, world.owner, "mine")["settings"] == {"zoom": {"mode": "off"}}
    world.put("project", world.source["id"], {"preset": "Gaming"})
    rows = world.rows()
    assert (rows["layout"]["value"], rows["zoom"]["value"], rows["caption_style"]["value"]) == ("gaming", False, "bold_pop")


def test_the_migration_moves_the_hand_edited_profile_values_and_leaves_later_edits_alone(db):
    sql = (config.MIGRATIONS / "032_recipes.sql").read_text(encoding="utf-8")
    updates = sql[sql.index("update content_profiles"):]
    with db.session(Actor.system()) as conn:
        conn.execute("""update content_profiles set config = config || '{"clips": 6, "max_clips": 12, "min_clips": 3, "length_min_s": 30}' where name = 'podcast'""")
        conn.execute("""update content_profiles set config = config || '{"clips": 5, "max_clips": 10, "min_clips": 3, "length_min_s": 15}' where name = 'sports'""")
        conn.execute("""update content_profiles set config = config || '{"clips": 7, "max_clips": 9}' where name = 'music'""")   # the owner's own later edit
        conn.execute(updates)
        got = {r["name"]: r["config"] for r in conn.execute("select name, config from content_profiles").fetchall()}
    assert (got["podcast"]["clips"], got["podcast"]["max_clips"], got["podcast"]["min_clips"], got["podcast"]["length_min_s"]) == (15, 30, 5, 20)
    assert (got["sports"]["clips"], got["sports"]["max_clips"], got["sports"]["length_min_s"]) == (10, 20, 12)
    assert (got["music"]["clips"], got["music"]["max_clips"]) == (7, 9)
    assert got["film_tv"]["max_clips"] in (8, 16)     # film and tv: the old 8 becomes 16, an already moved value stays 16


# ------------------------------------------------------------------ the engine obeys the resolved value

def test_the_moment_engine_runs_with_the_resolved_count_length_and_cutoff(world):
    world.put("project", world.source["id"], {"settings": {"clips": {"mode": "value", "value": 2}, "cutoff": {"mode": "value", "value": 60},
                                                           "length": {"mode": "value", "value": {"min_s": 12, "max_s": 25}}}})
    with world.db.session(world.owner) as conn:
        campaign = conn.execute("select * from campaigns where id = %s", (world.source["campaign_id"],)).fetchone()
        profile, why, rows = recipe.profile_for_source(conn, world.source, campaign, world.version)
        assert (profile.fixed_clips, profile.cutoff_pct, profile.length_min_s, profile.length_max_s) == (2, 60, 12.0, 25.0)
        assert profile.ceiling(3600) == 2
        found = moments.find(conn, world.source["id"], world.version, profile)
    assert len(found["kept"]) <= 2
    assert found["funnel"]["ceiling"] == 2


def test_the_cutoff_percentile_of_the_profile_moves_the_cutoff():
    ranked = [{"id": f"m{i}", "score": 0.4 + i * 0.05, "start_s": i * 100.0, "end_s": i * 100.0 + 30} for i in range(10)]
    ranked.sort(key=lambda c: -c["score"])
    base = profiles.Profile.build("general", {})
    low = moment_rank.select([dict(c) for c in ranked], base, 10)[2]
    high = moment_rank.select([dict(c) for c in ranked], profiles.Profile.build("general", {}).__class__(**{**base.__dict__, "cutoff_pct": 80}), 10)[2]
    assert high > low


def test_the_render_gets_the_owners_choices_and_auto_leaves_the_template_alone(world):
    base = {"tighten": True, "zooms": True, "karaoke": True, "caption_style": "auto", "title_card": True}
    with world.db.session(world.owner) as conn:
        auto_rows = recipe.by_key(recipe.resolve(conn, recipe.build_context(conn, clip=world.clip, template=base)))
    assert recipe.template_spec(base, auto_rows) == base
    world.put("project", world.source["id"], {"settings": {"tighten": {"mode": "off"}, "zoom": {"mode": "off"}, "caption_style": {"mode": "value", "value": "bold_pop"}}})
    with world.db.session(world.owner) as conn:
        rows = recipe.by_key(recipe.resolve(conn, recipe.build_context(conn, clip=world.clip, template=base)))
    out = recipe.template_spec(base, rows)
    assert (out["tighten"], out["zooms"], out["caption_style"]) == (False, False, "bold_pop") and out["title_card"] is True


def test_stage_render_runs_what_the_resolver_resolved(world):
    """Music off, captions off, tighten off, zoom off, hook off for one clip: the render ran without them and says who decided."""
    world.put("clip", world.clip["id"], {"settings": {"music": {"mode": "off"}, "captions": {"mode": "off"}, "tighten": {"mode": "off"},
                                                      "zoom": {"mode": "off"}, "hook": {"mode": "off"}}})
    with world.db.session(world.owner) as conn:
        pipeline.stage_render(conn, {"payload": {"clip_id": str(world.clip["id"])}})
        meta = conn.execute("select render_meta from clips where id = %s", (world.clip["id"],)).fetchone()["render_meta"]
    assert meta["captions"] == 0 and meta["zooms"] == 0 and not meta.get("tightened")
    assert meta["music"]["track_id"] is None and "off" in meta["music"]["skipped"].lower()
    assert meta["recipe"]["music"] == {"value": False, "mode": "off", "source": "clip"}
    assert meta["recipe"]["tighten"]["source"] == "clip" and meta["recipe"]["camera"]["source"] == "system"


def test_stage_render_with_everything_auto_is_unchanged(world):
    with world.db.session(world.owner) as conn:
        pipeline.stage_render(conn, {"payload": {"clip_id": str(world.clip["id"])}})
        meta = conn.execute("select render_meta from clips where id = %s", (world.clip["id"],)).fetchone()["render_meta"]
    assert meta["captions"] > 0
    assert {v["source"] for v in meta["recipe"].values()} == {"system"}


# ------------------------------------------------------------------ the API

@pytest.fixture
def client(world):
    api._owner = world.owner
    return TestClient(api.app)


def test_the_api_reads_writes_and_resolves_a_level(world, client):
    pid = str(world.source["id"])
    assert client.get(f"/api/recipes/project/{pid}").json() == {"level": "project", "ref_id": pid, "exists": False, "auto": True, "settings": {}}
    saved = client.put(f"/api/recipes/project/{pid}", json={"auto": False, "settings": {"music": {"mode": "off"}, "clips": {"mode": "value", "value": 6}}}).json()
    assert saved["exists"] and saved["settings"]["music"] == {"mode": "off"}
    eff = client.get(f"/api/recipes/project/{pid}/effective").json()
    rows = {r["key"]: r for r in eff["rows"]}
    assert (rows["music"]["mode"], rows["music"]["source"], rows["clips"]["value"], rows["clips"]["source"]) == ("off", "project", 6, "project")
    assert set(rows["music"]) >= {"key", "value", "mode", "reason", "source", "locked"} and eff["auto"] is False
    cid = str(world.clip["id"])
    clip_eff = client.get(f"/api/recipes/clip/{cid}/effective").json()
    assert {r["key"]: r for r in clip_eff["rows"]}["music"]["source"] == "project"
    acct_eff = client.get(f"/api/recipes/account/{world.account['id']}/effective", params={"campaign_id": str(world.source["campaign_id"])}).json()
    assert len(acct_eff["rows"]) == len(recipe.SPECS)
    assert client.delete(f"/api/recipes/project/{pid}").json()["exists"] is False
    assert client.put(f"/api/recipes/project/{pid}", json={"settings": {"clips": {"mode": "value", "value": 0}}}).status_code == 400
    assert client.get(f"/api/recipes/planet/{pid}").status_code == 404


def test_the_api_lists_presets_and_saves_mine(world, client):
    names = [p["name"] for p in client.get("/api/recipes/presets").json()["presets"]]
    assert names[:3] == ["Gaming", "Podcast", "Stream"] or {"Podcast", "Stream", "Gaming", "Mine"} <= set(names)
    mine = client.put("/api/recipes/presets/mine", json={"settings": {"tighten": {"mode": "off"}}}).json()
    assert mine["name"] == "Mine" and mine["settings"] == {"tighten": {"mode": "off"}}


def test_filtered_moments_have_a_reason_and_can_be_brought_back_unless_a_hard_rule_set_them_aside(world, client):
    with world.db.session(world.owner) as conn:
        made = [conn.execute(
            """insert into candidates (source_id, owner_operator_id, provider, start_s, end_s, score, status, filtered_reason, filtered_layer)
               values (%s, %s, 'own', %s, %s, 0.5, 'filtered', %s, %s) returning id""",
            (world.source["id"], world.owner.operator_id, 5 + i * 50, 35 + i * 50, why, layer)).fetchone()["id"]
            for i, (why, layer) in enumerate((("Scored 0.50, below this episode's cut-off of 0.60.", 2), ("Contains a term the brief says to avoid.", 1)))]
    listing = client.get(f"/api/projects/{world.source['id']}/filtered").json()["filtered"]
    by_reason = {r["reason"]: r for r in listing}
    assert by_reason["Contains a term the brief says to avoid."]["can_bring_back"] is False
    assert by_reason["Scored 0.50, below this episode's cut-off of 0.60."]["can_bring_back"] is True
    assert client.post(f"/api/candidates/{made[1]}/bring-back").status_code >= 400
    assert client.post(f"/api/candidates/{made[0]}/bring-back").status_code == 200
    with world.db.session(world.owner) as conn:
        assert conn.execute("select status from candidates where id = %s", (made[0],)).fetchone()["status"] == "new"
