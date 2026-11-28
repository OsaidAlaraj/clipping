# Shot selection bake-off (status 2026-11-24)

## Why 26 candidate moments gave one clip (confirmed from the code, not from the owner's database)
`pipeline._schedule_candidates` queues only candidates with `rank <= room`. `room` = weekly cap (10 per campaign) minus clips made, then
`_portfolio_room`: when the owner has another approved non-practice campaign, one campaign may take at most 40 % of the week's clips,
and `allowed = (0.4 * week - made) // 0.6`, never below 1 when `made == 0`. With a week that has 0 to 1 clips in total, `allowed = 0`, lifted to **1**.
So a second approved campaign plus a quiet week gives exactly one cut clip and "N moments were kept but not cut" (alert `weekly_clip_cap`).
This is deliberate ("one clip to start", `tests/test_8_phase_c_complete.py:171`), so I did not change it. Decision for the owner: apply the share only after
the week has some history (for example 10 clips), or raise the bootstrap from 1 to 3. The weekly cap of 10 alone would not explain one clip.

## What was built
- `moments_scout.py` + engine `scout` (LLM reads the episode as numbered sentences, answers with sentence numbers, code computes times and edges), fake adapter, tests (`tests/test_12c_scout.py`).
- The LLM now also rates the scout's own best proposals (`SCOUT_RATE`), so heuristic features cannot hide them.
- Evaluation tools in `tools/shots_eval/` (`prep.py` ground truth, `run_engine.py`, `score.py`, `judge.py`).

## Evidence so far
Smoke test with the real providers on two small local samples (8-minute Arabic interview, 10-minute English podcast), base route vs route + scout:
blind pairwise judge (both orders), scout wins 0.70 of 5 judged pairs (1 identical). Far too small to claim anything.

## Blocked: YouTube ground truth
The ground-truth set (heatmaps, the channels' own Shorts, view counts) needs YouTube. After the first prep burst YouTube answered every anonymous request with
"Sign in to confirm you're not a bot". I did not work around it (no cookies, no client switching). A poller retries politely every 4 minutes (`tools/shots_eval/auto_prep.py`).

## Results without YouTube (2026-11-24, real providers, four local videos: 2 English, 2 Arabic, 50 minutes to 2 hours)
**Scout vs current engine** (route own+topic vs own+topic+scout; top 6 per video, rank against rank, blind judge in both orders, ties count half):
scout win-rate **0.60 over 15 judged pairs** (3 pairs were the same clip). Cost per video about the same (0.06 to 0.09 USD). The judge is gpt-5-mini, the same family as the engine's own rater, and 15 pairs is a small sample: **not enough to switch the default route**. `scout` stays off the default routes until the YouTube set (heatmap and official Shorts) exists. Files: `judge_base_vs_scout.json`.

**Story Director on the 28 clips the base engine kept** (`story-director.json`): re-hook punch planned on 24, cold open on **1** (the judge preferred it, 1 of 1: no evidence), ending trim on 0. The cold open is deliberately strict (only when the opening is weak and a later 1.2 to 4 s sentence is clearly stronger), so it rarely fires on lectures and calm interviews. The render is proven on synthetic footage: picture and sound stay together through the rewind (`tests/test_20b_story_director.py`). Nothing here shows the techniques raise retention; that needs the market corpus and real posting results.

## Proposed portfolio rule
`pipeline.portfolio_allowance` (tests in `test_12d_portfolio_allowance.py`): the 40 % share only limits a campaign once the week has 8 clips; before that only the weekly cap applies. Not wired in; the existing rule and its test stay until the owner decides.

## Round 2 (2026-11-28): five YouTube episodes, hybrid, position red flag, decisions

Episodes: Theo Von #489 (en podcast), Markiplier (en gaming), Kai Cenat (en stream), Finjan (ar podcast), Ed Mylett/Hormozi (en business). Tables: `score.md`, `metrics.json`, judge files `judge_*.json`.

**Why the position baseline beat both engines on podcasts (red flag explained).** YouTube's Most Replayed curve slopes down with the video: everyone starts, few finish, so the first minutes always have the highest replay values. "First k windows" therefore scores heat@3 = 1.00 on both podcasts while saying nothing about taste (Text Barely Beats Timing makes the same point). Fix: `local@k`, the replay minus its own local median (+-12 bins), so a hit means a LOCAL peak. After detrending, position falls to the engines' level:

| mean over 5 episodes | @3 | @5 | @8 |
|---|---|---|---|
| base (old route) local peaks | 0.20 | 0.20 | 0.17 |
| scout route | 0.33 | 0.28 | 0.25 |
| hybrid (union, consensus rank) | 0.40 | 0.28 | 0.25 |
| position baseline (detrended) | 0.40 | 0.32 | 0.25 |
| random | 0.21 | 0.21 | 0.20 |

The old route is at random level; scout and hybrid are above it; none beats position clearly, so heat alone does not prove a winner (n = 5 episodes, 8 to 12 windows each: wide error bars).

**Blind judge (both orders, ties half, gpt-5-mini, same family as the engine's rater):** scout beats base 0.73 over 28 pairs (2 identical). Hybrid vs base 0.50 over 22 (8 identical): no gain. Scout beats hybrid 0.59 over 23. So the hybrid is NOT adopted; scout alone is the winner.

**Official Shorts as labels:** audio of each channel's Shorts was transcribed and located in the episode. Matched 5 on Theo Von, 1 on Kai Cenat, 0 on the other three (too few to score: short@k is 0.00 for every variant, random about 0.05). Failure reported, not hidden: the label set is too small to prove anything either way. Needs the Data API key plus Chrome-read replays to grow it.

**Decisions.** (1) Scout joins the default route of podcast, lifestyle and general (migration 027); stream/gaming unchanged (mixed). (2) Portfolio rule wired in: the share only limits a campaign once the week has 8 clips, so a quiet week is no longer squeezed to 1 clip. (3) Hybrid and heatmap-prior ranking not adopted. Not done: learning from swipes (needs the owner's accept/reject data), comedy and more episodes (need a YouTube key).
