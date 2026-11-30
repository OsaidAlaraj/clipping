# R2 engine research: reframing, action moments, sponsor cards, trim timeline, active speaker (2026-11-30)

Method: `docs/research-protocol.md`. Candidates came from (1) the lead's earlier web-search phrasings, (2) GitHub search sorted by stars with `pushed:>2026-05-30` (`tools/engine_trials/gh_search.py`), (3) the repos' own READMEs and trees. Facts: GitHub API (`tools/engine_trials/gh_facts.py`), `npm view`, and the README plus real source files opened from shallow clones (`.data/r2/repos`). Test input: the Joey source (4K, 517.8 s) and its 6 delivered clips. Ground truth: I viewed one frame every 2 s (13 contact sheets) and labelled 8 primary stunts, an archive reel, a boat run and the sponsor spans in `tools/engine_trials/truth_joey.json`. Tags: **[V]** verified (how stated), **[U]** unverified.

## 0. Headline numbers

| Check | Result |
|---|---|
| Labelled stunts (of 8) that our 6 delivered clips touch | **1 of 8** (G2, the far-away flip). The backflip (~358 s) is in no clip; clip 4 ends at 348 s. [V: frames + clip ranges from the DB] |
| Stunts found in the top 10 picks (random: 1.4 of 8, precision 0.15) | **CLIP zero-shot frame look: 7 of 8, precision 0.70, finds the backflip.** Audio energy 1/8, global motion 1/8, scene-cut density 1/8, camera-removed motion 0/8. [V: `t2_score.py`] |
| Sponsor-card 2 s bins detected | precision 0.92, recall 0.97 (37 true bins; 3 false at 12, 174, 420 s: bright sky; 1 miss at 4 s). [V on this file; **tuned on the same video, so generalisation is [U]**] |
| Clips containing sponsor frames | clip 1: 11 of 19 bins; clip 6: 4 of 23 (detector says 11 and 5). The other 4 clips: 0. [V] |
| Reframers vs centre crop (independent judge, empty-frame rate) | centre crop ties or beats all trackers (A: 0.20 vs verthor 0.31; B: 0.06 vs 0.08). [V] See section 2 |
| Ready reframer runs on Windows, Py 3.14, GTX 1660 Ti | KazKozDev `verthor` completed all 7 runs. [V] Wall time 72 to 133 s for 12 to 18 s clips (CPU libx264, other jobs running: not a clean timing). |

## 1. Candidate table

