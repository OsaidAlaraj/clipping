# Brand-supplied assets

What a campaign's brand hands you to put on every clip, how the system handles each, and what is parked. Written 2026-11-26.

## What is built

A **brand asset** belongs to one campaign (table `brand_assets`, migration 026, files under `.data/storage/brand-assets/<campaign>/`). Kinds: `logo` (image), `overlay_video`, `end_card` (image or video), `text` (a required line).

| Piece | Where |
|---|---|
| Upload, limits (200 MB, 120 s, images and videos only, checked by content), edit, delete, keyed preview | `backend/clipping/brand_assets.py`, endpoints under `/api/campaigns/{id}/brand-assets` and `/api/brand-assets/{id}` |
| Key colour found from the border pixels of four frames (flat green or blue is keyed by default, flat white or black is only reported); a file that already has alpha (PNG, WebM VP9, MOV) is never keyed | `brand_assets.inspect` |
| Render: extra input, `chromakey` + `despill`, scale, `overlay` with `enable=`, all between the reframe and the captions, so there is still one encode | `backend/clipping/brand_overlay.py`, called from `adapters/media.py` `render_clip` |
| Placement: nine positions, size as share of width, margin, inside `caption_render.SAFE`, kept out of the caption band and (while it shows) the hook title band | `brand_overlay.place` |
| When it shows: whole clip, intro, end card, first N s, last N s, every N s; a video shorter than the clip repeats, holds its last frame or plays once; its own sound is dropped unless "keep sound" is on | `brand_overlay.window`, `input_args` |
| The brief's requirement: typed rule `rules_json["required_assets"]` (logo, watermark, end card, overlay, sponsor tag; English and Arabic; prohibitions and "remove the platform watermark" are not requirements) plus the reader's `assets.logo` item | `agents/rules.py`, `brand_assets.requirements` |
| Compliance: the render stage refuses to render and says "This campaign requires the brand logo. Upload it on the campaign page."; the quality gate fails a clip whose required asset was removed or not applied, and a swipe-post is blocked for either | `pipeline.stage_render`, `quality_gate` |
| Web: "Brand assets" section on the campaign page, phone-shaped preview, position grid, size and seconds steppers, detected-colour swatch with two sliders | `web/components/BrandAssets.tsx`, `web/lib/brandAssets.ts` |

Proof on a synthetic green-screen file: `docs/bakeoff/brand-assets/` (contact sheet, `results.md`, the sample file to try the screen with).

## Audit of the other brand-supplied cases

| Case | Decision | Why |
|---|---|---|
| Logo or overlay on a green screen / alpha PNG / alpha WebM or MOV / plain logo image | **Done** | The main case. |
| Call-to-action end card (image or video) | **Done** | Same pipeline: kind `end_card`, mode "end card", full frame for its last seconds. Captions stay on top. |
| Mandatory on-screen text (a sponsor line, a disclaimer) | **Done** | Kind `text`: drawn by the same subtitle pass as the captions (escaped like every user text, never in the filter graph), below the caption band, in any time window. |
| Sponsor mention or tag | **Done in two parts** | On the clip: a text asset or logo covers "sponsor tag". In the caption: required mentions and hashtags were already handled by `build_caption` and the brief reader. |
| Lower-third name tag | **Parked** | A styled lower third (name plus title, animated) needs its own look and a position that avoids the speaker's face. A plain text asset in "first N s" mode covers the need until a brand asks for the styled one. |
| Brand sound or jingle | **Parked** | A video with sound already works through "keep sound". A standalone audio file would need ducking against speech and a decision against the brief's music policy (`campaign_audio_only`). Not cheap, no brief has asked yet. |
| Product B-roll | **Parked** | It is not an overlay: it cuts into the timeline, so the captions, the tighten pass and the hook timing all move. Needs its own design. |
| Link or promo code in the caption | **Parked** | The caption is built by `build_caption` and the Caption Lab per platform; a required line there belongs with the brief reader's caption rules, not with files. Required hashtags and mentions already work. |

## Limits worth knowing

- The preview frame on the campaign page uses the TikTok safe box; Instagram's top margin is a little larger, and the render uses each clip's own platform.
- Keying works on a flat background. A background with a gradient, shadow or a person in front of it is not a green screen and needs a better file from the brand.
- Blue screens carry more chroma noise after compression, so they start with wider settings (the sliders fix the rest).
- The overlay's picture is placed in a fixed spot for its whole window; it does not follow the speaker.
