# Baton: developer (F1 UI migration) -> release / polisher (2026-11-30)

**Branch / commit:** claude/zen-clarke-ea5489 @ e99ba3b (fast-forwarded to feature/phase-e-posting @ d906563 first; 6 commits on top). Not pushed. Backend untouched.
**Task in one line:** move the web app to Mantine 9 with the ClipMind tokens, build the page structure and screens the owner asked for, keep the Review feed smooth.

**Done (one commit per screen group; targeted vitest files plus `npx tsc --noEmit` pass, no full suite run):**
1. `f54b8b0` Foundation: `@mantine/core|hooks|notifications`, Tabler icons, postcss preset. `lib/theme.ts` (ink + lime, radius, Badge not uppercased, shades), `components/Providers.tsx` (Language -> `DirectionProvider` -> `MantineProvider`; the saved `clipping_theme` stays the colour scheme; old `data-theme` kept in sync for unmigrated CSS), fonts Instrument Sans + IBM Plex Sans Arabic, toasts drawn with Mantine `Notification` (`showToast()` API unchanged). Tests render under the same provider (`tests/rtl.tsx`, aliased in `vitest.config.mts`).
2. `f0726d9` Page structure: five places = Home, Discover (`/explore`), My campaigns (`/campaigns`, new), Videos (`/review`), Profile. **One status per campaign, never per attempt** (`lib/campaignStatus.ts`: Ready / Fetching footage / Making clips / Needs one thing from you / Ready to start / Waiting for a video / Parked / Practice, with the reason). Home = next action (says what it reviews), worst alert, campaign rows, one money line; practice never feeds the list or counters.
3. `c0e4b65` Campaign form (`BriefReview.tsx`, also the campaign page's editor): tabs Campaign / Montage / Notes (full name "Notes for the model") / Advanced; every field has the explicit states Value / Not stated / Does not apply; Ignore differs from Delete (menu, with a sentence each); a removed ban stays a ban; chips for small sets (language English first and not preselected, platforms, pay model, yes/no); clip length = preset chips 15-30, 30-45, 45-60, 60-90 + range slider; steppers for numbers; autosave with "Saved"; plain unclear sentences; reading progress with real steps (sent, reading, you check) and elapsed seconds, a retry after 90 s; Overlays (max 2, logo or text, one-tap "#ad") replace the Ad label section; junk links (icons, profiles, images) are never shown or asked for a paste. `CampaignPage.tsx` is the campaign page: plain status, no "rules: review" / "version 1", hard blocks are alerts only, every answer editable at any time through `brief-edit`.
4. `5f17f77` Settings (tabs, search over all tabs, slider + stepper for bounded numbers, chips for small sets, autosave with Saved, each row says Auto or its value and its source, Back to Auto), Alerts (grouped by campaign, repeats folded with a count, true cause sentence, one action button by what the alert is about), Profile (no Library / Queue / Review later links), Discover (title and a "Paste a brief" button).
5. `c519914` + `e99ba3b` Videos screen: the clip and accept / reject are the screen; everything else is behind the three dots (why the AI chose it, details and caption, rules check, edit, hooks, save, full screen, sound, shuffle, filtered, stop). Save is a mark (small bookmark on the clip, clip stays). Filters: To review / Accepted / Saved / Rejected, and one or several campaigns (address `?view=` and `?campaign=a,b`). Swipe right keeps the confirm bar with its 10 s undo. A rules problem shows only as an alert on the clip.
6. `2250139` Deleted: Library page, Posting queue, Publish checklist sheet, Review later page, with their tests and nav entries; `/library`, `/queue`, `/review-later` redirect to `/review?view=accepted|saved` (`next.config.mjs`). `RejectionForm` moved to its own file (no screen mounts it now, see risks).

**Smoothness gate on the real app (production build, mocked API in the browser, 40 clips, 24 real touch swipes up, Edge, 390x844 at 2x, CPU 1x and 4x; `design-trials/measure/feed-real.mjs`, raw data `design-trials/results/feed-real-{before,foundation,after}.json`):**
| | p95 ms (1x) | p99 ms (4x) | frames >50 ms per run (4x) | JS KB |
|---|---|---|---|---|
| before (commit 43ffe86) | 7.0 | 21 to 28 | 9 to 13 | 686 |
| after foundation | 7.1 | 21 to 28 | 7 to 15 | 972 |
| after the Videos screen | 7.1 | 7 to 14 | 2 to 3 | 1022 |
Passes (p95 within 10 %, no new long frames). The gate also caught a real bug: the bottom action band swallowed swipes that started in it (fixed with `pointer-events: none` on the band). Cost: +336 KB JS on the feed page (Mantine); not reduced.
**Screenshots checked by eye:** `L:\Projects\Clipping\.scratch\f1\shots` (Home, My campaigns, campaign, Alerts, Settings, Review and its menu; English and Arabic; `design-trials/measure/shots-real.mjs`). Arabic mirrors correctly; not seen on a real phone.

**Verified how / not verified:** tsc clean; every test file touched or affected run one by one and passing (Release runs the one full suite). Not run against the live backend (ports 3000 and 8787 untouched; the production build ran on 3105/3106/3107 and is stopped). Dark mode renders (tokens) but I did not look at it. Not verified: real iPhone feel, Explore/Ledger/Transcript/Add-video forms visually (they still use the old CSS).

**Decisions made and why (the owner can reverse):**
- Add is no longer a nav place: it is a button on Discover, My campaigns, Home (nav test and ia-map changed).
- Starting a campaign is the approval: the button says "Start this campaign"; Park and Reject sit behind a menu; an approved campaign stays fully editable.
- Save = a local mark (browser storage) because the API has no mark; the Saved filter also lists the server's old parked clips.
- Lime buttons use shade 3 explicitly (`color="lime.3"`), because the theme's primary shade is for ink.
- Hard-blocks and "unclear" never disable a button (Confirm is no longer blocked by missing fields).

**Files touched (areas):** `web/lib/{theme,campaignStatus,briefSpec,settingsMeta}.ts`, `web/components/{Providers,Home,Campaigns,CampaignPage,BriefReview,Add,BrandAssets,Settings,Alerts,Feed,FeedChrome,RejectionForm,Shell,ToastHost,Places,Explore}.tsx`, `web/app/{layout,campaigns,review,settings,alerts,campaign}`, `globals.css` + `ui.css`, `next.config.mjs`, tests (new: `videos`, `rtl`; many updated), `design-trials/measure/{feed-real,shots-real}.mjs`.

**For the next role, do exactly this:**
1. Release: run the one full suite; build with `NEXT_DIST_DIR`; run `node design-trials/measure/feed-real.mjs <label> <url>` again after merging the other agents' work (needs a production server on a free port; it needs no backend).
2. Polisher: Explore filter sheet, Ledger, Transcript, Add-video form, Look and the Hooks/Edit/Rejection sheets in the feed still use the old CSS and plain buttons; migrate them next and delete `globals.css`/`ui.css` rules as they go. Arabic strings for the left-over English in Explore filters and Transcript. Dark mode pass.
3. The publishing session: mount `PostPanel` (kept, untouched) in the accepted view of Videos (`DetailsDrawer` for a clip in `BrowseFeed`), and `RejectionForm` there for posted clips; the Posting queue that used both is gone.

**Gate to pass before you hand on:** the feed gate above on the merged tree (p95 <= 7.8 ms at 1x, no more than 15 frames over 50 ms per run at 4x), `npx tsc --noEmit`, the full suite once.

**Open risks and what the owner must do (numbered, exact):**
1. API gaps I built around (a tiny backend change each, not made): (a) no list of **rejected** clips, so the Rejected filter says so plainly; (b) no **Save mark** on clips (local only, per browser); (c) `brief-edit` cannot **add** a new field, so a first "Notes for the model" note works before the campaign exists but on an existing campaign only edits notes that are already there (`edit_style.guidance`); (d) no server **limit of 2 overlays** (screen only); (e) alert rows carry `entity_type` but no campaign name, so grouping uses the home campaigns; (f) `/api/home.today.posts_due` and `to_review` may count practice clips: Home uses per-campaign `clips_ready` for review but still `posts_due` for "Post N clips"; (g) the `/api/feed` filter takes one campaign, several are filtered on the screen.
2. The old `campaigns.ad_label` switch and `ad-label` endpoint still exist and the render still reads them; the screen no longer shows the switch. A "#ad" is now a text overlay. Decide whether the backend should stop reading the flag.
3. "Always blocked" list in Settings > Safety still states hard stops as the system works today; the owner rule (alert, never a stop) is not applied to the server.
4. Feed JS is +336 KB (Mantine); acceptable on the gate, worth a bundle look later.
5. `web/pnpm-workspace.yaml` (pnpm store on drive L) is untracked on purpose; do not commit it.
**Anything NOT to redo:** the design-system choice (Mantine), the gate method, the tab/chip/slider decisions above (they follow owner-notes), the deletion of Library/Queue/Checklist.

---
## Addendum after the lead's component plan (docs/design/f1-component-plan.md), same day

**Done against the plan:** merged feature/phase-e-posting (8d50597); section 0 colour rule applied in one `createTheme` (lime primary, shade 3 light / 4 dark, autoContrast, gray and dark neutrals, dark[9] ink, red/yellow/green/blue status; no custom tuples; the legacy CSS variables now point at `--mantine-color-*`, and the hard-coded hex values in the stylesheets were replaced by Mantine tokens, except colours that are user data or sit on video); fonts back to Inter + Space Grotesk + IBM Plex Sans Arabic; radii 18 / 14 / 99 / badge 8; selected Chip = dark[9] fill with a check; `docs/design/mantine-catalogue-notes.md` written (2b). Commit da9634d plus one theme tweak (ActionIcon gray).
**Gate again after the colour change (feed-real.mjs, label after2):** p95 7.0 to 7.1 ms at 1x, 4x p99 7.1 to 13.9 ms, 1 to 4 frames over 50 ms per run, JS 1022 KB. Passes.
**Screenshots (390 px, EN and AR, light and dark):** `L:\Projects\Clipping\.scratch\f1\shots2\{light,dark}-{en,ar}-{home,campaigns,campaign,alerts,settings,review,review-menu}.png`. Looked at: dark-en-home, light-en-campaign (fine). Not looked at one by one: the other 26.

**NOT built from the plan (honest list; I did the earlier owner-notes structure instead, and ran out of room):**
1. Phase 3 New project sheet (Drawer: campaign chips + video + Create, no redirect). The Add sheet is still the old two-tab flow.
2. Home as a Projects list with "n of m clips ready", step pips and a failed project floating to the top. Home shows campaign rows with one status each.
3. Recipe sheet, Filtered sheet restyle, clip modal with score ring and four lines, waiting states per project (plan phase 7). Not started; the backend has no resolver (plan section 4).
4. Explore Best 5, Explore filters in Mantine, Ledger and Transcript, Dropzone / `FileInput` for adding a file, `@mantine/charts`, `Stepper` for reading steps, `CopyButton`, `Kbd`, `Skeleton`, `Indicator` on the nav count. Old CSS is still loaded for these.
5. **Trim control with wavesurfer.js 8 + Regions: not done.** The Edit sheet still has the 0.1 s steppers. Not tried on a phone width, so no fallback decision was needed.
6. Nav is five places without a plus (Home, Discover, Campaigns, Videos, Profile); the plan's nav has a lime plus that opens New project. Conflict, see below.

**Conflicts / questions (not guessed):**
- Plan section 0 versus decision 3: I took section 0 (Mantine body colours, so the warm #F3F3EF is gone).
- Owner notes (page structure) ask for a **My campaigns** page with a status per campaign; the plan has no such page (campaigns live in Home Projects and Explore, conflict 9). I built the page; keep or drop is the lead's call.
- Owner notes say Library, Queue and the Publish checklist are deleted: done, matching plan row 8.
- Plan keeps the nav plus button; owner notes say Add is a button on Discover and My campaigns. I followed the owner notes.
