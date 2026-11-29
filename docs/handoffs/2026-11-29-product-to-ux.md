# Baton: Product owner -> UX designer (2026-11-29)

**Branch / commit:** claude/ecstatic-hofstadter-32598b (see git log), based on feature/phase-e-posting (merged 2026-11-29)
**Task in one line:** one-page spec of the five-step spine and the controls model: `docs/specs/spine-and-controls.md`.
**Done (with the evidence):** spec with scope, 7 metrics with targets, 10 acceptance criteria, order of work, buy-versus-build decision framework. The Analyst baton did not exist: numbers marked (A) are assumptions.
**Verified how / not verified:** docs only; no measurement run. OpusClip pricing and automation access NOT verified.
**Decisions made and why (the owner can reverse):** engine speed first, then controls, import, fetch, publish; swipe feed untouched; Home waits for the owner's answer; an Opus generator would be one control row, not a new screen.
**Files touched (areas):** docs/specs/, docs/handoffs/.
**For the next role, do exactly this:** wireframes for: New project one-flow (with clipper confirm), Recipe screen (Auto master, rows with effective value + origin level + why, Filtered list with Bring back), whole-run progress ("n of m ready"), publish confirm showing connected platforms. Home only after the owner answers: "what must you see in the first second?" Update `docs/ia-map.md`; English and Arabic strings.
**Gate to pass before you hand on:** the owner approves the spec, then the wireframes.
**Open risks and what the owner must do (numbered, exact):** 1. Answer the Home question. 2. OK or change the metric targets. 3. Run the blind OpusClip comparison and share Opus's price and automation terms to settle buy vs build. 4. Create the Buffer account (P22).
**Anything NOT to redo:** the swipe feed; the Opus structure notes in `refs/ui/opus/notes.md`.
