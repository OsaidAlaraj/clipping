# Problem log (document first; fix only when the owner says which one)

Rule from the owner (2026-11-29): when a problem is found, write it here with its evidence and stop. Do not start fixing it and do not open new sessions for it. The owner picks what is fixed and in which order.

Status: `verified` = measured on the real system, `hypothesis` = plausible cause not yet confirmed, `open` = nothing decided.

## P1. A 33-minute video took about 39 minutes to make 7 clips (OpusClip: 31 clips in under 10 minutes)
- Evidence (jobs table, source 9284d93f, Max Amini stand-up, 1980 s): transcribe 609 s, signals 254 s, moments 14 s, hooks about 5.5 min for 7 clips, render about 1 to 1.2 min per clip one after another, then compliance and package one after another. verified
- Cause: the worker is ONE thread (`ops.worker_loop` in `backend/clipping/__main__.py`), so every job of every stage runs one at a time. verified
- Status: open

## P2. Render resolution is half size (540x960, preset ultrafast) in the live database
- Evidence: `adapters` row stage=render has `{"width": 540, "height": 960, "preset": "ultrafast", "crf": 23}`; the seed default is 1080x1920 veryfast. `backend/clipping/demo.py` writes the small size for demo runs and it stayed in the real database. verified
- Impact: every clip made so far is half resolution; the blind comparison against OpusClip (1080p) is unfair until this is decided. On 2026-11-29 it was set to 1080x1920 for a minute and put back to 540x960 at the owner's request (no render ran in between).
- Status: open (owner chose to keep the old setting for now)

## P3. The "time left" indicator is wrong (said 3 minutes, then 39)
- Evidence: the real state at that moment was 3 package jobs left. The formula in `backend/clipping/job_progress.py` is elapsed x (1 - share) / share. hypothesis: `elapsed` counts the time a job waited in the queue behind the single worker, so the estimate balloons.
- Status: open; not confirmed in code

## P3b. No whole-run progress
- The owner sees per-step numbers, not "n of m clips ready". open

## P4. Transcription is slow: 609 s for a 33-minute video with Deepgram nova-3
- Deepgram is normally much faster. Cause unknown (audio extraction, upload, diarization, word processing, or a retry). hypothesis, not measured
- Status: open

## P5. Hooks take about a minute per clip
- The producer, writer, editor chain makes three sequential LLM calls on gpt-5-mini (Azure for Students). Quality gain is not proven by a market judge (bake-off: 56 to 67 percent depending on judge). verified timing, trade-off open

## P6. 17 candidates but 7 clips
- Caps decide the count: weekly clips per campaign (10), portfolio share, top N. The scout engine is the new default; the old phase C test that required 1 clip was changed. verified count, which cap bound here not checked
- Status: open

## P7. We have never run one real long video end to end with stage timing as a release check
- All earlier tests used fakes or tiny clips, so P1 to P5 were not seen before the owner saw them. open

## P8. Quality gap to OpusClip is real (owner: "the clips from Opus are really good")
- Our UI and flow are also behind (owner: Opus has "a magical easy design"). The blind comparison and a teardown of Opus screens are not done yet. open

## P9. Process problems
- Cards started sessions from `main`, which lacked 60+ commits (fixed by telling sessions to merge `feature/phase-e-posting`; the card tool drops `source_branch`). open
- Three sessions ran full suites at once and all crawled. rule written in `docs/roles.md`
- Push to GitHub is blocked by the permission classifier (reason "Sensitive Information Leakage"); `feature/phase-e-posting` is about 25 commits ahead of origin, a full backup bundle is in `.data/backups/`. open (owner can push)
- Chrome extension disconnects often. open

## P10. Instagram posting
- New Meta apps only offer Facebook Login for Business; the backend on `claude/instagram-posting-dcb8d3` targets the old Instagram Login. Chosen route is Buffer with a new account (owner step pending). open

## P11. Design problem: there is no rule for where a setting lives and where the owner sees it (raised by the owner 2026-11-29, trigger: "is music added automatically to all videos?")
- The owner could not tell whether music is automatic, per campaign or per clip, and could not find a switch. In the code that was read there is none (not searched exhaustively): the music stage decides per clip (niche, mood, speech share; 5 of 7 clips of the Max Amini run got no bed because they were speech-heavy) and the reason is stored in `clips.render_meta.music`. verified for the decision, no switch found
- Where decisions live today (verified from this session and the code): 
  - global settings table, scopes system / operator / account / campaign (Profile > Settings), for example `hook_show_s`, `clips_per_campaign_per_week`;
  - per campaign: ad label on or off, brand assets, brief rules;
  - per account: the Look (caption looks, templates);
  - per clip: hook text, timing, position, layout (clip editor);
  - adapter config rows in the database with NO screen at all, for example render size and preset (this is how the demo half-size setting stayed unnoticed, P2);
  - automatic decisions with no switch, for example music, tightening, camera zoom.
- Problem: the same kind of choice (for example hook time) exists at two levels without a stated rule for which wins; some choices have no level at all; some are invisible. The owner cannot predict what will happen to a clip or where to change it.
- Questions to settle in a design session (not now): which level owns which decision (global, campaign, account, clip), one place in the UI that shows the effective value and where it comes from ("music: automatic, off for speech-heavy clips, set by: default"), which automatic decisions need an override, and which hidden adapter settings need a screen.
- Status: backend built 2026-11-30 (`recipe.py`, migration 032, `docs/specs/recipe-api.md`): music, tightening, zoom, captions, hook, layout, camera now have switches and the resolver says value, reason and source for each. The Recipe sheet (UI) is F1's. open until the UI is wired

## Round 1 of the blind-ish comparison, read in Chrome on 2026-11-29 (Max Amini stand-up, 33 min). Read-only; nothing was changed or downloaded.

Reference facts about OpusClip for this video (from the project page): 31 clips in the list, each with a virality score from 99 down to 89 and a descriptive title ("A Surprise Proposal Takes an Unexpected Turn on Stage"), lengths in the first row 19 to 54 s, a boxed headline at the top of each clip written in an editor's third-person voice ("THIS PROPOSAL CAME WITH UNEXPECTED CONDITIONS", "A MOUNTAIN MEAL BECAME A MARRIAGE", "IS HE HER DATE, DAD, OR FUTURE HUSBAND?", "HER JEALOUSY EXPOSES THE JUST-FRIENDS ACT"), captions with a highlighted word, framing that changes per clip (one clip shows a two-person stacked layout), an "Edited" tag, search by keyword or moment, Post button, credit counter (their processing cost 33 credits).

Ours for the same video: 7 clips ready (one extra archived duplicate), each 47 to 59 s, spread over the video (starts at 328, 519, 554, 998, 1375, 1713, 1890 s). Hooks on screen are the speaker's own words ("She followed me to Palestine", "Convert to Islam tonight or no proposal", "Indians are so nice", "You need to fuck him more 100%"). Moments overlap with Opus' by topic at least twice (the Palestine meeting, the Vancouver story); timestamps of Opus clips were not read, so the overlap is by title only.

### P12. The source video's own burned-in subtitles stay in our clips and double with our captions
- Evidence: in the review screen of clip 1 a condensed grey subtitle line from the source ("I'M GONNA GIVE YOU THE RECIPE") sits at the bottom, cut off at the edges, while our own caption ("recipe here.") is in the middle. verified on one clip, visually
- No step detects hard-coded subtitles in the source. hypothesis (not searched in code)
- Status: open

### P13. Our hook is a quote; Opus' hook is a narrated headline about the tension of the story
- Evidence: the list above. This is what the owner asked for earlier ("an angle in the editor's voice, not a quote"). The angle arm was tried in the hook bake-off and invented claims, so it was not adopted. verified difference, the right fix is open
- Status: open

### P14. The "Why this moment" text in the review screen shows an unrelated "Hook: 3 things nobody says about your husband's future" next to a clip whose real on-screen hook is "You need to fuck him more 100%"
- Evidence: review screen, clip 1. The old suggested hook text from the hooks table is still shown as the hook. verified, source of the string not traced
- The same text says the moment "ends abruptly into a new story": the engine knows the clip ends badly and still ships it. verified quote
- Status: open