| Name | Stars | Licence | Last push | What it does (opened) | Tag | Fit |
|---|---|---|---|---|---|---|
| ultralytics/ultralytics | 63,856 | AGPL-3.0 | 2026-11-30 (release 2026-11-29) | YOLO detect/seg/pose + ByteTrack. Ran on Py 3.14, torch 2.11 cu128, CUDA available | [V] API + ran | private use OK |
| google-ai-edge/mediapipe | 37,937 | Apache-2.0 | 2026-11-26 | Face detector via tasks API (blaze_face tflite); v1.2.3 installed on Py 3.14 | [V] API; install ok | OK |
| Breakthrough/PySceneDetect | 5,696 | BSD-3 | 2026-11-29 | ContentDetector ran on the 4K source | [V] ran | OK |
| KazKozDev/auto-vertical-reframe (`verthor`) | 28 | MIT | 2026-10-04 | CLI, `src/verthor/auto_reframe.py` (3,678 lines): YOLO11-seg + ByteTrack, pose, optical-flow correction, presets `talking_head`/`sports`/`pets`/`cars`, smoothed pan/zoom, scene resets. `sports` classes: person, sports ball, car, bicycle, motorcycle | [V] README + source + ran | works; tiny, one maintainer |
| CunFeng-Walton/wide2short (delvilo/auto-vertical-reframe now redirects here) | 0 | MIT | 2026-11-09 | Larger package `reframe/` (perception, camera, scenes, segments), Py 3.13+, TorchCodec | [V] README + tree; not run | not trialed |
| mutonby/openshorts | 10,085 | MIT | 2026-11-27 | Whole pipeline. Reframe per scene: TRACK / GENERAL (blurred bg) / SPLIT (two speakers stacked) / SCREENCAST. TRACK = YOLOv8n person + MediaPipe face, `SmoothedCameraman` "heavy tripod", horizontal crop only. Clip choice LLM-based (`clip_selection.py`), no motion or action signal seen. `active_speaker.py` = mouth movement + audio energy | [V] README + `main.py`, `reframe_v2.py`, `active_speaker.py`, `clip_selection.py` | learn from, do not import |
| zhouxiaoka/autoclip | 18,781 | MIT | 2026-11-30 (release 2026-11-29) | Pipeline. `backend/services/studio/framing.py`: shot-aware, face-based (OpenCV YuNet); no face or several people = whole frame on blurred backdrop | [V] README + framing.py docstring | same limit as ours: faces, no action |
| line/lighthouse | 274 | Apache-2.0 | 2026-11-01 (release 2025-11-20) | Moment retrieval + highlight detection from a text query. README: max video 150 s; tested on Py 3.9 / torch 2.1 / CUDA 11.8; needs SlowFast weights and checkpoints | [V] README; **not run** | [U] on our footage |
| openai/clip-vit-base-patch32 via transformers | model | licence [U] | n/a | Zero-shot image-text scoring: the "cheap frame look" | [V] ran | OK |
| Aseiel/VideoHighlighter | 519 | AGPL-3.0 | 2026-11-28 | Local analyzer with Ollama | [V] API only | not trialed |
| jipraks/yt-short-clipper | 1,120 | MIT | 2026-11-26 | Windows clipper app | [V] API only | not trialed |
| Anil-matcha/AI-Youtube-Shorts-Generator | 6,638 | MIT | 2026-11-24 | Opus alternative | [V] API only | not trialed |
| TaoRuijie/TalkNet-ASD | 524 | MIT | **2023-10-23** | Active speaker | [V] API | stale |
| Junhua-Liao/Light-ASD | 199 | MIT | 2025-03-23 | Light ASD (CVPR 2023) | [V] API | stale-ish |
| nawta/TalkNet-ASD-py312 | 2 | MIT | 2026-10-06 | TalkNet on Py 3.12 / torch 2 | [V] API | tiny |
| ajayyy/SponsorBlock | 14,202 | GPL-3.0 | 2026-11-28 | Crowd sponsor-segment database by YouTube id | [V] API; API use [U] | only if source is a YouTube id |
| katspaugh/wavesurfer.js | 10,487 | BSD-3 | 2026-11-24 (npm 8.1.1) | Waveform + Regions plugin: `regions.ts` has drag, resize, `minLength`, `maxLength`, `region-updated`; `media?: HTMLMediaElement` option for a `<video>` | [V] source + npm | framework-agnostic |
| @xzdarcy/react-timeline-editor 1.0.0 | 802 | MIT | 2026-01-25 | Multi-row animation timeline; peer react >=18 | [V] npm + package.json; React 19 not tried [U] | heavier than a trim |
| @radix-ui/react-slider 1.6.1; rc-slider 11.1.9 | n/a | MIT | npm 2026-10 / 2026-08 | Multi-thumb range = two trim handles; Radix peers list React 19 | [V] npm | simplest trim, no waveform |

## 2. Reframing and tracking to 9:16 (question 1)

Windows cut from the source at 1080p: A = 208 to 226 s (far stunt then talking), B = 350 to 364 s (backflip at ~358), C = 256 to 268 s, D = 80 to 92 s (three people). Outputs in `.data/r2/work/out`.

- **verthor `sports` and `talking_head` follow people well.** `sports` frames with a subject: 353/432 (A), 260/336 (B), 287/288 (C). Contact sheets (`t3_sheet.py`): window B stays on the rider through the lead-in and frames the splash; window A loses the stunt because the flipping ski is a speck in 4K and the crop shows empty sea and spray. **The limit is subject size, not the tracker**: a far stunt needs higher-resolution detection around it or a motion/time cue. [V by frames]
- `sports` and `talking_head` outputs for A and B look nearly identical. [V by frames]
- OpenShorts and AutoClip do not solve action framing: both are face/person centred (OpenShorts crops horizontally only; AutoClip falls back to a blurred "fit"). [V by source]
- **Independent judge (yolo11m, every 3rd frame; empty = no person/vehicle/boat in the 9:16 output) [V, `.data/r2/work/reframe_judge.json`]:**

| Window | centre crop | person-follow (YOLO11n) | MediaPipe face | verthor sports | verthor talking_head |
|---|---|---|---|---|---|
| A (far stunt) empty / subject-ok | 0.20 / 0.79 | 0.24 / 0.76 | 0.19 / 0.81 | 0.31 / 0.69 | 0.29 / 0.70 |
| B (backflip lead-in) | 0.06 / 0.93 | 0.07 / 0.93 | 0.20 / 0.80 | 0.08 / 0.90 | 0.13 / 0.88 |
| C (tracking) | 0.00 / 1.00 | 0.00 / 0.99 | 0.00 / 1.00 | 0.00 / 1.00 | n/a |
| D (3 people) | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 |

  **No measurable winner: a plain centre crop scores as well as or better than every tracker on these windows**, and verthor is worse on A (0.31 empty vs 0.20). The judge only asks "is a person or boat in the crop", so it cannot separate a good crop from a lucky one, and a far stunt is below its detection size. The numeric test therefore does **not** support adopting verthor; only the visual read (it follows the rider in B) does. Owner rule: adopt only a measurable winner, so verthor stays a candidate, not a pick.

