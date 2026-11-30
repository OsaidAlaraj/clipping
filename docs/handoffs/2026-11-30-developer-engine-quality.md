# Baton: developer, engine quality (INCOMPLETE: usage limit reached)

## Done (committed on claude/b3-engine-quality-983256)
- P45 (a)(b)(c): `profiles.choose/infer` picks the profile from the owner's choice, then campaign type + name + brief keywords, then category; the reason is returned (`profile.chosen`). New `entertainment` profile (migration 030). `Profile.floor` (3) and `ceiling` (1.5 clips/min, max_clips); `moment_rank.select` now uses the score cut-off between floor and ceiling. Funnel (asked, returned, pooled, gated, overlap_removed, content_refused, threshold_removed, cap_removed, kept) is stored in `source_assets.moments_run` and exposed in `GET /api/feed` (`moment_runs`) and `GET /api/moment-runs`.
- P3b: migration 029 `jobs.started_at`, set in `claim_job`; `progress._step` uses real work time of finished jobs (falls back to wall clock for old rows).
- Tests: test_12_moments updated and the five affected tests pass. test_10d/test_27 progress tests NOT re-run yet.

## Running / partial
- Hooks bake-off 3: `docs/bakeoff/hooks-3/` (segments.json, run.py, checks.py). `run.py 2` was started in the background (36 chains, writes results.json and run.log); it may have finished. NOT done: summary numbers, the blind HTML page, the decision on low vs default effort (default for hook tasks is `low` in `adapters/vendors.py` SLOW_TASKS line; revert there if low is worse on quote/off-topic rate).

## Not started
- Render self-check (empty frames, cut edge text, missing subject).
- Package stage speed measurement.
- Real-data check on Joey with a throwaway database; junk-answer tests; new entries in docs/problems.md; no UI for the funnel.