### P15. Review screen: the metadata block overlaps the bottom of the video and the source subtitles, hard to read
- Evidence: screenshot of /review at desktop width. verified visually
- Status: open (UI)

### P16. Clip lengths are almost all 47 to 59 s; Opus varies 19 to 54 s
- Evidence: DB for the run. The length range is decided by the engine and the campaign minimum and maximum; whether a stronger shorter cut exists for each moment was not tested. hypothesis
- Status: open

### P17. No ranked list with a score and a descriptive title per clip
- Opus shows 31 clips sorted by a score with a title each; ours shows one clip at a time (1 of 7) with a "Strong hook" label. The swipe flow is by design (decision 31), but the owner cannot see the whole batch at once. open, design

### P18. Some of the clips that were filtered out were really good (owner's note, 2026-11-29)
- Evidence: the owner's own viewing of the Max Amini run next to OpusClip's list; the review screen shows a "Filtered 40" chip and "1 of 7". Which clips were filtered and by which rule was not looked up yet; the owner can point at examples. observation by the owner, cause unknown
- Hypotheses (not checked): a quality gate or hook-score threshold removes clips the owner would keep; the per-campaign or portfolio caps cut candidates by rank (17 candidates became 7 clips, P6); filtered-out clips are not visible, so the owner cannot rescue them.
- What a fix would need to answer: what exactly "Filtered" hides, why each clip was hidden (one plain sentence per clip), and a way to see and bring back a filtered clip. Related: P6, P17.
- Status: open

## Owner verdicts on individual clips (calibration; not problems)
- 2026-11-29, Max Amini run, clip 1 of 7 (start 1713 s, 53 s, hook "You need to fuck him more 100%"): the owner liked it: "good captions, good shot, good clip". So the caption look, the framing and the moment choice worked here. The same clip still shows P12 (source subtitles doubled) and P14 (unrelated suggested hook text in the info block), which the owner did not mention. Use this clip as a positive reference when tuning.

## Owner priorities, 2026-11-29 (said in the owner's words, to be designed and then built through the role chain)

### P19. Pre-filters and automatic decisions are uncontrollable; the owner wants every one to be a control
- Wanted: a master option "Auto" (the system chooses everything, all manual controls disabled), and below it a control for each automatic decision: audio/music, hook, zoom, tightening, captions, layout, camera, clip length, number of clips, minimum score, caps, brand assets, and every filter that hides clips. Each control: Auto / On / Off (or a value). The screen shows the effective value and why ("music: off, speech-heavy clip"). Filtered clips are listed with a one-line reason and can be brought back. Same idea at clip level in the clip editor. This replaces P11's open question with a concrete direction. Backend done 2026-11-30: order campaign rule > clip > project > account > system, rows for number of clips, clip length, score cut-off, tighten, zoom, camera, layout, music, hook (+position), captions (+style), brand assets, presets Podcast/Stream/Gaming/Mine, Filtered list per video with bring-back (hard-rule moments stay out). Not rows yet: weekly clip cap and portfolio share (they cut the count after the moments are found), every hard gate filter (shown in Filtered with their reason only). UI open (F1). open
- Related: P6, P11, P18.

### P20. Adding a campaign or a video is split across pages
- Wanted: one entry "New project" or "New campaign" that stays in one flow (create or pick the campaign inline, add the video link or file, go on), instead of leaving to a separate campaign page to create the campaign first. The owner called the current choice weird. The IA rule "one feature, one place" is broken by the redirect after creating a campaign. open, design

### P21. The Home screen is confusing; the owner feels lost
- To discuss first: what the owner needs to see in the first second, what is running, what is waiting, what earned. Reference: OpusClip's project list. open, design

### P22. The social media connection has stalled and the lead was passive
- State: Instagram account `clipmind.official` is Creator with a bio; Meta app `ClipMind Poster` and a Business portfolio exist but new Meta apps only offer Facebook Login for Business; the chosen route is Buffer with a new account (owner step pending); YouTube and TikTok plans are written in `docs/social-accounts-plan.md`. New accounts need 3 to 5 days of warm-up before the first post anyway. open

## Filters loosened on 2026-11-29 (owner: "loosen the filters a bit so I can use it in the meantime")
What decided the number of clips (verified from the code and the database for the Max Amini run):
1. The per-niche profile in `content_profiles.config` sets clips per 30-minute episode, the maximum, the minimum and the length range. The podcast profile was 6 clips per episode, maximum 12, length 30 to 60 s. A 33-minute video gives round(6 x 33 / 30) = 7 clips: this is why the run produced 7 clips, and why almost every clip is 47 to 59 s. (Resolves the cause of P6 and P16 as design values, not a bug.)
2. A soft-score cut-off per episode at the 55th percentile (`THRESHOLD_PERCENTILE` in `moment_rank.py`): of the moments the engine rated, only the upper 45 percent were kept. Many dropped moments missed by a hair ("Scored 0.69, below this episode's cut-off of 0.69"). 77 moments were filtered in the database; most by this cut-off, some by "Ranked #13; this type keeps the top 12".
3. Hard gates (deal-breakers in `hard_gate`): brief terms to avoid, length outside the campaign's range, starts mid-sentence, starts by pointing back to something said earlier, already published, silent audio, almost no speech. Not changed.
4. Correction to P18: the review screen DOES have a "Filtered N" sheet with a rescue action (`FilteredSheet` in `web/components/Feed.tsx`); the owner's point that good clips were filtered stands, the problem is the sharp cut-off, not invisibility.

Changes made (all reversible):
- `THRESHOLD_PERCENTILE` 55 -> 30 (keep about the top 70 percent), `RATE_TOP` 12 -> 18 (the engine rates more candidates), general profile defaults in `profiles.py`: clips 5 -> 10, minimum 3 -> 4, maximum 10 -> 20, minimum length 20 -> 15 s. One test that asserted the old defaults was updated.
- Live database, `content_profiles` (backup of the old values in `.data/backups/content_profiles-20261129.json`): podcast clips 6 -> 15, max 12 -> 30, min 3 -> 5, min length 30 -> 20 s; stream, lifestyle, sports, film and tv: clips 5 -> 10, max 10 -> 20 (film and tv 16), min 3 -> 4, min length 20 or 15 -> 15 or 12; music and promo: clips 4 -> 8, max 8 -> 16, min 2 -> 3, min length 15 -> 12. These were edited by hand in the live database; the seed migration `012_moments.sql` still has the old values, so a rebuilt database goes back to them until this is made a migration or a control (P19). Made a migration on 2026-11-30 (`032_recipes.sql`: updates a profile only while it still has the old value, so the live database and later edits stay).
- Effect: a 33-minute podcast now targets about 16 clips instead of 7. With one worker (P1) more clips means a longer run.
- The code constants take effect after the app restarts; the profile values apply to the next source immediately.

