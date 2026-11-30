# Design system research (R1), 2026-11-30

**Decision: Mantine 9. Runner-up: shadcn/ui on Base UI.** The reels veto did not separate them (measured tie), so the weighted score decides: Mantine 9.00, shadcn 8.50.

## 1. Candidates (facts from GitHub API, npm and docs, 2026-11-30)
Sources: web search, GitHub search by stars with recent push (topic design-system + react), awesome-list style names, library docs and npm registry.

| Library | Stars | Licence | Last push | npm latest | React 19 / Next 16 | Styling | RTL | Tag |
|---|---|---|---|---|---|---|---|---|
| shadcn/ui | 129,464 | MIT | 2026-11-27 | shadcn 4.23.1 | yes, built and ran on Next 16.4.6 | Tailwind 4, source copied in | first-class, `init --rtl` converts to logical classes | [verified] API, npm, trial |
| Base UI (under shadcn) | 11,526 | MIT | 2026-11-30 | 1.9.0 | yes | headless | DirectionProvider | [verified] |
| Radix primitives | 19,663 | MIT | 2026-10-14 | 1.8.1 | yes | headless | no first-party RTL doc checked | stats [verified], RTL [unverified] |
| Mantine | 32,041 | MIT | 2026-11-28 | 9.8.3 (React ^19.2) | yes, built and ran on Next 16.4.6 | CSS modules + CSS variables, no runtime CSS-in-JS | "all components out of the box" (docs), DirectionProvider | [verified] API, npm, docs, trial |
| HeroUI | 31,338 | Apache-2.0 | 2026-11-29 | 3.2.8 (Tailwind >=4, react-aria) | React >=19 | Tailwind | via react-aria i18n | stats [verified], RTL [unverified] (docs page 404) |
| Ant Design | 100,424 | MIT | 2026-11-30 | 6.7.2, 49 MB unpacked | React >=18 | CSS-in-JS | ConfigProvider direction | stats [verified], RTL [unverified] |
| Chakra UI | 40,761 | MIT | 2026-11-30 | 3.38.0 | React >=18 | Emotion | `[dir=rtl]` rules seen in docs CSS | [verified] stats, RTL partly |
| MUI | 99,424 | MIT | 2026-11-29 | 9.6.0 | yes | Emotion | documented guide, needs stylis plugin | [verified] |
| Radix Themes | 8,890 | MIT | 2026-04-11 | 3.3.0 | yes | CSS | not checked | [verified] stats; stale 7 months |
| React Aria Components | 16,082 | Apache-2.0 | 2026-11-29 | 1.22.1 | yes | unstyled | strongest (I18nProvider, RTL keyboard) | [verified] docs |
| Ark UI | 5,490 | MIT | 2026-11-30 | 5.40.1 | yes | headless | not checked | [verified] stats |
| Park UI | 2,386 | MIT | 2026-04-10 | preset 0.43.1 (2024-11) | - | Panda | - | dropped: stale |
| Polaris | 6,142 | archived | 2026-09-11 | 13.9.5 | React 18 only | - | - | dropped: archived |
| Primer | 3,943 | MIT | 2026-11-29 | 38.47 | yes | CSS | weak | [verified] stats; GitHub-look |
Seen, not examined: daisyUI 43,049, Semi 10,505, Carbon 9,661, Arco 5,778, Gestalt 4,389, Reshaped 2,256, Cloudscape 2,693.

## 2. Scored matrix (0 to 10; weights from the brief)
Only the first two rows were built and measured; other rows are [unverified] estimates from the facts above (runtime CSS-in-JS and size count against smoothness; no styles counts against coverage and migration).

| Library | RTL 25 | Smooth 25 | Coverage 20 | Brand 15 | Maint+licence 10 | Migration 5 | **Total /10** |
|---|---|---|---|---|---|---|---|
| **Mantine 9** [verified by trial] | 9 | 9 | 10 | 8 | 9 | 8 | **9.00** |
| shadcn/ui Base UI [verified by trial] | 8 | 9 | 8 | 10 | 9 | 5 | **8.50** |
| React Aria Components [unverified] | 10 | 8 | 6 | 10 | 9 | 3 | 8.25 |
| HeroUI 3 [unverified] | 7 | 8 | 8 | 8 | 8 | 5 | 7.60 |
| Ant Design 6 [unverified] | 9 | 6 | 10 | 5 | 9 | 4 | 7.60 |
| MUI 9 [unverified] | 8 | 6 | 9 | 6 | 9 | 4 | 7.30 |
| Ark UI [unverified] | 6 | 8 | 7 | 9 | 8 | 3 | 7.20 |
| Chakra 3 [unverified] | 7 | 6 | 8 | 8 | 8 | 5 | 7.10 |
| Radix Themes [unverified] | 6 | 8 | 6 | 7 | 6 | 6 | 6.65 |

Score reasons for the two trialled:
- Mantine: RTL slider fill, chip groups, drawer, menu all mirrored correctly in the Arabic trial screenshot; has Chip, Stepper, NumberInput, Progress, Drawer, Menu, Notifications, Tabs, Switch, Slider out of the box (coverage 10); look is opinionated but themeable by one theme object and CSS variables (brand 8); plain CSS and CSS variables, no Tailwind needed, so our hand CSS can be removed screen by screen (migration 8).
- shadcn: RTL is good (logical classes) but in the Arabic trial the **Slider fill ran the wrong way** and the chip row (ToggleGroup) overflowed instead of wrapping: both need hand fixes; no chip, stepper or step-progress component (we compose them); we own every source file, so brand control is total; adopting Tailwind means rewriting all of web/ CSS (migration 5).

