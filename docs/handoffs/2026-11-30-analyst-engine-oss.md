# Baton: Analyst -> Lead (2026-11-30)

**Branch / commit:** claude/r2-engine-research-c76eea (merged feature/phase-e-posting), see git log
**Task in one line:** R2 engine research. Report: `docs/research/engine-oss.md`.
**Done (evidence):** API facts for ~20 repos/packages; READMEs + real source read for OpenShorts, AutoClip, KazKozDev (verthor), wide2short (README/tree), Lighthouse (README), wavesurfer regions.ts. Ground truth `tools/engine_trials/truth_joey.json`. Trials: stunts found of 8 (top 10): CLIP frame look 7 (precision 0.70, finds the backflip), audio 1, global motion 1, scene cuts 1, local motion 0, random 1.4; our 6 clips touch 1. Sponsor-card rules: precision 0.92 / recall 0.97 (tuned on same video). verthor ran on Py 3.14 + GTX 1660 Ti (7 runs); contact sheets show it tracks people, loses far-away stunts.
**Judge finished (late):** centre crop ties or beats every tracker (empty-frame rate A: centre 0.20, verthor 0.31; B: centre 0.06, verthor 0.08); no measurable reframing winner. **Not verified / left:** a metric that rewards the action subject; Lighthouse, laughter, OCR, wide2short run, wavesurfer inside Next 16/React 19 + RTL not done. CLIP prompts may be over-fitted to one video.
**Decisions (reversible):** recommend CLIP frame look as second moment source; NO reframing pick (no measured winner; verthor only a reference); wavesurfer Regions for trim (runner-up radix slider, or remove trim).
**Files:** tools/engine_trials/*, docs/research/engine-oss.md, docs/problems.md (P55), this baton. No app code touched.
**Next role:** Developer (F2): prototype CLIP frame look as a candidate source, test on a second video; decide trim control.
**Gate:** build a stunt-in-crop metric before adopting any tracker.
**Open risks / owner:** 1) I printed the Deepgram key from `.env` into a session log by accident; consider rotating. 2) `.data/r2` holds ~6 GB of venv/models on drive L; delete when done. 3) A background t3 job may still be writing `.data/r2/work/out`.
**Do not redo:** frame labelling, API facts, action-signal scoring.