## Lab findings, 2026-11-29 (engine lab, round 2; recorded, not fixed)
### P23. The candidate pool, not the cut-off, limits how many good moments reach the owner
On the Max Amini stand-up (33 min) the old settings left 15 candidates after the gates; of Opus's 31 clips, 3 were kept, 6 were dropped by the percentile cut-off, 4 by the "top N" cap, and 17 were never proposed at all. Raising only the clip target from 7 to 15 lifted the pool from 15 to 27 and Opus-pick recall from 0.13 to 0.42 at a flat cost (about $0.05). The 55 -> 30 percentile change matters little (10 vs 30: no gain). Numbers: `docs/bakeoff/shots/knobs_maxamini.md`.
### P24. Opus's clips cannot serve as precision labels on a stand-up show
Opus's 31 clips cover 61 % of the 33 minutes, so random 45 s windows already score precision 0.67 and recall 0.51 at 20 clips. Our best setting scores 0.75 / 0.58, a small edge on one episode. Opus is a coverage baseline here, not a taste label; the owner's blind side-by-side stays the real test (docs: opus-comparison plan).
### P25. Learning from swipes has too little data
50 labels exist (28 accept, 3 reject, 19 rescue), all from the own and topic engines and none from scout. Three rejects cannot train or validate a weighting. Learning should wait for about 100 rejects, and the scout engine needs its own labels first.
### P26. Ground truth for comedy and Arabic episodes is blocked on a YouTube Data API key
`YOUTUBE_API_KEY` is not in `.env`. Without it the lab cannot list a channel's Shorts or view counts at scale (YouTube blocks the unauthenticated route). The five earlier episodes matched only 6 official Shorts. Needed from the owner: create a free key and add one line, `YOUTUBE_API_KEY=...`, to `L:\Projects\Clipping\.env`.
### P27. The throwaway lab database does not carry the owner's live profile values
The lab run used migration defaults (podcast target 7). Anything measured with the lab must set the target explicitly (`SHOTS_KNOBS`), or it measures the old defaults.
### P32. The AI safety filter rejects stand-up and stream moments (sexual, self-harm), which crashes the blind judge
Judging `cur` vs `rec` raised `ContentFiltered` on `en_comedy2` (sexual) and `en_stream` (self_harm). The engine run itself finished on both. Stand-up is the owner's niche, so filtered moments are normal there: the compare step and `judge.py` should treat a filtered pair as a tie and go on, and the product should say "skipped by safety filter" instead of failing.
### P33. Replay heat does not validate comedy, Arabic or stream picks
Across the six new episodes the mean heat@8 is 0.17 (`cur`) and 0.15 (`rec`) against 0.19 random, and the position baseline is higher on four of six. Replay peaks reward intros and recaps, not the best jokes. Only the blind judge and the owner's own swipes separate engines on these shows. Needs real accepted/rejected data, not more replay curves.

## Analyst round 1, 2026-11-29 (measured on the Max Amini 33-minute stand-up, the file of source 9284d93f, real Deepgram and Azure gpt-5-mini; throwaway database `.data/analyst-run`; the live database was only read; no code, setting or live data changed)
Setup: the owner's live knob values were copied into the throwaway database (podcast 15 clips), render adapter as in live (540x960, ultrafast, crf 23, encoder auto), one worker, sequential. Machine: i7-9750H 6 cores, GTX 1660 Ti, 16 GB. Raw logs: `.data/analyst-run/` (`timings.jsonl`, `eta_poll.jsonl`, `exp_*`). Label: V = verified by a run, H = hypothesis.

### P1 result: where the 43 minutes go (verified)
One full run, 16 clips, 2567 s (42.8 min), cost 0.39 USD by the app's own estimate:

| stage | jobs | total s | share | per job |
|---|---|---|---|---|
| transcribe | 1 | 217 | 8 % | 217 s (Deepgram request 213 s) |
| signals | 1 | 11 | 0.4 % | 11 s |
| moments | 1 | 130 | 5 % | 130 s (LLM scout) |
| hooks | 17 | 648 | 25 % | 38 s (3 LLM calls) |
| render | 16 | 901 | 35 % | 56 s (29 to 87) |
| compliance | 16 | 43 | 2 % | 3 s |
| package | 16 | 618 | 24 % | 39 s (LLM only) |

- 152 LLM calls took 1433 s = 56 % of the whole run (mean 9.4 s, median 6.7 s per call). Render + transcribe = 43 %. V
- Parallelism, measured; the safe answer is "very little":
  - LLM stages (hooks; package and moments use the same endpoint): 8 hooks jobs sequential 319 s; 2 threads 276 s; 4 threads 276 s; 8 threads 270 s. Jobs finish about one every 34 s whatever the thread count, and each job gets slower (64, 117, 153 s average). The Azure for Students deployment serves requests one after another or caps tokens per minute. V (cause on the Azure side: H)
  - Render (4 clips): 1 thread 262 s, 2 threads 260 s, 3 threads 258 s; at 1080x1920 1 thread 262 s, 2 threads 322 s (slower). V. GPU: NVENC utilisation averaged 2 to 8 % (peak 97 % only at 1080p), VRAM max 206 MB of 6 GB. The GPU is not the limit.
- Cause of the slow render, from a profile of one render job (63 s): face tracking (`faces.face_tracks`, `_face_crop`) = 54 s (86 %): `cv2.copyMakeBorder` 25 s over 17,555 calls, face detection 7.7 s, own Python 6.9 s. The encode itself = 6 s. V. This is why NVENC, resolution and threads barely change the render time.
- The first live run was slower than today's isolated run on two stages: signals 254 s then vs 10.9 s now (code unchanged since 2026-11-18, nothing else was queued), transcribe 609 s vs 217 s. Cause unknown: machine load from other sessions (P9) or a slower network that night. H
- Status: open. Levers by measured share: (1) LLM latency per call (P5), (2) face-tracking cost per render, (3) transcription upload (P4).

### P4 result: the transcription time is the upload of an uncompressed WAV (verified)
The 217 s transcribe job: audio extraction 2.0 s, file hash 1.0 s, Deepgram request 213.3 s (upload of 63.4 MB WAV plus Deepgram time), parsing 0.003 s, database write 0.05 s. So 98 % is one HTTP request.
- Same audio in other formats (my calls): Opus 24 kbps (5.9 MB, encode 18 s) with the app's params (diarize, utterances): 26.2 s; Opus with basic params 14.7 s; WAV with basic params 140 s; WAV with the app's params 213 s. Words: 4137 (WAV) vs 4126 (Opus), 0.3 % apart. Uplink to a neutral endpoint: 5.9 MB in 14 s, 43.7 MB in 94.5 s, 63.4 MB in 110.6 s, about 0.45 MB/s. So Deepgram's own processing of 33 minutes is about 10 to 25 s; the rest is upload on this home line. V
- Not our post-processing (0.05 s). Diarization costs about 11 s. Opus encode costs 18 s CPU, total about 44 s instead of 213 s. The 609 s of the first run: the same call on a slower or busier uplink. H
- Status: open (cause verified; the fix is a Builder task).

### P3 / P3b result: the time-left numbers (verified by replaying the real run every 10 s through `progress.overview`)
- The per-job estimate in `job_progress.py` does NOT include queue wait: `started` is set when the handler is bound, after the job is claimed. The queue-wait hypothesis is refuted for that file. V
- The wrong number comes from the clips stage in `progress._step`: `spent` counts from the creation of the first hooks job, but `done` only counts clips that left status 'rendering' (which happens at the compliance step), and the single FIFO worker does all hooks, then all renders, then all compliance jobs (breadth first). The first clip counts as done only after about 1740 s of work, and the estimate is spent / done x remaining.
- What the owner would have seen in my run: no time left and no percent while transcribing and finding moments (first 5 min); "0 of 17 clips made" with no time left from minute 5 to minute 34 (29 minutes); then 13,114 s (3.6 h) when 526 s were left, 8,379 vs 406, 4,386 vs 346, 2,640 vs 286, 1,644 vs 226, 745 vs 106, 328 vs 46. Transcription shows no progress at all because the Deepgram request reports nothing while it runs. V
- An estimate by remaining work (remaining jobs per type x mean duration of that type, with the first live batch as prior before a type has run), replayed over the same run: median error 6 %, within +-13 % from minute 7 to 34, over by 50 to 100 % in the last 6 minutes because one package job took 99 s (use the median, not the mean). V
- P3b: no whole-run figure exists; the same estimate gives "n of m clips ready" and one time left. open

### P5 result: hook cost and wall time with 1, 2, 3 calls (verified on 6 real segments, gpt-5-mini called directly)

| calls | what | mean wall | cost at list price |
|---|---|---|---|
| 1 | single "hooks" call (lexicon formats) | 21.5 s | 0.006 USD |
| 2 | producer + writer | 32.8 s | 0.009 USD |
| 3 | producer + writer + editor (the app today) | 39.2 s | 0.011 USD |

