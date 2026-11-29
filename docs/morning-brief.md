# Morning brief (written 2026-11-29 night, for 2026-11-30)

## State
- App: `python run.py` (running at the time of writing) on http://localhost:3000, all merged work in `feature/phase-e-posting` (not pushed: push is blocked by the permission classifier; a full bundle backup is in `.data/backups/`).
- Engine filters loosened (see docs/problems.md): a 33-minute podcast now targets about 16 clips instead of 7. Render is still 540x960 (kept by the owner's choice, P2).
- Data: old campaigns, sources and clips deleted (backup `.data/backups/clipping-20261129-0141.dump`); kept: the practice campaign with the Max Amini source (used by the lab and the analyst), accounts, settings.
- Written and waiting for the owner: the product spec `docs/specs/spine-and-controls.md`, the UX wireframes `docs/design/wireframes.html` with strings and the "where settings live" table.

## Running overnight (they stop by themselves at the plan limit and can be resumed by a message)
- Engine lab: benchmark downloads, comedy and Arabic episodes, knob scoring, recommendation yes/no on raising the live settings.
- Analyst: measured root causes of slowness, wrong time-left indicator, transcription time, render size, burned-in source subtitles.
- Social accounts and Buffer: Buffer GraphQL adapter, public media host option (Tailscale Funnel or R2), dry-run, tests; wired only to the swipe-right confirm.

## Owner, in order (each is short)
1. Try the system on a new campaign with a video; send anything that bothers you (it is logged, not fixed).
2. Buffer: sign up at buffer.com with osaid@clipmind.app (Free plan), connect the Instagram `clipmind.official`, create the API key at publish.buffer.com/settings/api, put `BUFFER_ACCESS_TOKEN=...` in `.env`. Tailscale Funnel command: the Buffer session will write the exact one.
3. Decide: raise the live engine settings to the lab's recommendation? (about 18 clips per 30 min, RATE_TOP 30, percentile 30)
4. Decide: approve the wireframes, answer "what do you need to see in the first second on Home?", then the Developer role starts.
5. Collect clips and reels you liked into `refs/` with one line why (market evidence if you know what they earned).
6. Optional: run the blind comparison against OpusClip (the owner's step: eyes on pairs) and decide buy versus build with the numbers.
