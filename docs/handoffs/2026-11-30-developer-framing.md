# Baton: Developer (F2) -> Release / Tester (2026-11-30)

**Branch / commit:** claude/sad-merkle-591bb5 @ HEAD (based on feature/phase-e-posting @ d906563; nothing pushed, nothing merged)
**Task in one line:** action moments (frame look), sponsor cards, logo placement and legibility, framing check, hooks check, from P46.
**Done (evidence):**
- Engine `frames` (frame_look.py, moment_engines.FramesEngine, prompts in assets/frame-look-prompts.json, migration 032 adds it to entertainment and sports routes with an `action` weight). Joey with AI off: kept windows 5 -> 8, stunts touched 0 -> 3, **backflip G8 in a clip**. Max Amini: 0 frame proposals, 19 -> 19 identical windows. Funnel count `engines.frames` and `frame_look` (cost, frames over gate) are in `moments_run`. Cost 12 s per source minute idle (34 contended). Honest: R2's 7/8 is 6/8 here (see docs/research/engine-oss.md section 9).
- Sponsor cards (sponsor_cards.py): Joey precision 1.00 / recall 0.97, 0 false spans on 3 other sources; clips trimmed to the clean part, `source_band` crop between the bars in the render (media.layout_banded), alert `sponsor_card_in_clip` when the clean part is too short.
- Logo (logo_place.py, brand_overlay): per clip corner clear of subject area, hook and caption bands, in the platform safe box; warning text measured from the logo's alpha (Joey logo: 61 px lines in a 2701 px file, 5 px at 22 % width) and split into its own strip with 14 px text on 1080 wide; black/white variant by backdrop brightness; the choice and reason are in `render_meta.brand_assets[].placement` (notes, slot, warning_text_px, variant, variant_reason).
- Framing: judge with 8 human labels. Centre 7/8, face tracker (today) 5/8, biggest person 2/8, look-tile hint 5/8. verthor NOT adopted (not re-run, same family as biggest person). Action moments now use crop "centre"; all else unchanged.
- Hooks: no owner pick recorded in docs/bakeoff/hooks-3, so the safe default is left.
- Tests: backend/tests/test_34_f2_engine.py (14, incl. a real-ffmpeg split-logo render); targeted suites test_12_moments, test_32_engine_quality, test_25_brand_assets_render, test_3_pipeline pass.
**Verified how / not verified:** measured with `tools/engine_trials/f2_measure.py` on the live DB through a SELECT-only wrapper (no writes) and on the throwaway analyst DB. NOT verified: the AI in the loop (it reads text only; an "[On screen: action ...]" note is added to its input); a real Joey render with the new logo (only a synthetic render); a second sport for the prompts/gate (set from Joey + Max Amini); the UI showing the logo choice and the sponsor alert; the full suite.
**Decisions made and why (owner can reverse):** gate 0.985 and log-odds strength (the raw share saturates); step 3 s above 15 min; 9 views per frame (tiles matter for far riders); centre crop for action moments (judge); logo split rule MIN_TEXT_PX 14 on 1080 wide; strip AND bar for sponsor cards; a window over 60 % card is set aside.
**Files touched (areas):** backend/clipping: frame_look, sponsor_cards, logo_place (new); moment_engines, moments, moment_rank, profiles, pipeline, brand_overlay, brand_assets, adapters/media; migrations/032; assets/frame-look-prompts.json; tools/export_clip_onnx.py, tools/engine_trials/f2_*.py; docs.
**For the next role, do exactly this:**
1. Release: run the full suite; apply migration 032 (live DB is not migrated); create the models once: `.data/trial-venv/Scripts/python tools/export_clip_onnx.py` (writes `.data/models/clip`, 600 MB, drive L; already done on this machine). Without them the engine says unavailable and nothing else changes.
2. Tester: run Joey through the app with the AI on; check the backflip clip, the cropped strip clip, a clip with the Joey logos attached (both variants) on a bright and a dark scene; read the Filtered sheet funnel.
3. UX/Developer: show `placement` and the sponsor note in the clip details and the Filtered sheet (data is there, no UI yet).
**Gate to pass before you hand on:** full suite green; backflip window present in the Joey run with the AI on.
**Open risks and what the owner must do:**
1. New dependency: none in the app venv (onnxruntime, tokenizers, cv2 already there). Trial venv got `onnx`, `onnxruntime` (export only). 600 MB of model files in `.data/models/clip`.
2. Frame look costs about 12 s per source minute of background CPU; a 33 min video adds about 7 min to the moments job.
3. A junction `.data/analyst-run/models` -> `.data/models` was made for the measurement; harmless, can be removed.
4. OCR for disclaimers and lower thirds not done (no OCR engine installed): owner decides whether to add one.
**Anything NOT to redo:** the tile-vs-whole-frame comparison, the prompt saturation finding, the Max Amini false sponsor spans (fixed), the framing judge (rerun only with more labels or a second video).
