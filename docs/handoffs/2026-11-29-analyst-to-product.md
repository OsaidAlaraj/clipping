# Baton: Analyst -> Product owner (2026-11-29)

**Branch / commit:** claude/elegant-chatterjee-d72df1 (based on feature/phase-e-posting; commit is the one that adds this file)
**Task in one line:** measure the slow run and the wrong indicators on the real 33-minute Max Amini video, give options with expected effect. Nothing was fixed.
**Done (with the evidence):** all numbers are in `docs/problems.md`, section "Analyst round 1" (V = measured, H = hypothesis). One full sequential run: 16 clips in 2567 s (42.8 min). Shares: LLM calls 56 % (152 calls), render 35 %, transcribe 8 %.
**Verified how / not verified:** throwaway database `.data/analyst-run` (delete when you want the space back), real Deepgram and Azure calls, live database only read. NOT verified: quality of hooks at lower reasoning effort (2 segments), render quality by a metric (eye only), burned-in subtitle rate over a whole library (3 files left), why the first live run was 2 to 20 times slower on signals and transcribe.
**Decisions made and why:** none (analyst role). Raw logs: `.data/analyst-run/`.

## What the measurements say, in five lines
1. More worker threads will NOT make the run fast: Azure serves our LLM calls about one at a time (8 hooks jobs: 319 s sequential, 270 to 276 s at 2, 4 and 8 threads), and render does not scale (262 s vs 260 s for 1 vs 2 threads) because the GPU is idle (2 to 8 %) and 86 % of a render is face tracking in Python/OpenCV (54 of 63 s), the encode is 6 s.
2. Each LLM call is slow because gpt-5-mini "thinks" (2 to 3.5k reasoning tokens for a 150-token answer). With `reasoning_effort=minimal` the 3-call hook chain went from 41 to 6 s (low: 18 s) and cost fell about 10x, on 2 segments; quality not yet measured.
3. Transcription is 98 % upload of a 63 MB uncompressed WAV (110 to 140 s at this uplink); the same audio as 24 kbps Opus (5.9 MB) took 26 s in total with the same words (-0.3 %).
4. The time-left bug is not the queue wait of one job; it is the clips-stage formula: the worker does all hooks, then all renders, then all compliance, so "clips made" stays 0 for 29 of 43 minutes and the estimate then reads 3.6 h when 9 min are left. An estimate from remaining work was 6 % off (median) on the replay.
5. 1080x1920 costs no extra render time on NVENC (65 s vs 65 s per clip) but 2.6x file size (22 vs 8.6 MB). Encoder and resolution are not the speed lever.

## Options for the Product owner (each with expected effect, from the numbers above)
### A. Speed (P1)
| # | Option | Expected effect | Risk / cost |
|---|---|---|---|
| A1 | Set `reasoning_effort` low or minimal for hooks, package (and moments?) | hooks 38 s to about 6 to 16 s per clip, package 39 s to about 5 to 15 s; run 43 min to about 20 to 25 min on its own (LLM was 56 % of time) | hook quality must be proven in the hook bake-off first (only 2 segments seen); moments (130 s, reasoning tasks) is a separate quality question |
| A2 | Send compressed audio (Opus 24 kbps or FLAC) to Deepgram | transcribe 217 s to about 45 s (18 s encode + 26 s request) | tiny word differences (0.3 %); one extra CPU step |
| A3 | Make face tracking cheaper (fewer sample frames, no `copyMakeBorder` per frame, cache per source, track once per source not per render) | render 56 s to about 15 to 20 s per clip if tracking drops to a third (H, not tried); also lets 2 to 3 renders overlap | needs a Builder with the face bake-off numbers (crop quality must not drop) |
| A4 | More worker threads | LLM: about 1.1x (measured 276 vs 319 s); render: 1.0x (measured). Not worth it alone | none |
| A5 | Ask for more Azure quota or a second deployment (other model or region) | unknown (H): the serial behaviour may be the Student quota; only then can threads help | owner action in Azure |
| A6 | Order the queue per clip (hooks, render, compliance, package for clip 1 first), then clips arrive one by one | first clip ready in about 3 min after moments instead of at minute 34; total time unchanged | small change in claim order; the review feed can start early |
Rough combined (not measured together): A1 + A2 + A3 together would cut about 43 min to about 12 to 15 min; A1 + A2 alone to about 20 to 22 min.

