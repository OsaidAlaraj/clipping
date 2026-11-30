# F1 component plan: wireframes x brand tokens x Mantine 9 (lead, 2026-11-30)

Sources read in full: `docs/design/wireframes.html` (7 sections), `docs/specs/spine-and-controls.md`, `docs/ia-map.md` (A to D), `docs/design/current-screens.md`, `docs/handoffs/2026-11-29-ux-to-developer.md`, `docs/design/brand-tokens.md`, `docs/research/design-system.md`, `docs/owner-notes.md`, `docs/problems.md` (P36 to P55).

Rule of the merge: **wireframes decide structure, flow and words; Mantine 9 supplies the parts; brand tokens decide colour tokens, states, motion and RTL rules.** Where wireframes and brand tokens disagree on a look detail, section 1 says which wins. Do not re-decide; list anything not covered in your baton.

## 0. Colour rule (owner, 2026-11-30: overrides every hex value elsewhere in this plan and in brand-tokens.md)
Use **only Mantine 9's built-in palettes and defaults**, no custom 10-shade tuples, no hand-picked hex. Values verified from `@mantine/core` 9.8.3 `default-colors.mjs`.
| Role | Mantine token | Value |
|---|---|---|
| Accent and primary buttons | `primaryColor: "lime"`, `primaryShade: { light: 3, dark: 4 }`, `autoContrast: true` (dark text on lime) | lime[3] `#c0eb75`, lime[4] `#a9e34b` (closest built-in to the drawn `#CCF24A`) |
| Page background | Mantine default: light `gray[0]` `#f8f9fa`, dark `dark[7]` `#242424` | cards stay white (`Paper`/`Card` default) in light, `dark[6]` in dark |
| Text | Mantine default: light `gray[9]` `#212529`, dark `dark[0]` `#C9C9C9`; secondary = `dimmed` | |
| "Ink" surfaces (hero card, nav pill, selected chip) | `dark[9]` `#141414` with white text | |
| Borders | default (`gray[3]` `#dee2e6`, dark `dark[4]`) | |
| Status | `red` (filled shade 8, light fill [0]/[1]), `yellow`, `green`, `blue` | used only for badges and alerts, `variant="light"` |
Keep from the wireframes: lime is the only accent; one lime primary button per screen; pill radius for buttons and chips; no lime text on white. Where a row below names a hex, use the token above instead. Set the theme once in `createTheme`; every component reads it.

## 1. Conflicts between the sources, decided

| # | Detail | Wireframes | Brand tokens | Decision (why) |
|---|---|---|---|---|
| 1 | Primary button | lime fill, ink text, pill | ink fill, lime focus ring | **Lime fill, ink text, pill (radius 99), height 44, one per screen.** The app and every earlier owner note say "single lime primary action"; ink on lime is 15:1. Ink fill only for the on-ink hero card's secondary. Destructive = red, never lime. |
| 2 | Selected chip | ink fill, white text | ink border + lime check | **Ink fill, white text, plus a check icon.** Clearer at a glance and already drawn. Chips wrap, never scroll sideways. |
| 3 | Page background | warm `#F3F3EF` | cool `#F5F6F4` | **Keep `#F3F3EF` light and the token's `#0B0D10` dark.** The owner liked the drawn screens; no reason to drift. Put it in one CSS variable so the cool paper is a one-line switch. |
| 4 | Fonts | Space Grotesk (headings, numbers), Inter, IBM Plex Sans Arabic | Instrument Sans (not rendered in any trial) | **Keep Space Grotesk + Inter + IBM Plex Sans Arabic** (already loaded, already drawn, Arabic verified). Instrument Sans is an untested experiment: not now. |
| 5 | Radius | cards 18, pills 99 | md 12 default, lg 18 | **Cards and sheets 18, inputs 14, buttons and chips 99, badges 8.** Matches the drawings. |
| 6 | Status words | Queued, Making, Review, Posted, Check, Fix | plain words, tokens per status | **Wireframe words** (one word per state, section 6 of wireframes) with token colours: Queued grey, Making info blue, Review lime-fill, Posted ok green, Check warn, Fix danger. `tt: none` on every Badge. |
| 7 | Bottom nav | floating ink pill, lime plus, count badge on Videos | not covered | **Wireframe pill, custom component** (Mantine has no bottom bar), built from `UnstyledButton` + `Indicator` for the count. Plus opens the New project sheet from any screen. |
| 8 | Accepted/Library/Queue/Publish sheet | `ia-map` keeps Library, Queue under You | R1 plan deletes them | **Owner wins: delete Library, Queue and the Publish checklist sheet; accepted clips are a state on the Review screen** (P48, P50, P51, P52). Keep redirects. |
| 9 | Campaign page | reachable only by filter-chip long press and Explore | not covered | **Also reachable by tapping the campaign name on a project page and from the three-dots on a project row.** Long press is not discoverable; the route stays. |
| 10 | Home first second | "what to do now" top card | not covered | **As drawn: "N clips wait for you" card first, money as one thin line only when it has a real number** (owner delegated: reels are the main feature). |
| 11 | 4th score line | Fit (Trend only with real data) | not covered | **Fit, as drawn.** |
| 12 | Dark mode | not drawn | tokens given | **Build both from the tokens; `defaultColorScheme` follows the saved theme so there is no flash.** Check every screen once in dark. |
| 13 | Review feed | keep feel, chip row cut to 3, Mute/Shuffle/Stop under ⓘ | not covered | **As drawn, and the feed stays on its own scroll-snap markup (do not wrap cards in heavy Mantine parts).** Only overlay bits (badge, menu, chips, buttons) use Mantine. Gate: `design-trials/measure/run.mjs` against the real app. |

