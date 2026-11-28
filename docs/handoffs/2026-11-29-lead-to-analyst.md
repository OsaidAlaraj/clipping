# Baton: Lead -> Analyst (2026-11-29)

**Task in one line:** find the measured root causes of the slow run and the wrong indicators, and give the Product owner an options list with expected effect. Do not fix anything.
**Base:** local branch `feature/phase-e-posting`. Agent definition: `.claude/agents/analyst.md`.
**What is pending (all in docs/problems.md, with evidence so far):**
1. P1 slow run: 39 minutes for 7 clips of a 33-minute video; one worker thread. Measure per stage on a real long video, with the engine knobs now loosened (about 16 clips expected), and say what parallelism is safe on the GTX 1660 Ti (hooks and LLM calls are network bound; render and NVENC are GPU bound; transcription is network bound).
2. P4 transcription 609 s for a 33-minute video with Deepgram nova-3: split it into audio extraction, upload, Deepgram time, our post-processing; find which part is slow.
3. P3 and P3b the time-left indicator: confirm or refute the queue-wait hypothesis in `backend/clipping/job_progress.py` and `progress.py`; say what to show instead.
4. P2 render size (540x960 ultrafast in the live database): measure render time and file quality at 1080x1920 veryfast and with NVENC; give the numbers for both. The owner chose to keep the old setting for now.
5. P12 burned-in subtitles of the source stay in our clips: find out how often, how to detect them cheaply, and what Opus does about it (read-only through the owner's Chrome).
6. P14 the unrelated "Hook: 3 things nobody says..." text in the review info block: trace where the string comes from.
7. P5 hooks take about a minute per clip (three LLM calls): measure the real cost and wall time with one, two, three calls.
**Verified facts you can rely on:** stage timings of source 9284d93f are in the jobs table; adapters in use: Deepgram, Azure gpt-5-mini, ffmpeg render, music catalog.
**Gate:** every number comes from a run you did; hypotheses are labelled. **Do NOT** change settings, code or the live database.
**Hand to:** Product owner (`docs/handoffs/<date>-analyst-to-product.md`).
**Owner actions that may block you:** none.