- Almost all of it is the model thinking: 1900 to 3500 reasoning tokens per call for an answer of about 150 tokens. `reasoning_effort` is not set anywhere in the code; API version 2024-10-21 accepts it. The whole 3-call chain on 2 segments: default 41 s and 53 s, `low` 18 s and 16 s, `minimal` 6.1 s and 5.3 s (0 reasoning tokens, about 330 output tokens instead of 5400 to 7200, so cost falls about 10x). V for time and tokens. Quality at `low` or `minimal` is NOT measured (2 segments; the lines differed but were plausible). The earlier bake-off (56 to 67 %) used the default effort, so a bake-off is needed before any change.
- Hooks (25 %) and package (24 %) are both pure LLM stages; both would shrink the same way. One call hit the 180 s read timeout once while I ran this, so a tail exists. V

### P2 result: render size and encoder (verified; 4 clips of 33 to 38 s per row, one thread)

| setting | per clip (wall) | bitrate | size per clip |
|---|---|---|---|
| 540x960 NVENC (live today) | 65 s | 1.9 Mbit/s | 8.6 MB |
| 1080x1920 NVENC | 65 s | 5.0 Mbit/s | 22.1 MB |
| 1080x1920 x264 veryfast crf 20 | 69 s | 3.4 Mbit/s | 15.4 MB |
| 540x960 x264 ultrafast | 62 s | 3.3 Mbit/s | 14.9 MB |

- Resolution and encoder change the render time by less than 10 % because 86 % of it is face tracking. 1080x1920 on NVENC costs no extra time and 2.6x the disk (16 clips = 350 MB). The live `ultrafast` preset is dead for this machine: NVENC ignores it, and every live clip was encoded by NVENC (`render_meta.encoder` = nvenc on all 22). V
- The source is 1920x1080, so a 9:16 crop holds 608x1080 real pixels; 1080x1920 is an upscale (as at Opus). One frame side by side (540 / 1080 NVENC / 1080 x264): the 540 file is a little softer with blocking on the shirt, the other two look alike. No VMAF or SSIM run. V by eye, metric not measured.
- The first group ran at 80 s per clip (cold start or other load); later groups 62 to 69 s; treat +-10 % as noise.
- Status: open (the owner chose to keep 540x960; these are the numbers for the decision).

### P12 result: burned-in subtitles of the source (verified on the 3 source files still on disk)
- The Max Amini source has burned-in subtitles: condensed white all-caps text in the lower third, a yellow second voice, and a "MAX AMINI" watermark bottom right. Sampled every 30 s, 45 of 66 frames of the 33-minute video carry a subtitle line; the 14-minute second special carries them on 8 of 16 sampled frames (eyeballed on contact sheets); the third file (a 60 s clip) has none. The other 6 source files of earlier runs are no longer on disk, so no library-wide rate exists; 2 of 3 is a small sample from one channel. V
- A cheap detector works: take 16 to 66 keyframes, look at the lower band for bright (white or yellow) strokes with a dark rim merged into a wide thin block (OpenCV threshold + morphology, about 6 ms per frame plus 0.1 to 0.3 s to extract each frame). On the 66 frames there was no hit on frames without subtitles; it misses short lines and lines on bright backgrounds (about 8 of 11 per frame on the second video); a video verdict of "3 or more hits in 16 frames" was right on all 3 videos. Needs a bigger test set and a tie to speech timing. V on a small sample.
- What Opus does: nothing. Its help page "Change or Remove Captions" (help.opus.pro, read in Chrome) says that for burned-in captions there is no way for OpusClip to remove them, the only way is a source without them. I did not check Opus's own output of this video for doubled lines. V (documentation)
- Status: open.

### P14 result: where the unrelated "Hook: ..." text comes from (verified in code and database)
- `candidates.reason` is written once by `moments._store` (moments.py lines 315 to 318): the engine's reason sentence plus " (Hook: <the engine's own opener>)". The review screen shows that column as "Why this moment" (`review.py:159`, `Feed.tsx:412`). The opener "3 things nobody says about your husband's future" is the engine's own `hook_text` for that moment, written to the pattern `shocking_number`, whose example in migration 022 is "3 things nobody says about {x}". V (candidate row: engine own, hook_pattern shocking_number).
- Later the hooks stage writes the real hook and `_with_pattern_hook` lets the engine's line compete; it lost, so the clip shows "You need to fuck him more 100%", but the stored reason text is never updated and never follows an edit by the owner. 6 of 101 live 'own' candidates carry such a suffix (41 have a hook_text). V
- "Ends abruptly into a new story" is the engine's LLM reason sentence, shown as a fact about a clip that was shipped anyway. V
- Status: open.

### Other facts found on the way (verified)
- The live database holds 22 clips for the Max Amini campaign (8 accepted, 13 ready, 1 archived) from two batches; the second batch (16 clips) took about 34 minutes.
- Source files of earlier runs are missing from `.data/storage/sources` (3 of 9 left) although the retention default is 30 days; nothing of mine deleted them; not investigated.
- A connection to the live embedded Postgres through `localhost` costs 5 s (IPv6 first); `127.0.0.1` is instant.
- The Deepgram request has a 600 s timeout; the 609 s transcription of the first run was close to a hard failure.

