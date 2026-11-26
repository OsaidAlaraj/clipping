# Sessions prepared for Friday 2026-11-27 (not started; the owner starts them)

Owner decisions (2026-11-25): hook timing is PER CLIP (the global setting `hook_show_s` stays as the default). Hooks can be typed by the owner (custom hook). Live edit uses option A: an overlay preview in the browser over the video (text, time, position), then ONE render when the owner taps Apply. Tapping a clip pauses it; mute is its own separate button.

## 1. Arabic captions traced wrong
Real videos with Arabic speech: the words shown are wrong or badly timed. Check what Deepgram / faster-whisper return versus what is drawn (word timing, dialect, diacritics, RTL order, line breaks, numbers). Fix and prove on real clips (before/after frames). Reuse existing engines and the transcript correction screen; measure.

## 2. Hook quality ("still miserable")
Research how top editors write hooks (market corpus, `docs/viral-templates-research.md`, `docs/growth-tricks.md`), why our generator's output reads badly in English and Jordanian Arabic, and fix it. Blind judge on real clips; adopt only a clear winner (last bake-off: 56 %, not adopted). Per-clip custom hooks come from session 3.

## 3. Clip editor: custom hook, per-clip timing, live preview
Per clip: owner-typed hook, show-from and show-for seconds, position. Live overlay preview in the browser (option A), then one render on Apply. Tap on the video pauses and resumes; the mute button stays separate. One component, same everywhere (see `docs/ia-map.md`). Phone-first, smooth, English and Arabic strings.

## 4. Cut quality (the owner sees about 10 % better)
Measure tightening, jump cuts and camera moves on real footage against a good editor's cuts; propose and prove changes.
