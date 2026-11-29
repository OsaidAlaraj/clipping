# Baton: UX designer -> Developer (2026-11-29)

**Branch / commit:** `claude/pensive-diffie-fcf9a9` (based on `feature/phase-e-posting`)
**Task in one line:** build the spine screens and the controls model as drawn in `docs/design/wireframes.html`. **WAIT for the owner's approval of the wireframes before building anything.**
**Done (evidence):** audit of the current screens with 6 screenshots (`docs/design/current-screens.md`, `docs/design/current/`); 7-section bilingual wireframe page (open in a browser; the top-right button switches English/Arabic and RTL); 266 strings in `docs/design/strings.md`; `docs/ia-map.md` section D.
**Verified how / not verified:** headless render of the top of the page (English) looks right; the design hook reported no contrast issues after two fixes. Arabic strings and RTL layout not visually checked; Arabic is my draft (Polisher to pass). Net pay per hour, earnings and scores on the wireframes are illustrative, not real data.
**Decisions made and why (the owner can reverse):**
- Nouns: Campaign, Project, Recipe, Look, Clip. Resolution order: campaign rule (lock) > clip > project Recipe > account Recipe > system Auto. Every automatic decision returns value + reason + source.
- New project is one sheet; creating a campaign happens inline; no redirect.
- Home = top card + Projects list; stories, second "Needs you", "Your videos", Net pay card removed.
- Explore default = Best 5 by net pay per hour; the rest behind "More".
- Score lines: Hook, Flow, Value, Fit (Trend only with real data).
**Files touched (areas):** docs only.
**For the next role, do exactly this (after approval):**
1. Backend contract: value/reason/source per automatic decision (music, tightening, zoom have no switch today, P11; clips/length/cut-off come from `content_profiles` and `THRESHOLD_PERCENTILE` in `moment_rank.py`).
2. Shared `RecipeSheet`.
3. New project sheet (reuse `UploadVideo` / `AddCampaign` inside one form).
4. Home Projects list + project page with real "n of m clips ready".
5. Explore Best 5 (formula for estimated net pay per hour comes from the product owner's spec).
6. Clip modal + Videos chip row change; score lines from stored fields only.
**Gate to pass before you hand on:** owner approves the wireframes; targeted tests only; phone-size and Arabic check.
**Open risks and what the owner must do:**
1. Approve or change the wireframes.
2. Home first second: "what to do now" (drawn) or money first?
3. Fourth score line: Fit (drawn) or Trend.
4. Campaign page: drawn as reachable only via the filter chip long-press and Explore; confirm.
**Anything NOT to redo:** the audit and the wireframes; keep the Videos screen's feel; lime single primary action; no `window.location` moves; confirm bar and 10 s undo before any post.
