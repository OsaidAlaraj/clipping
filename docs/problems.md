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
