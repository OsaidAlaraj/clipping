# Open work (one consolidated list, 2026-11-28)

Everything below replaces the older handoff notes. Finished work is merged on `feature/phase-e-posting` (not yet pushed: the push was blocked by the permission classifier; a full backup bundle is in `.data/backups/`).

## Done and merged (do not redo)
Brief extractor (rich paste, review screen), best-shots scout engine + Story Director (adoption still open, see below), viral hook lexicon and the new producer/writer/editor hook generator, three caption looks, frontend redesign (one Add flow, IA map), Arabic caption direction fix (0/40 to 40/40 lines in spoken order), per-clip hook editor (custom hook, timing, position, live preview, tap pauses), global `hook_show_s` setting, cut quality (edge snap to silence, per-shot camera path), split-screen and reaction layouts, brand assets (logo, chroma key, end card, required/forbidden per campaign).

## Highest priority: the moment engine (session "best-shots", still open)
- Finish the ground-truth evaluation with official Shorts as labels on more episodes and niches; compare current engine, scout, the position baseline (it beat both on podcasts: explain why), and a hybrid. Adopt only a measurable winner.
- Portfolio-share rule that does not starve campaigns (26 moments gave 1 clip).
- Learn from the owner's accept/reject swipes when there is enough data.
- Owner input: free YouTube Data API key into `.env`; heatmaps read read-only through the owner's Chrome. Never cookies.txt.

## Next: blind comparison against OpusClip
Test video: Max Amini stand-up (YouTube 6Oy2wy4aGHk), already uploaded to Opus by the owner. Opus settings: clip length 0-1m, no prompt, captions on, auto hook on, speech cleanup on, auto zoom on, everything else off. Our side: same video by link, practice campaign without logo, #ad label off, music off, compare the top 5 clips of each. Blind pairs, owner judges; objective numbers (face in crop, words cut off, hook anchored in the clip). Delete the downloaded copy afterwards. Plan: `docs/friday-sessions.md` and `docs/opus-comparison` notes in memory.

## Instagram and other platforms
- Route chosen: Buffer with a fresh account (Meta's new apps only allow Facebook Login for Business). Steps for the owner are in `docs/social-accounts-plan.md` on branch `docs/instagram-meta-setup`. Owner: sign up at buffer.com with the clipmind mailbox, enter the code. Then build the Buffer publish path (adapter exists), still only after the owner's swipe confirm.
- The Meta app `ClipMind Poster` (id 1513755197340474) and the Business portfolio exist; the Instagram Login backend on `claude/instagram-posting-dcb8d3` was written for the old Instagram Login and is probably obsolete.
- New account: warm up 3 to 5 days before the first post; add profile photo and phone number (owner).
- YouTube and TikTok developer apps: steps in `docs/social-accounts-plan.md`.

## Automation gaps (after the engine)
Auto-fetch footage from brief links (allowed list only; Instagram links stay manual), lighter review (fewer, ready clips), "submitted to the marketplace" button with the 30-minute timer, Discord campaign inbox, pull views and payouts and learn from them, phone notifications, Arabic strings for Settings and Explore filters, real-phone test, clip editor tried in a real browser.

## Owner actions
First real campaign test on the current build; read the Arabic hook rows in `docs/bakeoff/hooks-2/test.json`; push to GitHub (`git push origin feature/phase-e-posting`) and to main (protected); free space on drive C (`docs/disk-c-audit.md`, `.data/cleanup-c.ps1 -Run` as Admin); accounts 2FA; logo file for a real brand-asset test.