### B. Indicators (P3, P3b)
| # | Option | Expected effect |
|---|---|---|
| B1 | Time left = sum over unfinished jobs of (median duration of that job type, from this run, else from history) | median error 6 % on the replay, never "0 clips made / no time" for 29 minutes, no 3.6 h |
| B2 | Show "n of m clips ready" counting a clip as ready when its package job is done (not at compliance), plus the stage name | removes the 0-of-17 stretch (A6 makes it smoother) |
| B3 | Transcription: show elapsed time and a rough size-based estimate (upload speed x file size) because Deepgram reports no progress | removes the empty bar for the first 3 to 4 minutes (with A2 it is under a minute anyway) |

### C. Render size (P2) - owner decision
| # | Option | Effect |
|---|---|---|
| C1 | 1080x1920 on NVENC (the code default; set the adapter row) | same time per clip, 22 MB vs 8.6 MB per clip, matches platform upload size and the Opus comparison; the dead "ultrafast" line can go |
| C2 | Keep 540x960 | smaller files, softer picture (blocking seen on a shirt), unfair blind test against Opus 1080p |
| C3 | 1080x1920 x264 veryfast (CPU) | 15 MB per clip, 69 s per clip, no GPU needed; only useful if NVENC fails |

### D. Source subtitles (P12)
| # | Option | Effect |
|---|---|---|
| D1 | Detect cheaply per source (16 frames, 6 ms each) and WARN on the source card and the review: "this video has its own subtitles" | owner knows before the clips are made; detection right on 3 of 3 videos; costs about 5 s per source |
| D2 | When detected, hide the band: move our captions over it with an opaque or blurred box, or crop/zoom the lower band out (H; face-centred crops make this hard) | removes the doubling; changes the picture, needs a Designer and a test |
| D3 | When detected, prefer another source or flag it as "has subs" in discovery (clips of channels that burn subs in) | no per-clip work; needs source choice upstream |
| D4 | Do nothing (Opus also cannot remove them, per its own help page) | doubled text stays on those sources |

### E. The stray hook text (P14)
| # | Option | Effect |
|---|---|---|
| E1 | Stop appending "(Hook: ...)" to `candidates.reason` in `moments._store` | one-line change; the "Why this moment" text becomes only the reason |
| E2 | Or show the current clip hook there, not the frozen one | the text always matches the video and follows the owner's edits |
| E3 | Strip or reword the engine's LLM reason when the engine itself says the moment "ends abruptly" (flag it, lower its rank, or tighten the cut) | the owner stops seeing a self-reported flaw on a shipped clip (needs the engine team; H on how often) |

### F. Hook cost (P5)
Measured: 1 call 21.5 s / 0.006 USD, 2 calls 32.8 s / 0.009 USD, 3 calls 39.2 s / 0.011 USD at default effort; the calls differ little in cost, the time is the reasoning. The cheapest big win is A1 (effort), not dropping the editor call (saves only 6 s). Dropping to 1 call at default effort saves 18 s per clip but loses the producer/writer/editor design that won the bake-off.

## Recommended order (analyst's view, the Product owner decides)
A2 and B1/B2 are small and certain. A1 needs a quick bake-off first, then gives the largest cut. A6 makes the review feel instant. A3 is the real engine fix for render. Treat C as the owner's call; E1 is a one-line fix.

**For the next role, do exactly this:** write the one-page spec(s) with acceptance criteria for the options the owner picks; keep the numbers above as the baseline and re-measure on the same file (source 9284d93f, file `e7c81f1b...mp4`; the throwaway database `.data/analyst-run` holds a copy and the harness scripts' results).
**Gate to pass before you hand on:** each spec states the baseline number it must beat (for example "whole run under 25 min on the Max Amini file", "time-left error under 15 %").
**Open risks and what the owner must do (numbered):** 1. Decide C (render size). 2. Decide whether to run a hook-quality bake-off at `low`/`minimal` effort (A1). 3. Optional: check in the Azure portal whether the deployment limits tokens per minute (A5). 4. A free YouTube API key for P26 is still pending from earlier work.
**Anything NOT to redo:** the parallelism tests (LLM and render), the render breakdown, the Deepgram format test and the ETA replay; they are in `docs/problems.md`. Do not buy more threads before A1 to A3.