## 3. Action moments without speech (question 2)

Top 10 non-overlapping picks per method over 259 two-second bins; a hit is within a primary stunt +-2 s. Random baseline 300 draws. [V: `t2_signals.py`, `t2_score.py`, `.data/r2/work/action_scores.json`]

| Method | Stunts found of 8 | Precision@10 | Backflip |
|---|---|---|---|
| **CLIP zero-shot, 1 frame / 2 s (4 stunt prompts vs 6 talking/other)** | **7** | **0.70** | **found** |
| Audio RMS | 1 | 0.10 | no |
| Global optical flow | 1 | 0.10 | no |
| Scene-cut density (PySceneDetect) | 1 | 0.10 | no |
| Local motion (flow minus median) | 0 | 0.00 | no |
| Local motion + CLIP | 0 | 0.00 | no |
| Random | 1.38 | 0.15 | n/a |
| Our 6 clips (overlap) | 1 | n/a | no |

Motion and audio sit at chance here (handheld camera on water, constant engine noise). A one-frame vision look is the only cheap signal that works: about 259 small image passes for 8.6 minutes. Caveats: prompts were written after I had seen the footage; one video; coarse 2 s grid. [U beyond this video] Laughter detection and Lighthouse were **not trialed** (no laughter model installed; Lighthouse is limited to 150 s clips with a heavy feature stack, and CLIP is already at 7/8). [U]

## 4. Sponsor and ad cards (question 3)

`t4_sponsor.py`: three rules on a 2 s frame: top band near-white with dark text (WARNING strip), bottom band near-black with white text (URL bar), mostly black frame (end card). Numbers in section 0. It misses the burned-in bottom disclaimers (20 to 39 s, 46 to 53 s) and lower-thirds: those need OCR, **not tried [U]**. Cutting out:
1. Flag spans on the source at 2 s (no model), drop them from candidate windows or trim the clip to the clean part.
2. Where a strip sits over footage (452 to 460 s, 480 to 510 s), crop the source to the band between the bars (about 12% to 88% of height) before reframing, since the vertical crop otherwise slices the warning text (the P46 compliance risk).
3. For YouTube sources, SponsorBlock's database is a second signal [U, not called].

## 5. Trim timeline component (question 4)

Facts are in the table. Pick: **wavesurfer.js Regions plugin**: one region with `resize`, `minLength`/`maxLength`, `region-updated`, and the `media` option to drive the `<video>`; framework-agnostic, so no React 19 peer problem. Runner-up: a two-thumb `@radix-ui/react-slider`. react-timeline-editor is a multi-row animation editor, more than a trim needs, last push 10 months ago. **Not tried inside the Next 16 / React 19 app; Arabic RTL [U]**: wavesurfer draws on canvas, so keep the time axis left-to-right and check the surrounding controls. If neither is wanted, removing Start/Length is the owner's stated fallback.

## 6. Active-speaker detection (note only, question 5)

TalkNet-ASD: 524 stars, MIT, last push 2023-10-23 [V]. Light-ASD: 199 stars, MIT, 2025-03-23 [V]. A TalkNet Py 3.12 port exists (2 stars, 2026-10) [V API]. The cheap route that ships is OpenShorts' `active_speaker.py` idea: mouth-region change per face box, trusted only when audio energy says someone is speaking (read, not run) [V source]. Nothing ran on our footage. For the owner's liked shorts (several people, landscape, who is talking), OpenShorts' SPLIT layout is the closest ready design to read. [U quality]

## 7. Recommendation

| Need | Pick | Runner-up |
|---|---|---|
| Find stunt moments without speech | **CLIP-style frame look (1 frame / 2 s) as a second candidate source beside the transcript scout**: 7/8 stunts, 0.70 precision at 10, versus 1.4/8 random | motion/audio signals: no (chance) |
| Subject tracking to 9:16 | **No measured winner.** Centre crop equals the trackers on the judge. verthor is the only ready tool that ran (MIT); read its ByteTrack + pan/zoom smoothing, but do not adopt before a metric that rewards the action subject (e.g. stunt-in-crop from CLIP time) is built | OpenShorts `SmoothedCameraman` and SPLIT layout ideas (MIT) |
| Far-away stunts | use the CLIP stunt time as a hint and detect at higher resolution around it [U, not built] | none tested |
| Sponsor cards | bar/strip rules + crop-between-bars; OCR next | SponsorBlock for YouTube ids |
| Trim | wavesurfer.js Regions | two-thumb radix slider, or remove the trim controls |

