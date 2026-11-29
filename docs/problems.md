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
- Status: open, design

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
- Wanted: a master option "Auto" (the system chooses everything, all manual controls disabled), and below it a control for each automatic decision: audio/music, hook, zoom, tightening, captions, layout, camera, clip length, number of clips, minimum score, caps, brand assets, and every filter that hides clips. Each control: Auto / On / Off (or a value). The screen shows the effective value and why ("music: off, speech-heavy clip"). Filtered clips are listed with a one-line reason and can be brought back. Same idea at clip level in the clip editor. This replaces P11's open question with a concrete direction; where each level lives is still to be designed. open, design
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
- Live database, `content_profiles` (backup of the old values in `.data/backups/content_profiles-20261129.json`): podcast clips 6 -> 15, max 12 -> 30, min 3 -> 5, min length 30 -> 20 s; stream, lifestyle, sports, film and tv: clips 5 -> 10, max 10 -> 20 (film and tv 16), min 3 -> 4, min length 20 or 15 -> 15 or 12; music and promo: clips 4 -> 8, max 8 -> 16, min 2 -> 3, min length 15 -> 12. These were edited by hand in the live database; the seed migration `012_moments.sql` still has the old values, so a rebuilt database goes back to them until this is made a migration or a control (P19).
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

## Buffer posting build, 2026-11-29 (recorded, not fixed)
### P28. Buffer GraphQL field names are from the docs, not yet run live
`needsApproval` (listed non-null in the schema but absent from Buffer's examples), the TikTok metadata block (`isAiGenerated` only), the YouTube `categoryId` "22", and the Instagram `shouldShareToFeed` are unverified. The first dry run checks channels and token only; the first real post is the real test. Buffer's own error text is shown to the owner when a field is rejected.
### P29. The old `BufferScheduler` (stage `scheduler`, legacy REST) is still in `vendors.py`
It targets `api.bufferapp.com/1`, retired 2027-02-01. The new route does not use it (it is a `publishing` adapter). Delete or keep it as the manual-scheduling fallback: owner's call.
### P30. Buffer Free shows 1 or 5 API keys in its own pages
Buffer's rate-limit page and pricing page disagree. One key is all this needs.
### P31. R2 clips stay in the bucket until a lifecycle rule removes them
Only the Funnel host expires links by itself. The R2 path deletes the file once Buffer reports the post sent, but a worker restart forgets which file belongs to which post; the 1-day lifecycle rule is the backstop.