## 2. Component map (what each drawn thing becomes)

| Drawn component | Mantine parts | Notes |
|---|---|---|
| Theme, tokens | `MantineProvider`, `DirectionProvider`, `createTheme`, CSS variables | one theme object; fonts through `next/font`; RTL flips notifications and directional icons |
| Toasts | `@mantine/notifications` | replaces `ToastHost.tsx`; one place; undo bar for swipe-right stays a custom component (10 s) |
| Bottom nav + top head | custom + `Indicator`, `ActionIcon` | `PageHead` + `useBack` per ia-map |
| New project sheet (section 1) | `Drawer` (bottom, radius 18) on phone, `Modal` on desktop; `Chip.Group` (campaigns), `SegmentedControl` (Paste brief / Link / Screenshot), `TextInput`, `Textarea`, `Button` | Create stays grey until campaign + video set; shows cost line "Clips show up one by one"; no redirect, new row appears on Home; Practice is a small chip |
| Home (section 2) | `Paper` ink hero, `Alert` (one blocked row), `Chip.Group` filter, `Card` project rows, `Badge`, step pips (custom 4-segment `Progress`) | projects list = existing videos + counts ("3 of 7 clips ready") |
| Empty states | `Stack`, `Button` | two doors only: start a project, see the best campaigns |
| Explore (section 3) | `Card`, `Badge`, `Chip.Group` (2 questions, multiple), `Drawer` for More, `SegmentedControl`, `Switch` | Best 5 only when the net-pay-per-hour number exists (see section 4) |
| Recipe sheet (section 4) | `Drawer`, `Switch` (Auto master), per row `SegmentedControl` (Auto/On/Off), `Slider` + `NumberInput` (values), `Badge` (auto / you set / campaign rule + `IconLock`), `Button` variant subtle (Reset to Auto) | rows read-only when Auto is on but still show value, reason, source |
| Filtered clips | `Drawer`, list rows, `Button` (Bring back), lock icon for hard rules | one-line reason per clip, "Loosen the cut-off" shortcut |
| Clip modal (section 5) | `Modal` (phone: full-height `Drawer`), `RingProgress` (score), `Progress` (4 lines), `Collapse` (Rules OK), `Button` + `Menu` (three dots) | primary = Approve; if a rule fails the button reads "Fix first" |
| Waiting states (section 6) | `Progress`, `Badge`, `Alert`, `Button` Retry | counted facts only; no time-left; failed project floats to the top, red, fix inside the row |
| Settings (section 7 + owner notes) | `Slider`, `NumberInput`, `Switch`, `SegmentedControl`, `Select`, `Tabs`, autosave with a small "Saved" text | right input per need; a page and a list; no Save button per row |
| Campaign brief review (P36, P37) | `Tabs` (payout, platforms, captions and logo, rules and bans, links), `Chip.Group` Found / Ignore / Does not apply, `Alert`, `Progress` steps, `Switch` | `BrandAssets.tsx` logo panel is the model the owner liked: keep its structure |
| Alerts (P53) | `Alert` rows with title, one sentence, one action | hard blocks are alerts, never a stop screen |
| Trim control (clip editor, replaces the Start / Length fields) | **wavesurfer.js 8 + Regions plugin** (BSD-3, `docs/research/engine-oss.md` section 1: drag, resize, `minLength`, `maxLength`, `media` option takes the `<video>`); fallback if it fails the phone test: Mantine `RangeSlider` | ready-made, owner rule: use a ready one or remove the controls; keep min/max length from the campaign rule (locked rows) |
| Review card and feed | existing scroll-snap, `Badge` (score), `Menu` (three dots), `Chip`, `Button` | one video playing at a time (IntersectionObserver); card = clip + accept/reject, the rest behind the three dots |

