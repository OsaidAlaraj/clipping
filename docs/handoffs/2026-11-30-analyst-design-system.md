# Baton: Analyst -> UX + Developer (F1) (2026-11-30)

**Branch / commit:** claude/r1-design-research-48d7b2 (merged feature/phase-e-posting)
**Task in one line:** R1 pick an open-source design system, trial it, write brand tokens and the F1 migration plan.
**Done (evidence):** `docs/research/design-system.md` (14 libraries with API facts, weighted matrix, trial numbers, decision, migration plan); `docs/design/brand-tokens.md`; `design-trials/shadcn` and `design-trials/mantine` (Next 16.4.6 production builds, review screen + feed in en/ar), `design-trials/measure/run.mjs`, results and screenshots in `design-trials/results/`.
**Decision:** Mantine 9 (9.00) over shadcn/ui Base UI (8.50). Feed smoothness tied: p95 8.3 ms at 1x, 15.2 to 15.7 ms at 4x CPU for both; 24/24 swipes moved a card; JS 651 KB shadcn vs 671 KB Mantine. Veto did not fire.
**Verified how / not verified:** verified: GitHub API + npm + docs for facts, production builds, touch-swipe frame times in Edge. Not verified: real phone, dark mode render, estimates for the 7 other libraries (tagged unverified), HeroUI and Ant RTL.
**Decisions the owner can reverse:** winner Mantine; brand: keep black + lime, swap cream bg for cool paper, replace Inter/Space Grotesk with Instrument Sans (Latin) + IBM Plex Sans Arabic.
**Files touched:** docs/research, docs/design/brand-tokens.md, docs/handoffs, design-trials/ only. web/ untouched; ports 3000/8787 untouched; trial servers on 3101/3102 stopped.
**For the next role, do exactly this:** follow section 6 of docs/research/design-system.md (foundation, shell, home, campaign forms, explore/settings, Review feed last with the run.mjs gate, delete Library and Queue). UX: show the owner both trial screens (`design-trials/results/*.png`) if he wants to override the pick.
**Gate to pass before you hand on:** feed gate on the real app: same run.mjs, no worse than the trial numbers.
**Open risks / owner must do:** 1) Optionally look at the four screenshots in design-trials/results and confirm Mantine. 2) Confirm the font and cream-to-cool-paper change. 3) Test the feed on his phone after F1 step 5.
**Anything NOT to redo:** the facts table and the matrix; the trial apps (rerun with `pnpm exec next start -p 3101/3102` then `node design-trials/measure/run.mjs`; install with pnpm, caches go to L:).
