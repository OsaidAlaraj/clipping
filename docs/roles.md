# Roles and hand-offs (read this first in any ClipMind session, after docs/product-principles.md)

Goal: lowest cost for the same quality. Each task goes to the cheapest model that can do it, and every session hands a short, complete baton to the next one so nobody re-derives context and the owner does not repeat anything.

## Naming
All session titles, branch names and baton file names are in English (short, role first: "Engine lab: ...", "Builder: ...", "Release: ...").

## Roles
| Role | Does | Model / effort |
|---|---|---|
| Lead (the owner's chat) | decides with the owner, dispatches, merges conflicts, reports in plain Arabic | Sonnet; renew the session between rounds |
| Engine lab | research and measurement on real footage, numbers only | Sonnet medium |
| Builder (one per feature) | implements one feature on its own branch, targeted tests only | Sonnet medium |
| Release | the ONE full suite per round, merges, push, restarts the app | Sonnet low |
| Browser operator | Chrome tasks (Meta, Buffer, marketplaces); stops at secrets, passwords, codes, payments, IDs | Sonnet medium |
| Docs and housekeeping | open-work.md, summaries, cleanup | Haiku |

## Model and effort by role (tuned 2026-11-29)
What the evidence says: Sonnet at medium effort delivered the engine lab, the product spec, the UX wireframes, the layouts, the brand assets and the Arabic fix with real measurements. No role was measured against a stronger or a cheaper model, so these are defaults with clear escalation rules, not proven optima. Cost is driven more by context length and tool output than by the model: keep briefs short, send heavy output to files, start a fresh session per phase.

| Role | Default | Escalate when |
|---|---|---|
| Lead | Sonnet medium, renewed between rounds | a decision with money or architecture consequences: ask Opus once, in a short side question |
| Analyst | Sonnet, effort high (root cause is where a wrong answer is expensive) | two hypotheses stay tied after measuring |
| Product owner | Sonnet medium | the buy-versus-build decision and any spec that changes the spine: Opus once |
| UX designer | Sonnet medium | none; quality is judged by the owner on the wireframes |
| Developer | Sonnet medium; effort high for concurrency, rendering and migrations | a bug survives two fix attempts |
| Tester | Sonnet medium, never Haiku (review-shaped work needs recall) | a visual verdict the owner disputes: re-check with effort high |
| Polisher | Sonnet low | none |
| Release | Sonnet low (merging conflicts needs judgment; running the suite does not) | a conflict in render or pipeline code: effort medium |
| Docs keeper | Haiku | never |
| Browser operator | Sonnet medium | none; it stops at secrets and codes anyway |
Rule: Haiku only for work that cannot be wrong in a way that matters (docs, tidying, listing). Opus only for a few high-leverage decisions, asked once with a short brief, never as the default.

## The chain (each stage delivers to the next)
Lab -> Builder -> Release -> Docs. The Lead only sees the final report of the chain, plus any stop.

1. **Start from the right base.** Branch from the local branch `feature/phase-e-posting`, never `main` (cards that start from main miss the merged work). Merge it in first if your branch is behind.
2. **Do only your stage.** Lab measures and recommends; Builder builds what the baton says; Release verifies and merges; Docs records.
3. **End with a baton.** Write `docs/handoffs/<YYYY-MM-DD>-<from>-to-<to>.md` from `docs/handoffs/TEMPLATE.md`, commit it on your branch, push your branch, then start or message the next role with ONE line: "read docs/handoffs/<file>". Do not paste the work into chat.
4. **Gates stop the chain, they never get skipped:** a stage that fails its own numbers or tests writes a baton addressed back to the previous stage (or to the Lead) saying why, and stops.
5. **Human gates stay human:** no automated posting, no push to `main`, no accounts, no passwords, no secrets, no deletions of unmerged work. A stage that needs one stops and reports exactly what the owner must do.

## Cost rules
- One full test suite at a time, run only by Release (`TEMP`/`TMP` on `L:\Projects\Clipping\.data\tmp`, `-n 2`, lock file `.data/tmp/suite.lock`). Everyone else runs targeted tests.
- Short briefs, reports of five lines, heavy output goes to files.
- Fresh session per phase; do not drag a long context along.
- Browser and long research are never done by the Lead.
- Weekly limit: stop starting stages at 90 percent; the rest waits for the reset.

## Budget order
1. Moment engine (best-shots), 2. blind comparison against OpusClip, 3. Instagram via Buffer, 4. fetch footage from brief links, 5. polish, Arabic strings, phone test.