## 2b. Study first, then use the full collection (owner, 2026-11-30)
Before phase 1, spend a read-only pass on the Mantine 9 component catalogue (`mantine.dev` docs and the installed `@mantine/*` packages) and write `docs/design/mantine-catalogue-notes.md`: for each screen in section 2, which Mantine component fits best and why, including ones not named in the table. Prefer a ready Mantine component over any hand-built one; hand-build only where the notes say nothing fits. Starting list to check (verify each exists and fits before using): `Dropzone` (file add), `TagsInput` and `Pill` (include/avoid terms, hashtags), `Stepper` and `Timeline` (brief reading steps, project waiting states), `RingProgress` and `SemiCircleProgress` (score), `Progress` sections, `@mantine/charts` (earnings), `NumberInput`, `Slider`, `RangeSlider`, `SegmentedControl`, `Chip`, `Switch`, `Accordion`, `Tabs`, `NavLink`, `Menu`, `HoverCard` and `Tooltip` (why lines), `Indicator`, `Skeleton` and `LoadingOverlay` (loading, never spinners alone), `Spoiler`, `ScrollArea`, `Transition` and `Collapse`, `CopyButton`, `Kbd`, `Highlight`, `Table` (desktop Explore table), `AppShell` (desktop shell), `Notifications`, and the `@mantine/hooks` set (`useLongPress`, `useInViewport`, `useDebouncedValue`, `useHotkeys`, `useMediaQuery`, `useDisclosure`, `useLocalStorage`). Each screen should end up on the same component for the same job (one capability, one component).

## 3. Build order (each phase ends green and committed on your own branch)

0. **Prep gate (read-only):** merge `feature/phase-e-posting`; install Mantine packages; confirm `npm run build` works before any change. Render the old New project and the old Review card once as "before" screenshots (390 px, EN and AR).
1. **Foundation:** providers, theme (section 1 decisions), fonts, notifications, `ui.tsx` primitives re-implemented on Mantine; old CSS stays until each screen moves.
2. **Shell, nav, head, back:** wireframe nav; `useBack`; routes and redirects from `ia-map` C1.
3. **New project sheet** (replaces Add tabs and `/more/add`), reusing the existing add-campaign and add-video code paths.
4. **Home** with Projects list and waiting states.
5. **Campaign pages and the brief review form** (P36, P37, P42): re-edit anything later, nothing final.
6. **Explore, Settings, Alerts, You (Profile), Ledger.**
7. **Recipe sheet, Filtered sheet, clip modal:** UI done against a typed contract (`value`, `reason`, `source` per decision; section 4 says what must exist in the backend). Do not invent data: where the backend has no value yet, the row shows "Auto" with the reason the backend gives today, or is hidden behind a feature flag that is off.
8. **Review feed and card last**, with the smoothness gate (p95 within 10 percent of the trial, no new frames over 50 ms per swipe). Accepted clips as a Review state. Delete Library, Queue, Publish checklist, their routes, tests and nav entries; keep redirects.
9. **Remove old CSS** screen by screen; delete when unused.

## 4. What the drawn screens need from the backend (not part of F1; propose, do not fake)
- Recipe resolver (value + reason + source for every automatic decision, levels campaign > clip > project > account > system). **Missing today.** Until it exists the Recipe sheet shows only what `content_profiles` and the settings table already return, with honest "why" text, and the rest stays behind the flag.
- Net pay per hour for Explore Best 5 (formula in the product spec). If the number cannot be computed from stored data, the card shows no per-hour figure and the screen keeps today's ranking (never a zero with "low confidence").
- Score lines (Hook, Flow, Value, Fit): only from stored fields (why-this-moment, rules check). No invented text.
- `GET` of "n of m clips ready" per project: the progress counts exist from B3/B2; use them.
Recommendation to the owner: a short backend session ("controls resolver") after F1 phase 3, so phase 7 has real data.

## 5. Acceptance (how the lead checks F1, per phase)
1. `npx tsc --noEmit` clean; vitest green; production build passes.
2. Screenshots at 390 px, English and Arabic (RTL), light and dark, for every screen touched; attach to the baton. Arabic: sliders fill the right way, chips wrap, back arrow and swipe direction mirror.
3. One primary lime button per screen; no lime text on white; touch targets at least 44 px; no word from the code ("rules: review", "version 1") on any screen.
4. No `window.location` moves inside the app; every close/back returns where the user came from.
5. Strings from `docs/design/strings.md` (EN + AR) used as written; missing ones added in both languages.
6. Review feed: gate numbers in the baton; side-by-side before/after screenshot shows the feel unchanged except the three-chip row and the new ⓘ.
7. Swipe right still shows the confirm bar with the 10 s undo; nothing posts before it.
8. Baton lists: what was done, what was not verified (real iPhone, dark mode if skipped), conflicts found, files deleted.

## 6. Not for F1
No engine, posting or Buffer changes; no new hosting or push; do not touch `backend/` except the types the UI needs; do not redesign anything the wireframes did not draw without writing the question in the baton.
