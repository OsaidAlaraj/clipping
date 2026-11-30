# Baton: developer (controls resolver) -> F1 UI / tester (2026-11-30)

**Branch / commit:** claude/recipe-resolver (cut from main, merged with feature/phase-e-posting @ 8d50597). Not pushed.
**Task in one line:** backend controls resolver (P11, P19): one value + reason + source per automatic decision, switches in the pipeline so the resolved value is what runs, Recipes stored in the database, API and contract for the F1 Recipe sheet.
**Done:**
- `backend/clipping/recipe.py`: resolver (campaign rule > clip > project > account > system), master Auto per level, campaign locks (logo required/forbidden fixes the value; clip length range only narrows), presets, per-video Filtered list.
- `backend/migrations/032_recipes.sql`: table `recipes` (RLS), built-in presets Podcast / Stream / Gaming, `content_profiles` hand-edited values moved (only where the old value still stands).
- Pipeline switches: moments stage runs with the Recipe's count / length / cut-off (`Profile.fixed_clips`, `cutoff_pct`; `moment_rank.select` reads `cutoff_pct`); render stage applies tighten, zoom, caption style, captions off, hook off, hook position, camera, layout, music off, brand off, and stores `render_meta.recipe`. Captions-off needed one line in `adapters/media.py` (`clip["captions"] is False` empties the caption events).
- API: `GET/PUT/DELETE /api/recipes/{account|project|clip}/{id}`, `GET .../effective`, `GET /api/recipes/presets`, `PUT /api/recipes/presets/mine`, `GET /api/projects/{source_id}/filtered`, `POST /api/candidates/{id}/bring-back` (the older `/rescue` stays).
- Contract with example JSON: `docs/specs/recipe-api.md`.
- Tests: `backend/tests/test_34_recipe.py`, 20 tests, all pass: resolver order, master Auto, clearing, lock narrowing only (refusal on write, clamp on a stale row), presets, the migration SQL on old values, engine runs with the resolved count/length/cut-off, template overlay, `stage_render` runs a clip with music/captions/tighten/zoom/hook off and records who decided, API round trip, filtered + bring-back with a hard rule.
**Verified how / not verified:** targeted tests above plus the neighbouring suites (moments, scout, render, pipeline, music, brand assets, caption styles, layouts, engine quality, round-2 foundation; result in the final message). Not run against the live app or database; the migration has not been applied to the live DB (it applies at next start). No full suite (rule in `docs/roles.md`).
**Decisions made and why (the owner can reverse):**
- A project/clip row with `auto: true` makes the system choose everything below it (master Auto); no row = inherit. `DELETE` is the "inherit again" action.
- Lock refusals are 400 `campaign_lock`, not 403, so the sheet can show the sentence like any other validation.
- Camera and hook position are separate rows from layout and hook text; "hook style" is the position (top/middle/bottom) because the hook wording belongs to the H1 session.
- A clip editor pick of layout or hook position (`render_meta.layout`, `hook_position`) counts as the clip-level choice, so nothing the owner set before Recipes is lost.
- The account in a project's effective rows is the one the pipeline would pick for that video.
**Files touched (areas):** `recipe.py` (new), `migrations/032_recipes.sql` (new), `pipeline.py` (moments + render stage), `profiles.py` (two optional fields, `ceiling`), `moment_rank.py` (one line in `select`), `adapters/media.py` (one line), `api.py` (routes), `tests/test_34_recipe.py` (new), docs. `moments.py` untouched. F2: the only edits in your area are the `moment_rank.select` line and `Profile` fields; reading knobs, no behaviour change when the Recipe is Auto.
**For the next role, do exactly this:**
1. F1: wire the Recipe sheet to `GET .../effective` and `PUT`; use `docs/specs/recipe-api.md`. Do not compute reasons in the UI.
2. F1: Filtered sheet uses `GET /api/projects/{id}/filtered` and `bring-back`; hide the action when `can_bring_back` is false.
3. Tester: apply the migration to a copy of the live DB first (`python run.py` on a copy), then one run with the project Recipe set to music off and captions off, and look at the clip.
**Gate to pass before you hand on:** `pytest tests/test_34_recipe.py` plus the render and moments suites.
**Open risks and what the owner must do:**
1. The weekly cap and portfolio share are not rows; they still cut the count after the moments are found.
2. Hard-gate filters are listed with their reason but are not individual switches (layer 1 moments cannot be brought back by design).
3. Reasons are English only; Arabic needs a string table keyed by `key` + `source`.
4. The CORS list in `api.py` allows only GET and POST across ports; PUT/DELETE work through the dev proxy (same as the existing template PUTs).
**Anything NOT to redo:** the resolver order and the row shape are the contract; change them only with F1.