## 3. Trials (own screens, production builds, Next 16.4.6, React 19.3.1)
Folders: `design-trials/shadcn` (port 3101), `design-trials/mantine` (3102), `design-trials/measure/run.mjs`, results in `design-trials/results/`. Routes `/<en|ar>` = campaign review screen (P36 fields in 5 tabs: payout, platforms/content incl. drafts pre-approval, captions and logo panel, rules and bans with Found/Ignore/Does not apply chips, links with fetch state; alert, progress with steps, switches, slider + stepper, autosave field with Saved note, toast, sheet, three-dots menu, empty state) and `/<en|ar>/feed` = Review card feed.
Feed test (identical for both): 40 full-height video cards (the same real 540x960 clip), CSS scroll-snap, one video plays at a time (IntersectionObserver), each card carries a badge, three-dots menu, chips, progress and three buttons from the library. Method: Edge (Chromium) through playwright-core, phone viewport 390x844 at 2x, real touch swipes via CDP (24 swipes, each moved one card, all runs verified: 24 cards scrolled), requestAnimationFrame delta recorder, 3 runs English, 1 Arabic, at CPU 1x and 4x throttle. [verified: numbers below]

| Case | p50 ms | p95 ms | p99 ms | frames >50 ms (per run) | JS decoded KB |
|---|---|---|---|---|---|
| shadcn en 1x | 8 | 8.3 | 8.7 | 1, 0, 1 | 651 |
| Mantine en 1x | 8 | 8.3 | 8.6 to 8.7 | 3, 1, 0 | 671 |
| shadcn ar 1x | 8 | 8.3 | 8.6 | 2 | 651 |
| Mantine ar 1x | 8 | 8.3 | 8.6 | 0 | 671 |
| shadcn en 4x CPU | 8 | 15.2 to 15.5 | 16.3 to 16.4 | 0, 0, 2 | 651 |
| Mantine en 4x CPU | 8 | 15.2 to 15.6 | 16.2 to 16.4 | 1, 0, 0 | 671 |
| shadcn ar 4x | 8 | 15.7 | 16.4 | 0 | 651 |
| Mantine ar 4x | 8 | 15.6 | 16.4 | 2 | 671 |
Reading: the test display runs at 120 Hz (8 ms frames); at 4x CPU slowdown p99 stays at about one 60 Hz frame (16 ms) for both. The rare 400 ms+ gaps (0 to 3 per run) show in both and look like video start-up, not the library. **The two are statistically the same; neither makes the feed worse, so the veto does not fire.** The real feed is smooth because of scroll-snap plus pausing off-screen video, not because of the library; F1 must keep that pattern. Raw data: `design-trials/results/smoothness.json`.

## 4. Decision
Mantine 9. Why: highest coverage of what we listed (chips, stepper, number input, step progress, drawer, notifications are ready, so less code to own), RTL works with no hand fixes in the trial, plain CSS variables fit our existing token approach, no Tailwind rewrite, MIT, pushed 2 days ago, same feed smoothness as the alternative.
Runner-up shadcn/ui: choose it if the owner wants a fully custom look with every source file owned; cost is Tailwind adoption and building chips/stepper/steps ourselves.

## 5. Unknown (not verified)
- Real phone (iPhone Safari) feel: tested only on desktop Edge with touch emulation and CPU throttle.
- Dark mode in the trials was not rendered (Mantine and shadcn both support it by tokens).
- Estimates for the other libraries are not trialled; React Aria Components scored well and could be mixed in later for any single missing widget.
- The 400 ms+ start-up gaps: cause assumed to be video start, not isolated.
- Mantine's Badge uppercases Latin text by default (seen in trial); set `tt: none` in the theme.

## 6. Migration plan for the F1 developer
Rule: do not start by touching the Review feed; build the foundation, migrate low-risk screens, then the feed **with the run.mjs gate** (copy the same test against the real app on a production build: p95 must stay within 10 percent of the trial numbers, no new >50 ms frames per swipe).
1. Foundation: add `@mantine/core`, `@mantine/hooks`, `@mantine/notifications`, `postcss-preset-mantine`; one `MantineProvider` + `DirectionProvider` in `web/app/layout.tsx` driven by the language setting; theme from `docs/design/brand-tokens.md`; fonts via next/font (Latin + Arabic); keep old CSS loaded until each screen is done.
2. Shell and navigation (`Shell.tsx`), toast host (replace `ToastHost.tsx` with Mantine notifications).
3. Home (P54), then Campaign pages and the brief review form (P36, P37: tabs, chips, Found/Ignore/Does not apply, autosave with "Saved"), with `BrandAssets.tsx` logo panel as the model the owner liked.
4. Explore, Settings (sliders, steppers, switches, auto-save instead of a Save button per row; P37 and settings note), Alerts (P53), Ledger, Profile.
5. Review feed and card (P47, P48) last, with the smoothness gate above. Accepted clips are shown on this same Review screen (a filter/state), not a separate page.
6. Delete: `web/app/library` and `components/Library.tsx` (P50), `web/app/queue` and `components/Queue.tsx` (P51, P52), the Publish checklist sheet, their nav entries and tests; keep redirects from the old addresses to Review in `next.config.mjs`. Check `review-later` against P48 before keeping it.
7. Remove old CSS (`globals.css`, `ui.css`) per screen as it migrates; delete when no screen uses it.
Pitfalls: Mantine 9 needs React 19.2+ (web/ has 19.3.1, ok); all Mantine components are client components, so keep pages as server shells with client leaves; set `defaultColorScheme` to match the saved theme to avoid a flash; RTL notifications position must flip.