## 8. Unknown or not done

- A reframing metric that measures the action subject (the present judge cannot see a far stunt).
- Lighthouse, laughter model, OCR, AutoClip/wide2short runs: not done.
- CLIP prompts may be over-fitted to this one video; run a second sport before adopting.
- verthor speed is not clean (shared CPU/GPU, libx264).
- verthor has one maintainer and 28 stars: pin the commit if adopted.

## 9. F2 follow-up (Developer, 2026-11-30): what was built and measured

All numbers: `tools/engine_trials/f2_measure.py` (real `moments.find`, AI off, writes swallowed), `f2_framing_judge.py`, `f2_subject_boxes.py`. Joey = the 8.6 min 4K source; Max Amini = the kept 33 min stand-up. Signals-only ranking (no AI call), so the AI's own effect is **not** measured here. [V]

**Frame look (engine `frames`)**. CLIP ViT-B/32 on onnxruntime (no torch in the app venv; export by `tools/export_clip_onnx.py`). Each frame (every 2 s, 3 s for sources over 15 min) is looked at as 6 tiles of a 1344x756 decode plus 3 whole-picture windows (small far riders need the tiles: the backflip's best rank was 18 with 3 windows and 6 with tiles). Prompts: `assets/frame-look-prompts.json`, per profile, generic (not jet-ski). The R2 jet-ski-specific prompts did no better on this pipeline (6/8), so no over-fit was kept.

| | Joey | Max Amini (entertainment profile, the worst case) |
|---|---|---|
| frame-level AUC for "stunt frame" (hand labels +-2 s) | 0.84 | n/a |
| top 12 peaks (8 s apart): stunts found of 8 / backflip G8 | 6 / **yes** | 0 peaks (0 of 660 frames reach the gate) |
| kept windows without / with the engine | 5 / 8 | 19 / 19, identical windows |
| stunts touched by kept windows, G8 in a clip | 0 / **3 (G1, G4, G8), G8 yes** | n/a |
| cost | 294 s contended (34 s per source minute); about 107 s idle (12 s per minute) | 436 s contended for 33 min (13 s per source minute) |

R2's 7/8 and precision 0.70 are **not** reproduced: with generic prompts and the ONNX pipeline the honest figure is 6/8 and precision 0.5 to 0.6 at 12. The raw softmax share saturates (98 % of Joey frames and 54 % of the stand-up frames were above 0.5 with a first prompt set), so a stage and interview "rest" set was added and the gate set to 0.985, and the ranking uses log-odds above that gate (`frame_look.strength`). The gate was set on these two videos only; sports and stream prompt sets are unmeasured (no such source kept).

**Sponsor cards** (`sponsor_cards.py`). R2's rules plus: strip AND bar together (either alone gave 44 false spans on the stand-up: dark stage, white watermark), a black frame only in the last 12 s, a span needs 2 flagged frames in a row. Joey: precision 1.00, recall 0.97 (2 s bins; was 0.92 / 0.97). False spans on the three other kept sources: 0. Effect on the Joey run: card seconds inside kept windows 10.0 -> 0.4 trimmed + 8.0 under a crop between the bars (the strip is not in the picture, so nothing is sliced); clip 1 is cut back from 35.7 s to its 14.5 s clean part. OCR: **not tried** (no OCR engine in the venv; the burned-in bottom disclaimers at 20-39 s and 46-53 s are not covered). A card with both strips over footage cannot be told from a full-frame title card by pixels; windows more than 60 % card are set aside.

**Framing judge** (8 human-labelled stunt frames: the rider's x on the 4K frame; a far rider counts). In crop: **centre 7/8** (misses G8), today's face tracker 5/8 (follows the foreground headphone man on G3, G5, G8), biggest-person follower 2/8, the frame look's tile hint 5/8. verthor was **not** re-run on this judge: it follows people like the biggest-person row, and R2 already showed it no better than the centre crop, so it stays not adopted. Adopted by measurement: action moments (frames engine) are framed on the centre crop, everything else keeps today's reframer. Only 8 labels, one video: the 7/8 is also luck of how the cameraman framed.
