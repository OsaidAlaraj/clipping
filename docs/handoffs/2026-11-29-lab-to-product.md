# Baton: Engine lab -> Product/Lead (2026-11-29)

**Branch / commit:** claude/best-shots-987aad (see git log), based on feature/phase-e-posting (merged 2026-11-29)
**Task in one line:** measure our engine against OpusClip's picks on the Max Amini stand-up and tune the moment knobs with evidence.
**Done (with the evidence):** Opus's 31 clips extracted (`docs/bakeoff/shots/opus_maxamini.csv`); IoU/coverage tables (`maxamini.md`, `maxamini_rerun.md`); knob sweep with random baseline (`knobs_maxamini.md`); README round 3; problems P23 to P27.
**Verified how / not verified:** one episode only; judged by time overlap and Opus's scores, not by viewers. Comedy and Arabic episodes not added (no YouTube key). Swipe learning not done (50 labels, 3 rejects).
**Decisions made and why (the owner can reverse):** scout stays default on speech profiles (round 2); no code defaults changed this round because one episode is not enough.
**Files touched (areas):** `tools/shots_eval/` (opus_overlap, knob_score, dump_source, run_engine knobs), `docs/bakeoff/shots/`, `docs/problems.md`.
**For the next role, do exactly this:** (1) Builder: set podcast defaults to about 18 clips per 30 min, `moments_scout.PER_MINUTE` 2.0, `moments.RATE_TOP` 30 after the owner OKs it, with a test that a 33-minute source targets at least 15. (2) After the YouTube key exists, run the sweep on a comedy and an Arabic episode before shipping.
**Gate to pass before you hand on:** targeted tests for the changed defaults; no full suite (Release runs it).
**Open risks and what the owner must do:** 1. Add `YOUTUBE_API_KEY=...` to `L:\Projects\Clipping\.env`. 2. Run the blind ClipMind vs OpusClip comparison on one new campaign; Opus's labels cover 61 % of this show so they cannot prove taste. 3. Say when the Max Amini file may be deleted (kept).
**Anything NOT to redo:** the Opus extraction, the five-episode round, the hybrid test (not adopted).

## Update (round 4, six new episodes)
- Ran cur (15 clips, PER_MINUTE 0.8) vs rec (18 clips, PER_MINUTE 2.5, RATE_TOP 30) on 2 English stand-up, 1 Arabic stand-up, 1 Arabic podcast, 1 gaming, 1 stream. Blind judge win-rate of rec: 0.67, 0.83, 0.80, 0.58 (mean 0.72); two pairs blocked by the safety filter (P28). Replay heat is no better than random for either (P29).
- Recommendation: YES, raise to the rec values; Builder does it after the owner OK (first step of the list above). Gain is modest and judge-based, so keep it a one-line config revert.
- Not done: API view-count labels beyond en_comedy2 (slow listing), swipe learning (still 3 rejects).
