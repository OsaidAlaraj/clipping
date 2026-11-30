# Run observations: Joey campaign, 2026-11-30 (watching the live pipeline; notes only, nothing fixed)

Each step: what was measured, and rooms for enhancement. Timings are filled as the run moves.

## 1. Reading the campaign
- Measured: reading took about 28 to 40 s per model call (brief reader and rules agent are two separate calls); a failed call showed "0 items".
- Rooms: run the two readers in parallel (they are independent); one reader instead of two; real progress steps; keep a cached read per page so Retry is instant; show cost.

## 2. Fetching the footage (Drive, 946 MB)
- Measured: 34 MB in 48 s, 52 MB at 70 s, about 0.7 MB/s, so about 22 min for 946 MB. The two earlier tries failed on Drive's "Quota exceeded" page and the message blamed sharing (P44).
- Rooms: ranged downloads in parallel (Drive answers Range requests with the video) could be several times faster; resume after a drop; progress as "52 of 946 MB, about N min"; start the next steps while downloading is impossible, but transcription could start on the audio track alone if the container allows; correct the error text; keep the partial file for Retry; verify size and hash.

- Result: download finished about 03:32 after starting 03:10:52, so about 21 min for 946 MB (0.73 MB/s average). Then the download folder was emptied and the transcribe job started at once (the file moved into storage).

## 3. Listening (transcribe), signals
- The video is 517.8 s (8.6 min), not 33 min. The transcribe job row was created at 03:10:53 (at the start of the download) and finished 03:32:31: its row says 1275 s, but the real work was about 20 s (seen running 03:32:10, done 03:32:31) = about 26x real time (the 33-min run was 217 s = 9x; Opus upload helps, and this audio is shorter). Signals 23 s.
- Room: job rows hide the real work time behind waiting (created long before it starts). Store started_at on a job so timing and the time-left estimate use real work time, not queue wait (P3b).

## 4. Moments, 5. Clips, 6. Ready
- To fill as they run.

## Result and the owner's verdict (Joey, 8.6 min video, 5 clips)
- After the download: transcribe 20 s, signals 23 s, moments 76 s (0.025 USD), hooks 5 in about 2 min (0.018 USD), render 87 s per clip (5 in about 6.5 min), compliance, package about 2 min per clip. About 13 min from the end of download to 5 ready clips. Cost about 0.09 USD.
- Verdict: logo location bad; trims nice (can be better); captions good; tracking and framing need enhancement. See owner-notes.
- Rooms: package stage looks slow for what it does (about 2 min per clip, an LLM stage); render could overlap with hooks of the next clip (one worker today); tracking quality is the visible weakness (jet ski action, a subject that is not a face).
