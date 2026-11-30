# Baton: developer, engine quality (B3)

## Done (branch claude/b3-engine-quality-983256, phase-e merged in)
- P45: profile from owner choice > campaign type/name/brief keywords > category (`profiles.choose`), shown in `result.profile.chosen`; new `entertainment` profile (migration 030); cut-off decides count between floor 3 and ceiling 1.5/min; funnel stored in `source_assets.moments_run`, API `moment_runs` in /api/feed and GET /api/moment-runs.
- P3b: migration 029 `jobs.started_at`, set on claim; progress uses real work time.
- Hooks: bake-off numbers in P55 and `docs/bakeoff/hooks-3/summary.json`; `blind.html` is the owner's blind pick page (key hidden until Finish). Hook tasks reverted to default effort (low was worse on quote and unclear rate). Campaign-aware prompt wired (`pipeline._hook_campaign`, `vendors.CAMPAIGN_HOOK_RULES`).
- Render self-check: `render_check.py`, flags in `render_meta.selfcheck`, plain `warn` alert `render_selfcheck`, never blocks.
- Package speed: P57; `caption_check` at low (3.5x faster).
- Tests: tests/test_32_engine_quality.py (new), moments/progress tests re-run (see result below).

## Left
- Joey full moments.find on a throwaway database (needs a copy of the source+transcript and LLM calls); Filtered-sheet UI for the funnel; owner's blind pick; apply migrations 029/030 on the live database when the app restarts (release).
- Not touched: the running app, live DB writes, framing.
