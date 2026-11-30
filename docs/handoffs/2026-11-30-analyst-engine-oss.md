# Baton: Analyst -> Lead (2026-11-30) - PARTIAL, usage limit reached

**Branch / commit:** claude/r2-engine-research-c76eea (fast-forwarded to feature/phase-e-posting df4bcaf, then my commit)
**Task in one line:** R2 engine research (reframing, action moments, sponsor cards, trim timeline, ASD note). docs/research/engine-oss.md is NOT written.
**Done:**
- GitHub API facts [verified via gh api]: ultralytics 63.8k AGPL pushed 2026-11-30; mediapipe 37.9k Apache pushed 2026-11-26; PySceneDetect 5.7k BSD pushed 2026-11-29; lighthouse 274 Apache pushed 2026-11-01; openshorts 10.1k MIT 2026-11-27; autoclip (zhouxiaoka) 18.8k MIT 2026-11-30; AI-Youtube-Shorts-Generator (now Anil-matcha) 6.6k MIT; VideoHighlighter 519 AGPL; yt-short-clipper 1.1k MIT; clippyme 77 MIT; KazKozDev/auto-vertical-reframe 28 MIT 2026-10-04; delvilo/auto-vertical-reframe now redirects to CunFeng-Walton/wide2short (0 stars); TalkNet-ASD 524 MIT last push 2023-10; Light-ASD 199 MIT 2025-03; SponsorBlock 14.2k GPL-3 (YouTube sponsor-segment database, worth a look if source is on YouTube); wavesurfer.js 10.5k BSD-3 pushed 2026-11-24; react-timeline-editor 802 MIT 2026-01-25.
- Ground truth by viewing frames (13 contact sheets): tools/engine_trials/truth_joey.json: 8 primary stunts, archive montage, boat run, sponsor and burned-text spans. Finding: of the 8 primary stunts, our 6 clips cover only G2 (214-221 s, far away); the backflip at ~358 s is in no clip.
- Source is 4K 24 fps, 517.8 s. Clips' source ranges in common.py.
**Not done / not verified:** README and source-file reads of any repo; all trials (YOLO+tracker, MediaPipe, Lighthouse, motion, PySceneDetect, CLIP frame look, sponsor detector); timeline component checks beyond API facts; ASD note.
**Environment state:** .data/trial-venv created; a torch cu128 + ultralytics + mediapipe + scenedetect pip install was started in the background and may be unfinished (log .data/r2/pip-install.log; caches under .data/r2). Repos being cloned to .data/r2/repos. All on drive L. App venv, DB and ports untouched. DB is readable read-only at 127.0.0.1:49544 (user postgres); do not use get_server with cleanup_mode stop.
**For the next role:** check the pip log, finish installs, run trials against truth_joey.json (metrics: stunts recovered of 8 at top-10 picks, empty-frame rate, subject-in-crop, sponsor frames kept, s per video minute), then write docs/research/engine-oss.md.
**Open risks:** I printed a Deepgram key from .env into this session's log by accident; consider rotating it.
**Anything NOT to redo:** the frame labelling and API facts above.
