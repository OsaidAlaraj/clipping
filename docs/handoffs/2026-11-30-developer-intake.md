# Baton: developer (intake B1) -> tester / UI migration (2026-11-30)

**Branch:** claude/b1-intake-4c0b6e (phase-e merged in). Not pushed. Live app and DB untouched.
**Done (evidence: `backend/tests/test_32_intake_b1.py` plus test_2/30/31/25 pass; the opt-in real-model test passed on a throwaway DB with `CLIPPING_REAL_MODEL=1`):**
- Extractor: Joey budget, min/max payout, rate, drafts pre-approval, approved accounts/analytics/public account, approved footage only, logo warning rules. Spec reader is the single source of truth for payout numbers; old rules reader now gets a real schema (cause of P42 wrong max).
- Links: only Reference-materials links with real hrefs; new kinds footage/example_clip/reference_file; `links` field on `POST /api/campaigns/spec` carries {label, href, section}.
- Edit model `backend/clipping/brief_edit.py`, endpoint `POST /api/campaigns/{id}/brief-edit` (actions set, not_stated, not_applicable, ignore, delete, restore, allow_anyway); never blank; ban stays unless allow_anyway; who/when and history stored; payout columns synced.
- Nothing blocks: `blocking` is always []; `spec.notices` carries plain sentences. P40 cause fixed. Fee source shown (`payout.fee_source`).
- Clipper: `clipper/chrome/` (Manifest V3, hands the payload to /new by window message), receiver `web/lib/clip.ts` + small hook in `web/components/Add.tsx`, iPhone route via `#clip=` fragment (chosen over clipboard; limits in `docs/clipper-iphone.md`). Docs: `docs/clipper.md`, `docs/clipper-iphone.md`. Problems: P55 in `docs/problems.md`.
**Not verified:** web unit tests and type-check were not run (no node_modules in this worktree); the extension and the Shortcut were not run on a real browser/phone.
**For the next role:** (1) load the extension and clip the real Joey page, check the review shows footage zip/examples with addresses; (2) UI migration: wire Edit/Remove in the review and campaign page to the new actions; (3) publishing: make swipe-right wait for drafts pre-approval; (4) B2: open the reference zip for the logo.
**Gate:** targeted tests above only; no full suite run.
**Do not redo:** the CRLF/LF mix (campaigns.py, api.py, vendors.py, Add.tsx are CRLF: keep).