## Buffer posting build, 2026-11-29 (recorded, not fixed)
### P28. Buffer GraphQL field names are from the docs, not yet run live
`needsApproval` (listed non-null in the schema but absent from Buffer's examples), the TikTok metadata block (`isAiGenerated` only), the YouTube `categoryId` "22", and the Instagram `shouldShareToFeed` are unverified. The first dry run checks channels and token only; the first real post is the real test. Buffer's own error text is shown to the owner when a field is rejected.
### P29. The old `BufferScheduler` (stage `scheduler`, legacy REST) is still in `vendors.py`
It targets `api.bufferapp.com/1`, retired 2027-02-01. The new route does not use it (it is a `publishing` adapter). Delete or keep it as the manual-scheduling fallback: owner's call.
### P30. Buffer Free shows 1 or 5 API keys in its own pages
Buffer's rate-limit page and pricing page disagree. One key is all this needs.
### P31. R2 clips stay in the bucket until a lifecycle rule removes them
Only the Funnel host expires links by itself. The R2 path deletes the file once Buffer reports the post sent, but a worker restart forgets which file belongs to which post; the 1-day lifecycle rule is the backstop.

## Changes made on 2026-11-30 (owner said: do what is required, work without stop)
- Engine knobs raised to the lab values: `moments_scout.PER_MINUTE` 0.8 to 2.5, `moments.RATE_TOP` 18 to 30 (test: a 33-minute source asks for at least 15 moments). Revert = those two numbers. Judge win-rate of the new values 0.72 (hint, not proof; P32/P33).
- P4 (transcription): audio goes to Deepgram as Opus 24 kbps (about 1/15 of the WAV in a test), WAV fallback if ffmpeg fails. Analyst measured 217 s to about 45 s. Words differed by 0.3 % in the analyst's test; not re-measured on the live run yet.
- P5/P1 (hooks): `reasoning_effort=low` for hook_brief/hook_write/hook_edit (analyst: 41 s to 18 s on 2 segments). Quality at low effort is NOT measured: **needs a hook bake-off before it is trusted**; per-task override in the LLM adapter config `effort` (set `{"hook_write": null}` style entries to undo). A deployment that rejects the parameter is retried without it.
- P3 (time left): the clips stage now counts the work of every job (hooks, renders, checks) instead of only fully finished clips, and the time left is spent/finished x remaining. Not yet checked on a live run.
- Still open: P1 render face-tracking cost (A3), P2 half-res render, P12 doubled source subtitles, P13 hook style.

## P34 Adding a campaign by link gives a review page where every field is "unclear" (owner, 2026-11-30)
- Evidence: owner added https://contentrewards.com/c/campaigns/c78dfc62-45dc-45cd-896c-75b63a4f674c; the campaign page shows Model, Rate, Minimum views, Maximum per clip, Budget, Platforms, Music all "unclear", with "Confirm rules and approve" first. Screenshot in the conversation of 2026-11-30.
- Cause (hypothesis, not yet checked): the link page needs the owner's sign-in, so the system only has the link, not the brief text. Nothing on the page says this, so it looks like a broken result.
- Design problem: the screen should say "I could not read this page, paste the brief text" instead of asking to confirm empty rules. This is spine step 1 (browser clipper). Status: open, not fixed.

## P35 "Request failed (500)" when reading a campaign (owner, 2026-11-30)
- Evidence: web log `Failed to proxy http://127.0.0.1:8787/api/campaigns/spec Error: socket hang up` (ECONNRESET). The API itself stayed up (health ok).
- Likely cause (not reproduced here, the endpoint needs the owner's sign-in): reading a brief fetches each link and calls the model once per page; the Next proxy gives up after 30 s by default.
- Change made: `experimental.proxyTimeout` 300 s in `web/next.config.mjs`; app restarted. Not yet confirmed by the owner. If it still fails, the API log is the next place to look (the API's own errors are not written to a file today: a gap).

## P36 Audit: how well the system read the Joey x Streetbike Tommy campaign (owner, 2026-11-30)
Compared the review screen the owner pasted against the saved page (`L:\Joey x Streetbike Tommy Jet Ski Backflip _ Content Rewards.html`, visible text and real link targets). Verified by reading both; nothing fixed.

**Read right (11):** model CPM; $2.00 per 1,000 views; minimum payout $1; platform Instagram only; wanted content Entertainment; logo required; both handles required in captions (@meetjoey, @street_bike_tommy); no product claims, purchase prompts or competitor branding; no artificial traffic (bots, bought views, boosting); do not repost the examples; hook rule, 9:16, readable captions, keep text away from platform overlays; public Instagram account required.

**Wrong or missing (7), ordered by harm:**
1. "Drafts require pre-approval before posting" is not in the review at all. It changes the flow: the owner must submit a draft and wait before posting, so our swipe-right post must not fire first.
2. Total budget shows "Not stated"; the page says $2,500 total, $220 used, $2,280 left.
3. Maximum payout per clip $100 is not shown; the page states it.
4. "Submit only from social accounts approved for this campaign; native analytics may be requested" is missing (account rule).
5. "Use only the source footage currently approved; more videos coming later" is missing.
6. Logo rule read only as "required". The page adds: keep the warning label intact and legible, do not crop, alter, cover or remove it. Our brand overlay must check that, and platform overlay safe areas.
7. Rank/earning facts the owner may want (Joined, 145.2K views total, rank 1 of 1) are ignored; harmless.

**Links: the main failure.** 18 links were kept, almost all junk (thumbnail images, svg icons, the words "instagram" and "meetjoey"), each asking the owner to paste text. The four real ones arrived as names only, with no address: the .zip, EXAMPLE CLIP #1 and #2, and "YouTube Video File (FOOTAGE FOR CLIPPING)", marked "Not read". Their real targets exist only in the page's link addresses (never in copied visible text):
- footage: a Google Drive file, `https://drive.google.com/file/d/1xqpQFfGPU7DM9xbvcW-pQleEvCmUgg04/view?usp=sharing` (public share link);
- zip: `https://crusercontent.com/.../references/assets/614b1f0e-...zip` (public file host);
- examples: two Vimeo share links (style references, not footage).
So copying text loses the footage address; the clipper must send the link addresses together with the text, then fetch the Drive file after the owner starts the campaign (owner rule of 2026-11-30). Link list needs a filter: keep only links from the Reference materials block and explicit "link" words, drop images and icons.

Status: open. Evidence for the clipper spec and for the extractor (items 1 to 6) and for the link filter.

## P37 Brief review: Edit allows a blank, "Remove" reads as exclude, the form looks bad (owner, 2026-11-30)
Collected only, not fixed. Seen in `web/components/BriefReview.tsx`.
1. **Blank value after Edit.** Editing a found field lets the owner save an empty value. The "unclear" row blocks an empty save (its Save button is disabled when empty), the edit row of a found field does not (check `ValueEditor`). A field must always end in an explicit state: a value, **Not stated**, or **Skip/Not applicable**, never silently blank.
2. **Remove means two things.** The button is called Remove and the row shows the label struck through, which reads as "this rule is excluded / does not apply". The owner wants a smart distinction: **Ignore** (do not use this rule for the campaign, keep it visible) versus **Does not apply** versus **Delete (my mistake)**. For rules the system must not turn a removed prohibition into permission: removing "Not allowed: purchased views" must never mean "allowed".
3. **Form design.** The review is a long list of plain rows. Owner wants: answers as bubbles/chips (choices such as platforms, yes/no, not stated, skip), grouped into sections or tabs (Payout, Platforms and content, Captions and logo, Rules and bans, Links), with the unclear and the important ones first.

## P38 "0 items found": the brief reader hid model failures (owner, 2026-11-30)
- Evidence: review showed "0 items found · 2 need your answer" for the Joey campaign; the model adapter was active and a direct call with the same page text worked (38 s, items returned). `brief_spec.extract` and `brief_reader._llm` did `except AppError: return {}`, so any dropped call looked like an empty page.
- Change: one quiet retry, then `read_failed` ("I could not read this campaign just now... press the button again"). Test added. Root cause of the single failure not known (the API log had no error line because the error was swallowed).
- Also P39 (found with P35): the real Joey brief is the first brief with two handles; test briefs never had a list value, hence the 500 fixed earlier. Test added. Lesson: run a real saved page through intake before telling the owner to try.

## P40 Brief review shows "Total budget ($) 2500" twice, both 0% (owner, 2026-11-30)
- Evidence: two identical rows (value 2500, 0 % confidence, Edit/Remove each). 0 % confidence means they were placeholders the owner answered by hand.
- Checked (backend, replayed): an empty read creates one placeholder for the budget; answering it and pasting link text (once or twice) leaves one item. So `merge_items`/`merge_pasted` do not duplicate. Not reproduced. Not a grouping bug in the labels (`briefSpec.ts` has one budget label).
- Unknown: how two placeholders arose; suspect the review was built from two reads of the same campaign (the earlier failed read, which returned no items, then the retry), or the page state kept the older spec when re-adding. Needs the owner's exact steps.

## P41 Campaign creation answered 500 on unexpected model answers (owner hit it 3 times, 2026-11-30)
- Evidence: log tracebacks (`KeyError: 'code'` in `agents/rules.py`, earlier `unhashable type: 'list'` in `brief_wiring.py`).
- Root cause: both readers trusted the shape of the model's JSON; the test model always answers in a perfect shape, the real one varies run to run.
- Change: crash-proof helpers in the rules agent (`_items`, `_in`), a code default for model flags, one retry in the brief reader; junk-answer tests for both readers (every field gets None, text, number, list, dict, bool). Status: fixed; the class is covered, other readers of model output (hooks, moments) were not swept: check them next.
- Process rule: before telling the owner to try, push a real saved page through the real model and the intake.

## P42 Campaign page after creation: the review answers are lost or wrong, nothing can be re-edited (owner, 2026-11-30)
Verified from the page the owner pasted, against the saved Joey page.
1. **Logo given in the review form is not carried over.** The form's logo field only keeps a link; the campaign page still says "This campaign requires the brand logo. Upload it here, or its clips are blocked." and shows empty upload slots. He did the same step twice. The form should hold the real file (or the system fetches it, see owner note on the zip) and the campaign page should show it as done.
2. **Wrong number: "Maximum per clip $1.00".** The page says minimum payout $1 and maximum payout $100. The system shows $1 as the maximum (the old rules reader took the minimum for the maximum; the spec reader read minimum payout correctly but its max is missing). A wrong cap is a real risk (clips may be judged against the wrong limit). Open: confirm in `agents/rules.py` and the wiring which source set it.
3. **Answers typed in the review form are not all on the campaign page.** "Minimum views" shows unclear, music unclear; the form's other answers (language, length, budget used) have no place here. Two readers produce two different pictures of one campaign (see the music banner note).
4. **No way to re-edit here.** The campaign page is read-only for payout and rules; the Edit/Skip controls of the review form exist only before creation. The owner must be able to change any field after creation with the same controls, and a changed field must say who changed it.
5. Creator fee "10%": the page did not state a fee; its source is unknown (marketplace default?). Show where it comes from.
Status: open, not fixed. These feed the redesign of the brief review and the campaign page (P37, P36).

## P43 "Open Review" button after adding footage does nothing (owner, 2026-11-30)
- Evidence: owner pressed it after "Fetching the video..."; nothing happened. Code: a plain link `/review?campaign=<id>` in `web/components/Places.tsx:158` (it is inside the add-footage sheet, so the sheet may sit on top or the route may refuse a campaign with no clips yet). Not reproduced; the app was not touched.
- Open question: does `/review?campaign=...` show an empty state when no clip exists yet? It should say "Fetching, nothing to review yet" with the progress card.

## P44 Footage fetch from Drive fails with a misleading message (owner, 2026-11-30)
- Evidence: owner got "The link opened a web page, not a video. Make the file viewable by anyone with the link." for `Havasu V4.mp4` (946 MB). Checked read-only with curl: the file IS public. A plain GET of `drive.usercontent.google.com/download?id=...&confirm=t` returns an HTML page titled **"Google Drive - Quota exceeded"** (2 KB): Google limits downloads of a popular public file for 24 h. A **Range request for the first bytes returns the real video (206, video/mp4)**, so ranged chunk downloads may still work (not tested for the whole file).
- Problems: (1) the message blames the sharing setting, the real cause is Drive's quota, so the owner would change the wrong thing; (2) the fetch gives up on the first HTML page instead of trying ranged chunks or a retry later; (3) there is no fallback: another route is the owner's browser (signed in, "Make a copy" into his own Drive, then download), or opening the file in his Chrome.
- Not fixed (notes only). Message text is in `backend/clipping/sources.py:197`.

## P45 Only 5 clips from the 8.6-minute Joey video (owner, 2026-11-30)
- Evidence: the engine stored 6 candidates (1 filtered, 5 rendered), 24 to 42 s each, scores 0.37 to 0.87. The count comes from `profiles.target`: the profile's clips per full episode scaled by length, with a floor. The campaign used the profile **podcast** (category default): 15 clips per 30 min x 8.6/30 = 4.3, rounded to 4, then raised to the floor `min_clips` = 5. So 5 is the floor, not a judgement about this video.
- Problems: (1) the count is a formula of duration, not of how many good moments the video holds; (2) the category defaulted to podcast for a jet-ski entertainment campaign (wrong profile; sports or entertainment would give different counts); (3) Opus gave about 1 clip per source minute on the earlier test (31 from 33 min): the same density would be about 8 here; (4) the scout asked the model for up to 20 moments but only 6 candidates survive: the funnel stage that cut them (overlap, threshold, filters) is not recorded, so the owner and I cannot see why.
- Not fixed. Ideas: pick the profile from the campaign (and show it), let the score cut-off decide the count above a low floor, record each stage's count ("asked 20, got 14, overlap removed 4, threshold removed 3, kept 6") and show it in the Filtered sheet.

## P46 Clipper review of the 5 Joey clips (2026-11-30; frames extracted at 5 points per clip, viewed one by one)
Verified by looking at the frames (clips at `.data/storage/clips/<id>/final.mp4`, 540x960). Nothing fixed.
1. **The engine picked talking, not the stunt.** The campaign is "Jet Ski Backflip". No clip is built around a backflip; in clip 3 the rider is a tiny figure far away at the moment of the jump. The scout reads the transcript; action with little speech is invisible to it. Loudness and scene signals exist but do not pick moments here.
2. **Logo is small, mid-frame and over the subject** (about 30 % down, right of centre; over a hand and face in clips 1, 2, 5). The warning text inside the logo is too small to read, while the brief says the warning must stay legible. Our logo also doubles the source's own JOEY branding.
3. **The source's own sponsor segment ended up inside clips 1 and 6**: a big "JOEY x AMERICAN BR..." card, "MEETJOEY.COM" and the nicotine warning box, sliced by the vertical crop ("NING: This product contains...", "WARNING: Th... Nicotine i..."). A cropped warning is a compliance risk and it is the sponsor's ad, not a funny or exciting moment.
4. **Framing and tracking:** clip 4 has frames of empty sky and water and of someone's bare back; clip 3 ends on the back of a head with headphones; clip 3 opens on close-up legs. The crop follows people (faces), not the action, and does not punch in on the jump.
5. **Source graphics get cut by the crop:** "S FLAVORS*" at the bottom edge (clip 5), lower-third names cut to "AL RACE-CAR & STUNT DRIVER / EINFELD" (clip 6).
6. **Hooks:** clip 1 ("Backflip seven weeks after major spine surgery") and clip 5 are good; clip 3 "Now I know why he has so many children" is an off-topic crude joke for a brand campaign; clip 4 "Squeeze the pole come back up" is unclear.
7. **Music on 2 clips** ("podcast clip has room") because the campaign used the podcast profile.
8. **Render size 540x960** (leftover, P2): soft picture.
Would a real clipper post: clip 1 (after cutting the sponsor card) and maybe clip 5; not 2, 3, 4, 6 as they are.

## P47 Review screen is overloaded (owner screenshot, 2026-11-30)
Counted from the screenshot of the Review feed on desktop, one clip:
- Top: campaign title (clipped at the left edge, "Joey x Streetbike Tommy Jet Ski Backflip" starts cut), progress line, 5 pills (Rules OK, Mute, "1 of 2", Shuffle, Stop here).
- Right: 7 round buttons (fullscreen, compare/filter, bookmark, edit, text, reject X, accept check).
- Bottom over the video: 8 lines (account @sample_owner_ig, platform, language, length; "Swipe right posts to Instagram ... (manual)"; the caption; "Why this moment: ..." with the hook repeated in brackets (P14 again); "No view minimum on this campaign"; "Top-paying campaign").
- Inside the video: our logo in the middle over the speaker's eyes, the captions, and the source's own graphics.
About 25 separate things on one screen. The clip itself is a narrow strip (about a third of the width) with large black areas on both sides on desktop. The account shown is a placeholder ("sample_owner_ig"). The bottom block overlaps the video (P15 still open).
Principle for the redesign (to discuss with him): the clip and two actions (accept, reject) are the screen; everything else is one tap away. Not fixed.

## P48 Save (bookmark) makes the clip vanish from the feed (owner, 2026-11-30)
- Evidence: after pressing the bookmark button the clip disappears. Code: `web/components/Feed.tsx` treats Save for later as a decision: "Accept, reject and save for later all work the same way: the clip leaves at once" (line 525) and moves it to Review Later (status `review_later`). It is built as a third decision, not as a mark.
- Owner expectation: Save is a mark, not a decision. The clip stays in place and the button changes state (turns white/filled), and it can be unmarked. Decisions (accept, reject) move on; marks do not. Also, the three clips of the Joey run now sit in `review_later` because of this.
- Not fixed. Same family as the controls model: one visible state per clip.

## P49 Hooks are terrible (owner, 2026-11-30, after seeing the 6 Joey clips)
- Hooks seen: "Backflip seven weeks after major spine surgery" (good), "I tried to backflip a Jet Ski" (plain quote), "Now I know why he has so many children" (off-topic crude joke for a brand), "Squeeze the pole come back up" (unclear), "What if you learned backflips on a Jet Ski?" (ok), "A horsepower per pound" (a quote fragment). Most are lines copied from the speech, not an editor-written headline (P13 again).
- **Suspect I introduced today:** the hook calls now run with `reasoning_effort=low` (change of 2026-11-30, analyst measured only 2 segments for time, quality never measured; I wrote that a hook bake-off is needed before trusting it). These clips were made with it. The earlier bake-off (56 to 67 %) used the default effort. Not proven that the low effort is the cause; the quote-style problem existed before (P13).
- To settle it (needs his go): run the same 6 segments with effort low vs default vs a stricter prompt (campaign aware: topic from the brief, no off-topic jokes, headline not quote) and let him pick blind. Revert = remove the `effort` default for hook tasks in `adapters/vendors.py` (one line), not done.

## P50 Library page (accepted clips) shows the vertical clip as a wide cropped banner (owner screenshot, 2026-11-30)
- Screen: `/library` (reached from Profile; "Library" is not in the sidebar). One card per accepted clip: campaign title, platform, hook line, then the video in a very wide frame (about 1120 x 450 px), then four stat boxes (Views 48 h, Views 7 days, Watch time, Earned) all showing a dash because there are no numbers yet, then the "accepted" badge. The card is taller than the screen; one clip fills the whole view.
- Problems seen: (1) the 9:16 clip is stretched/cropped into a wide frame, so only part of a face is visible and the owner cannot judge the real clip; (2) four empty stat boxes take half the card for numbers that do not exist yet; (3) no filter by campaign or status, no per-platform post status (waiting, scheduled, posted, failed); (4) the page is hidden (Profile, not in the menu); (5) the hook "A horsepower per pound" is shown as the title with no sentence of why.
- This is the screen the owner called the worst. His decision: use the Review screen (same layout, a filter for accepted and the post status) instead of this page. Not fixed.

## P51 Posting queue lists 22 practice clips as "to post" (owner screenshot, 2026-11-30)
- Screen: Posting queue, "22 to post". Every row is "Practice · My first videosss", badge "Practice · not for posting", "No account · No platform · due any time", then the hook line only (e.g. "Ukraine and Russia world peace", "Vancouver's hottest sits next to you", "You have a boner?", "Indians are so nice"). No thumbnail, no action, no status.
- Problems: (1) practice clips are in the posting queue and counted as work to do, although they are marked not for posting; (2) a row has no picture of the clip, no account, no platform, no time, no button; it cannot be used for anything; (3) the old stand-up hooks shown are crude or offensive lines: the same hook-quality problem as P49, and a brand-safety problem for any real campaign; (4) the count "22" hides that the real Joey clips are not what the page is about.
- Decision from the owner: this page goes away, accepted clips move to the Review screen with a filter. Practice clips should never appear next to real campaigns. Not fixed.

## P52 "Publish checklist" sheet on a practice clip (owner screenshot, 2026-11-30)
- Contents: title "Publish checklist", a gray line "Practice · My first videosss · no account · no platform", a Caption box with "Copy caption", the caption text, "Download the approved video", a paragraph saying a practice clip cannot be posted or scheduled and no money is tracked, "Move back to Review Later", "Close".
- Problems: (1) it is called a checklist but has no checklist (no steps, no ticks); (2) the sheet opens fully before saying that nothing can be done with the clip: the useful sentence comes last; (3) the caption is poor: "#ad" is added to a practice clip, the text has a transcription slip ("Ukraine and Russia triple d world peace"), the hashtags are generic words ("#point #unbelievable #world"), and the box cuts the caption off after three lines so the owner cannot read or edit all of it; (4) "no account · no platform" shows missing data as plain text instead of a clear "choose where to post" action; (5) three actions of equal weight (Copy, Download, Move back), none clearly primary; (6) "Move back to Review Later" uses the Review Later pile that P48 shows is confusing.
- Goes with the Posting queue decision: this sheet should become the clip's details inside the Review screen (three dots): caption editable in full, platform and account choice, the post status, one primary action. Not fixed.

## P53 Alerts page (owner screenshot, 2026-11-30; extends the alerts redesign note)
- Seen: "Needs you" alert from 11/29 about a clip of an old campaign ("AWWAL MARRA", blocked for length: "Open Review to fix or remake it", but no button to open it); two identical "Heads up" alerts (11/30 03:10 and 03:03) "The fetch source step failed. The link opened a web page, not a video. Make the file viewable by anyone with the link." (the wrong cause, see P44); an alert from 11/25 about a market service ("clippingalpha did not answer after 3 tries"). Each has a tag, a long timestamp, one sentence, a "Technical details" fold and buttons "Got it" and "Snooze 4 h".
- Problems: (1) alerts name no action: no Retry, Upload, Open campaign buttons, only Got it and Snooze, so nothing can be solved from here; (2) the same failure appears twice (no grouping of repeats); (3) old alerts of other or finished things sit with the current ones, no order by what needs him now; (4) internal wording ("fetch source step"); (5) the cause shown for the footage failure is wrong (P44); (6) no campaign shown on each alert, no link; (7) Snooze 4 h and Got it do not say what happens to the problem.
- Design rule for the redesign: one sentence of what happened and why (true cause), the one action button, grouped per campaign, repeats folded into one with a count, resolved items folded away. Not fixed.

## P54 Home screen (owner screenshots, 2026-11-30: "just look how ugly is this")
Seen, top to bottom:
- Black hero "NEXT / 1 clip is ready to post / Accepted clips are waiting to go out / Post 1 clip" (which clip, for which campaign, to where, is not said).
- Two round campaign avatars with cut labels ("Joey x Str...", "Practice · ...").
- "Needs you: 5 alerts" showing only the oldest one (a blocked clip of the old campaign "AWWAL MARRA").
- "Your videos": the Joey campaign appears TWICE: one card "Stopped" (red) with five step chips all grey except "Video received" in red, an empty bar, "Clips come after the moments", and a red box with the wrong Drive error and "See Alerts"; one card "Ready - 6 clips" with a stray word "view" under the title. The failed attempt stays next to the success.
- "Net pay per hour $0.00, Confidence: low, Ledger"; "This week, with pending payouts, month $0.00, paid $0.00"; tiles "2.5 / 5h Hours today", "14 Accepted", "0 Posted".
- "Campaigns" list: Joey ("$2.00 / 1k, No deadline, 100% budget left") and the Practice campaign in the same list.
Problems: (1) one campaign shown twice, failed and finished (state per campaign, not per attempt); (2) wrong numbers: "100% budget left" while the brief says $220 of $2,500 is used; "14 Accepted" counts old practice clips, the real run has 6 clips; (3) the practice campaign sits next to the real one and feeds the counters; (4) money block shows zeros with "Confidence: low" and takes half the width; (5) the hero button does not say what it posts; (6) five different card styles, chips, badges and colors compete; (7) the alert shown is the oldest and from another campaign; (8) the same state shown three ways (chips, bar, text).
Matches his earlier "HELL" verdict. His question for the design round stands: what must he see in the first second? Not fixed.

## P55 Publish checklist on a real Joey clip (owner, 2026-11-30)
Pasted sheet: clip "Joey x Streetbike Tommy Jet Ski Backflip", account @sample_owner_ig, Instagram Reels. Caption "This is kind of my spare parts boat. Would you chase more speed or keep it simple and reliable? @meetjoey @street_bike_tommy #boat #horsepower #little #around #start". "Where should it go?" lists YouTube Shorts (@sample_owner_yt, "The campaign does not allow this platform"), Instagram Reels (@sample_owner_ig, "You post it by hand"), TikTok (@j, "The campaign does not allow this platform"). Checklist: three ticks (own active account on an allowed platform; file matches the accepted version) and one open item ("Brief re-checked and unchanged for this batch: not done"), then manual boxes (right account and platform; paid-partnership toggle set by hand; caption pasted starting with the disclosure; hashtags, tags and mentions checked; "I re-read the brief: unchanged"), a red line "It is outside this account's posting window (09:00 to 22:00)", and "Confirm and post (1) / Fix the locked items first".
Problems:
1. **The accounts are sample accounts** (@sample_owner_ig, @sample_owner_yt, @j). The real Buffer channel `clipmind.official` is not an account in the system, so Instagram says "You post it by hand" and Buffer cannot be used. Needs: link each account to its Buffer channel (service and name) and show it.
2. **Blocked by the posting window (09:00 to 22:00)** at 04:xx. A time rule locks the post; per his rule it should be an alert and a choice (post now / schedule for the window), not a lock.
3. **Manual boxes contradict automation**: the owner wants swipe right with 10 s undo and Buffer posting; this sheet asks him to tick six things by hand, including setting the paid-partnership toggle in the app, and to re-read the brief. The checks the system can do itself (account and platform, file hash, brief unchanged, caption has the required mentions and disclosure) must be automatic ticks; only a failed check is shown.
4. **Caption quality**: no disclosure although the box says it must start with it, junk hashtags (#little #around #start), no tag from the brief's logo rule. Caption needs to be editable in full here.
5. **Noise**: platforms the campaign does not allow are listed as options.
6. The "drafts need pre-approval" rule of the campaign (P36) is not mentioned anywhere in this flow.
Goes to the P1 publishing session (after F1): swipe-right confirm, Buffer channel mapping, automatic checks, one primary action. Not fixed.

## P55 Intake round B1: what was fixed and what was found (Developer, 2026-11-30)
- Fixed (tests in `backend/tests/test_32_intake_b1.py`, real Joey brief in `backend/tests/data/joey_brief.md`; an opt-in test ran the real model and intake on a throwaway database): P36 items 1 to 6 (budget $2,500 / $220 / $2,280, max payout per clip $100, drafts pre-approval, approved accounts and analytics, approved footage only, full logo warning rule); P36 links (only Reference-materials links with real addresses, images/icons/menu/handles dropped, new kinds footage, example_clip, reference_file); P37 backend side (never blank, ignore vs does not apply vs delete, a ban stays a ban unless "allow anyway", all recorded with who and when); P40 cause found: `add_unclear` added a second "not stated" row when a placeholder already existed (a second paste or read); P42 (2) the old rules reader was sent no schema, so its payout answer shape changed each run: it now gets one, and the spec reader is the single source of truth for payout numbers (a disagreement is shown as a plain sentence); P42 (4) edit after creation: `POST /api/campaigns/{id}/brief-edit`; P42 (5) creator fee shows its source (`payout.fee_source`).
- Changed by owner rule: a missing essential field is a notice (`spec.notices`), never a stop. `blocking` is always empty.
- Open: (a) P42 (1) the logo given in the review form is not carried to the campaign page; the zip must be opened by the footage work (B2). (b) The web review form still shows its old Edit/Remove buttons: they must call the new actions (set, not_stated, not_applicable, ignore, delete, allow_anyway) and the campaign page needs the same controls over `brief-edit` (left to the design migration). (c) Drafts pre-approval is shown and recorded in `spec_decisions` but the swipe-right post does not wait for it yet (publishing work). (d) Other readers of model output (hooks, moments) were still not swept (P41). (e) The iPhone Shortcut and the Chrome extension were not run on real devices.

## P56 Footage fetch rebuilt (B2, 2026-11-30): what was measured and what is left
- Measured on the real Drive file (991,607,018 bytes): one ranged stream 6 MB in 9 s; four parallel ranged streams 24 MB in 36 s (same 0.7 MB/s); a later single stream reached 1.8 MB/s. Parallel connections do not help (the host limits the file), so the downloader is one ranged stream, 8 MB per request, resumable from a kept partial file (`.data/incoming/partial/`). Resume proved on the real file (12 MB kept, the next call continued from it). The full file was not downloaded again.
- Done: true Drive messages (quota = wait, private = share it, missing), waiting job with a time and one alert `footage_waiting` that closes itself, progress (MB done/total, MB/s, time left) in `/api/progress` items under `fetch`.
- Open: (1) the alert has no action button yet: it should offer "Make a copy and add the link" / "Upload the file" (needs the alerts redesign, P53); (2) Drive quota waits are fixed at 3 h x 8 tries, not read from the page; (3) example clips are stored as links only, no download (the brief forbids reposting; a small download for style reading is not built); (4) logo variants are stored with tone dark/light, but the render does not choose between them yet (primary = light version); (5) a zip with several different logos attaches the first group only and warns; (6) the clip language of auto-fetched footage comes from the brief's language, else "en", and is not asked; (7) YouTube links in a brief are queued as fetch jobs and fail with a plain message when yt-dlp is missing; (8) alert type `reference_logo` is raised for none/several logos.

## P55 Hooks at low reasoning effort write quotes (B3 bake-off, 2026-11-30, 6 Joey segments x 2 samples x 3 variants, `docs/bakeoff/hooks-3/summary.json`)
- Quote-style lines (75 percent or more of the words copied from the speech): low 7 of 12, default 4 of 12, strict campaign-aware prompt (low effort) 1 of 12. Judged off-topic: 1 / 1 / 0. Crude or unsafe for a brand (model judge): 3 / 3 / 2. Unclear at a glance: 5 / 2 / 1. Risky words (code list): 3 / 2 / 0. Mean time per chain: low 16.6 s, default 60.4 s, strict 18.2 s. n is small and the judge is an LLM; the owner's blind pick (`blind.html`) is still the arbiter.
- Done meanwhile: hook tasks back on default effort; when the campaign is real the writer and editor get the campaign block (topic, rules, headline not quote, brand-safe) at low effort.
- Open: the owner's blind pick; the judge flagged 2 to 3 of 12 lines as crude even in strict, so a hard crude-word filter in `hook_rules` may be needed.

## P56 `agents.hooks.validate` crashed on a model answer that was a plain string (found by the B3 junk-answer test)
- Fixed in B3 (`validate` and the retry loop accept only dict answers with a list of hooks).

## P57 Package stage is 4 model calls at default reasoning effort (measured B3, `docs/measure/package_speed.json`)
- caption_lab 9 to 16 s and caption_check 9 to 23 s at default; low: 4 to 7 s and 4 s. caption_check (verdict only, can only add rejections) now runs at low. caption_lab (creative) stays default until its quality at low is compared blind. The compliance rules call was not measured separately.

## P58 Funnel has no screen yet and the full Joey re-run was not done (B3)
- The funnel is in `/api/feed` (`moment_runs`) and `/api/moment-runs`; no Filtered-sheet UI shows it. A throwaway-database run of moments.find on the Joey transcript was not done; the profile choice was checked read-only on the live row: it now picks `entertainment` (7 points: type, name, brief) once migration 030 is applied (the live database does not have it yet).

## P55 The engine misses the stunts it is asked for (R2 trial, 2026-11-30)
On the Joey source 8 jet-ski stunts were labelled by hand (`tools/engine_trials/truth_joey.json`); our 6 clips touch 1, the backflip (~358 s) is in none. Audio, motion and scene-cut signals find 0 to 1 of 8 (chance 1.4); a CLIP zero-shot frame look every 2 s finds 7 of 8. Far-away stunts are also lost by the reframer (speck in 4K, crop shows empty sea). Details and numbers: `docs/research/engine-oss.md`. Not fixed.

## P49 update, 2026-11-30: owner blind pick of hooks (6 clips)
Result: default effort 3, low 1, strict (low + campaign rules) 0, none of them good 2. Decision: hooks run at the provider default effort again (`vendors.py`); the campaign hook rules text stays. Cost is slower hooks (about 60 s vs 17 s per hook). Two clips had no good line in any variant, so hook quality is still open; next step is better hook prompts or a different model, tested blind again. Sample is small (6 clips, one owner).
## P46 follow-up (F2, 2026-11-30)
Fixed in code on `claude/sad-merkle-591bb5` (not merged): item 1 (frame look finds the backflip; on Joey the kept windows now touch 3 stunts, G8 included), item 3 (sponsor cards trimmed or cropped between the bars), item 2 (logo placed clear of the subject and captions, warning shown as its own strip at 14 px text, black or white variant by backdrop; measured on the real logo and a synthetic render, not yet seen on a real Joey clip), item 4 for action clips only (centre crop). Not fixed: item 5 lower thirds and bottom disclaimers (need OCR), item 6 hooks (no owner pick recorded), item 8 render size. Not measured with the AI on: the AI rates text only and may still rank a stunt low; the note "[On screen: action ...]" is added to its input to counter that.

## P13 / P49 update, 2026-11-30: narrated-headline hooks (bake-off 4)
New default hook texts (`backend/clipping/hook_prompts.py`, wired in `vendors.py`): a third-person editor headline about the story's tension, no quoting. On 12 segments (6 Joey, 3 English, 3 Arabic): quote lines 2 to 0, 4-word copies 3 to 0, first-person lines 2 to 0; cost is about 15 s slower per hook (58 s vs 43 s). Not proven better to the owner's eye: blind page `docs/bakeoff/hooks-4/blind.html` waits for the owner's pick. Weak spots: 3 of 12 lines judged off-topic, one number (650) not checked against the full clip. Details `docs/bakeoff/hooks-4/summary.md`, rules `docs/research/hook-patterns.md`. Status: open until the owner picks.
