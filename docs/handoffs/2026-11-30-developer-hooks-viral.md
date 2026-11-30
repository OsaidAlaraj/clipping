# Baton: developer (hooks) -> owner / release (2026-11-30)

**Branch / commit:** claude/hooks-opus-quality (cut from feature/phase-e-posting @ 8d50597; worktree `.claude/worktrees/hooks-opus-quality`). Nothing pushed.
**Task in one line:** make clip hooks read like OpusClip's narrated headline, not a quote (P13, P49).
**Done (evidence):** pattern rules from 24 examples `docs/research/hook-patterns.md`; new texts `backend/clipping/hook_prompts.py` wired as default in `vendors.py` (hook_brief / hook_write / hook_edit); bake-off 4 on 12 segments `docs/bakeoff/hooks-4/` (summary.md: quotes 2 -> 0, 4-word copies 3 -> 0, first person 2 -> 0); blind page `docs/bakeoff/hooks-4/blind.html` (12 clips, 46 lines, built with the escaped newline); tests `backend/tests/test_hook_prompts.py` plus test_26_hooks and test_29_viral_hooks pass.
**Verified how / not verified:** mechanical checks + a gpt-5-mini judge on 1 sample per cell; no owner pick yet; no stronger model exists on the Azure resource (8 names probed, all 404), so "stronger" was tested as effort high (4x slower, no gain); Arabic only 3 clips, garbled transcripts; the 160/300-char excerpts are shorter than real clips; full test suite not run.
**Decisions made and why (the owner can reverse):** adopt 3-call `narrate` at default effort; reject `high` (236 s) and `one` (2 invented lines). Hooks stay at provider default effort (owner's hooks-3 pick).
**Files touched (areas):** backend/clipping/hook_prompts.py (new), adapters/vendors.py (3 prompt lines + import), tests/test_hook_prompts.py, docs/bakeoff/hooks-4/, docs/research/hook-patterns.md, docs/problems.md, hooks-3 page fix. Not touched: moments*.py, render/crop code, fake_llm.
**For the next role, do exactly this:** owner opens `docs/bakeoff/hooks-4/blind.html`, picks per clip, presses Finish and sends the per-variant counts. If `base` wins or "none" dominates, revert the three `hook_prompts.*` lines in vendors.py to the old texts (git history).
**Gate to pass before you hand on:** full backend suite once on the merged branch.
**Open risks and what the owner must do:** 1. Do the blind pick. 2. Campaign brand safety relies on the campaign rules plus the `risks` brief field; 3 of 12 lines judged off-topic by the judge. 3. Real viral overlay data for Arabic is thin.
**Anything NOT to redo:** the deployment probe, the 24-example study, the effort-high test.
