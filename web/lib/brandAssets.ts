// Brand-supplied assets (logo, overlay video, end card, required text): the types the campaign page uses and the same placement
// rules the render applies (backend/clipping/brand_overlay.py), so the preview frame shows where the logo really lands.

export type BrandAsset = {
  id: string; campaign_id: string; kind: "logo" | "overlay_video" | "end_card" | "text"; label: string | null; filename: string | null;
  media_kind: "image" | "video" | null; width: number | null; height: number | null; duration_s: number | null;
  has_alpha: boolean; has_audio: boolean; key_color: string | null; chroma_on: boolean; similarity: number; blend: number; despill: boolean;
  corner: string; size_pct: number; margin_pct: number; mode: string; seconds: number | null; loop_mode: "loop" | "hold" | "once";
  keep_audio: boolean; body_text: string | null; required: boolean; file_url: string | null;
};

export const CORNERS = ["top_left", "top_center", "top_right", "middle_left", "center", "middle_right", "bottom_left", "bottom_center", "bottom_right"] as const;
export const MODES = ["whole", "intro", "end_card", "first_n", "last_n", "every_n"] as const;
export const SIZE_STEP = 4;
export const SECONDS_STEP = 1;

/** TikTok's safe box as shares of the frame (top, bottom, left, right): the strictest of the three platforms is close to it. */
export const SAFE = { top: 0.07, bottom: 0.22, left: 0.06, right: 0.14 };
/** Where captions and the hook title sit, as shares of the frame height (the render keeps a logo out of them). */
export const CAPTION_BAND: [number, number] = [0.46, 0.70];
export const HOOK_BAND: [number, number] = [0.08, 0.26];

export type Box = { x: number; y: number; w: number; h: number; adjusted: boolean };

const even = (n: number) => Math.max(2, Math.round(n / 2) * 2);

/** Pixel box of an asset in a width x height frame: inside the safe box and out of the caption (and, with `hook`, the hook) band. */
export function placeBox(a: Pick<BrandAsset, "kind" | "corner" | "size_pct" | "margin_pct" | "width" | "height">, width: number, height: number, hook = true): Box {
  const aspect = (a.height || 1) / Math.max(a.width || 1, 1);
  if (a.kind === "end_card" && a.size_pct >= 95) {
    const w = even(Math.min(width, height / aspect)), h = even(w * aspect);
    return { x: Math.floor((width - w) / 2), y: Math.floor((height - h) / 2), w, h, adjusted: false };
  }
  const left = Math.floor(width * SAFE.left), top = Math.floor(height * SAFE.top), right = Math.floor(width * (1 - SAFE.right)), bottom = Math.floor(height * (1 - SAFE.bottom));
  const margin = Math.floor(width * a.margin_pct / 100);
  let w = even(width * a.size_pct / 100), adjusted = false;
  for (let i = 0; i < 5; i++) {
    const h = even(w * aspect);
    if (w <= right - left - 2 * margin && h <= bottom - top - 2 * margin) break;
    w = even(w * 0.9); adjusted = true;
  }
  const [row, col] = a.corner === "center" ? ["middle", "center"] : [a.corner.split("_")[0], a.corner.split("_")[1]];
  const at = (cw: number, ch: number) => ({
    x: col === "left" ? left + margin : col === "right" ? right - margin - cw : Math.floor((left + right - cw) / 2),
    y: row === "top" ? top + margin : row === "bottom" ? bottom - margin - ch : Math.floor((top + bottom - ch) / 2),
  });
  let h = even(w * aspect);
  let { x, y } = at(w, h);
  const bands = hook ? [CAPTION_BAND, HOOK_BAND] : [CAPTION_BAND];
  for (let i = 0; i < 6; i++) {
    const hit = bands.map(([lo, hi]) => [lo * height, hi * height]).find(([lo, hi]) => y < hi && y + h > lo);
    if (!hit) break;
    adjusted = true;
    const options = [hit[0] - h - margin, hit[1] + margin].filter((v) => top <= v && v + h <= bottom);
    if (options.length) y = Math.floor(options.reduce((best, v) => (Math.abs(v - y) < Math.abs(best - y) ? v : best)));
    else { w = even(w * 0.85); h = even(w * aspect); ({ x, y } = at(w, h)); }
  }
  return { x, y, w, h, adjusted };
}

/** True when the asset's own picture can be keyed by the owner's slider (a solid background was found and there is no alpha). */
export const keyable = (a: BrandAsset) => !a.has_alpha && !!a.key_color && a.kind !== "text";
