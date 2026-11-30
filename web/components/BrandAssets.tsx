"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { api, ApiError, uploadBase } from "@/lib/api";
import { BrandAsset, CORNERS, keyable, MODES, placeBox, SECONDS_STEP, SIZE_STEP } from "@/lib/brandAssets";
import { useData } from "@/lib/data";
import { useLang } from "@/lib/i18n";

const FRAME_W = 270, FRAME_H = 480;   // the preview frame is drawn in the render's own proportions and scaled by CSS
/** The most overlays a campaign can carry (owner, 2026-11-30). The server has no limit: this is the screen's own. */
export const MAX_OVERLAYS = 2;
const NEEDS_SECONDS = new Set(["first_n", "last_n", "every_n"]);
const NEED_NAME: Record<string, [string, string]> = {
  logo: ["brand logo", "شعار العلامة"], watermark: ["brand watermark", "علامة العلامة التجارية المائية"], overlay: ["brand overlay video", "فيديو العلامة"],
  end_card: ["end card", "بطاقة النهاية"], sponsor_tag: ["sponsor tag", "وسم الراعي"],
};
const COVERS: Record<string, string[]> = { logo: ["logo", "overlay_video"], watermark: ["logo", "overlay_video"], overlay: ["overlay_video", "logo"], end_card: ["end_card"], sponsor_tag: ["text", "logo"] };

/** What the brief asks for (the typed rule and the reader's logo item) that no attached asset covers yet. */
export function missingTypes(rules: any, assets: BrandAsset[]): string[] {
  const asked = new Set<string>((rules?.required_assets ?? []).map((r: any) => r.type));
  const spec = (rules?.spec?.items ?? []).find((i: any) => i.key === "assets.logo" && i.value?.requirement === "required");
  if (spec && !asked.has("watermark")) asked.add("logo");
  const have = new Set(assets.map((a) => a.kind));
  return [...asked].filter((t) => COVERS[t] && !COVERS[t].some((k) => have.has(k as BrandAsset["kind"])));
}

export function BrandAssets({ campaignId, rules }: { campaignId: string; rules: any }) {
  const { tr } = useLang();
  const { data, reload } = useData<{ assets: BrandAsset[] }>(`/api/campaigns/${campaignId}/brand-assets`);
  const assets = data?.assets ?? [];
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState<number | null>(null);
  const [line, setLine] = useState("");
  const fail = (e: unknown) => setError(e instanceof ApiError ? e.message : tr("No connection.", "لا يوجد اتصال."));
  const missing = missingTypes(rules, assets);
  const asked: string[] = (rules?.required_assets ?? []).map((r: any) => r.type);

  const upload = (file: File, kind: string) => new Promise<void>((resolve, reject) => {
    const form = new FormData();
    form.append("file", file); form.append("kind", kind);
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${uploadBase()}/api/campaigns/${campaignId}/brand-assets/upload`);
    xhr.withCredentials = true;
    xhr.upload.onprogress = (event) => { if (event.lengthComputable) setProgress(Math.round((event.loaded / event.total) * 100)); };
    xhr.onload = () => {
      if (xhr.status < 300) return resolve();
      let msg = tr("The upload failed.", "فشل الرفع.");
      try { msg = JSON.parse(xhr.responseText).error ?? msg; } catch { /* not JSON */ }
      reject(new ApiError(msg, xhr.status));
    };
    xhr.onerror = () => reject(new ApiError(tr("No connection. Uploading needs a connection.", "لا يوجد اتصال. الرفع يحتاج اتصالاً."), 0));
    xhr.send(form);
  });
  const pick = async (file: File | undefined, kind: string) => {
    if (!file) return;
    setError(""); setProgress(0);
    try { await upload(file, kind); reload(); } catch (e) { fail(e); } finally { setProgress(null); }
  };
  const addText = async (preset?: string) => {
    const text = (preset ?? line).trim();
    if (!text) return;
    setBusy(true); setError("");
    try { await api(`/api/campaigns/${campaignId}/brand-assets/text`, { body: { text } }); setLine(""); reload(); } catch (e) { fail(e); } finally { setBusy(false); }
  };

  return (
    <section className="section ba" aria-label={tr("Overlays", "التراكبات")}>
      <h2>{tr("Overlays", "التراكبات")}</h2>
      <p className="small muted">{tr("Up to 2 on every clip of this campaign: a logo or a line of text. Starts from what the brief asks for; you can change it.", "حتى اثنين على كل مقطع في هذه الحملة: شعار أو سطر نص. تبدأ مما يطلبه البريف ويمكنك تغييرها.")}</p>
      {asked.length > 0 && (
        <div className={`banner ${missing.length ? "block" : "ok"}`} role={missing.length ? "alert" : "status"}>
          {missing.length
            ? tr(`This campaign requires the ${missing.map((t) => NEED_NAME[t][0]).join(" and ")}. Upload it here, or its clips are blocked.`, `هذه الحملة تتطلب ${missing.map((t) => NEED_NAME[t][1]).join(" و")}. ارفعه هنا وإلا تُحجب مقاطعها.`)
            : tr("The brief's required brand assets are attached.", "مواد العلامة التي يطلبها البريف مرفقة.")}
        </div>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      {progress !== null && <div className="progress-line" role="progressbar" aria-label={tr("Upload progress", "تقدّم الرفع")} aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100}><i style={{ width: `${progress}%` }} /></div>}
      {assets.map((asset) => <AssetEditor key={asset.id} asset={asset} reload={reload} fail={fail} />)}
      {assets.length >= MAX_OVERLAYS ? <p className="small muted" role="status">{tr("This campaign has 2 overlays, the most there can be. Remove one to add another.", "لهذه الحملة تراكبان، وهذا الحد الأقصى. احذف واحداً لتضيف آخر.")}</p> : (<>
        <div className="row wrap">
          <label className="btn" htmlFor="ba-file">{tr("Add a logo", "أضف شعاراً")}</label>
          <input id="ba-file" className="sr-only" type="file" accept="image/png,image/jpeg,image/webp,video/mp4,video/quicktime,video/webm,.mov,.m4v,.mkv" onChange={(e) => { void pick(e.target.files?.[0], ""); e.target.value = ""; }} />
          <button className="btn" type="button" disabled={busy || assets.some((a) => a.kind === "text" && a.body_text === "#ad")} onClick={() => { setLine("#ad"); void addText("#ad"); }}>{tr("Add #ad", "أضف #ad")}</button>
        </div>
        <div className="row">
          <input className="input" aria-label={tr("A line of text the brand requires", "سطر نص تطلبه العلامة")} placeholder={tr("A line of text for every clip", "سطر نص لكل مقطع")}
            maxLength={140} value={line} onChange={(e) => setLine(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") void addText(); }} />
          <button className="btn" disabled={!line.trim() || busy} onClick={() => void addText()}>{tr("Add text", "أضف نصاً")}</button>
        </div></>)}
    </section>
  );
}

const CORNER_LABEL: Record<string, [string, string]> = {
  top_left: ["Top left", "أعلى اليسار"], top_center: ["Top", "أعلى"], top_right: ["Top right", "أعلى اليمين"], middle_left: ["Left", "يسار"], center: ["Centre", "المنتصف"],
  middle_right: ["Right", "يمين"], bottom_left: ["Bottom left", "أسفل اليسار"], bottom_center: ["Bottom", "أسفل"], bottom_right: ["Bottom right", "أسفل اليمين"],
};
const MODE_LABEL: Record<string, [string, string]> = {
  whole: ["Whole clip", "كل المقطع"], intro: ["Intro", "المقدمة"], end_card: ["End card", "بطاقة النهاية"], first_n: ["First seconds", "أول ثوانٍ"],
  last_n: ["Last seconds", "آخر ثوانٍ"], every_n: ["Every few seconds", "كل بضع ثوانٍ"],
};
const LOOP_LABEL: Record<string, [string, string]> = { loop: ["Repeat", "تكرار"], hold: ["Hold last frame", "ثبّت آخر لقطة"], once: ["Play once", "مرة واحدة"] };

function AssetEditor({ asset, reload, fail }: { asset: BrandAsset; reload: () => void; fail: (e: unknown) => void }) {
  const { tr, lang } = useLang();
  const [draft, setDraft] = useState(asset);            // what the controls show: changes at once, saved a moment later
  const [preview, setPreview] = useState<string | null>(null);
  const [asking, setAsking] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pending = useRef<Partial<BrandAsset>>({});
  const keyTag = `${draft.chroma_on}|${draft.similarity}|${draft.blend}|${draft.despill}|${draft.key_color}`;

  useEffect(() => setDraft(asset), [asset]);
  useEffect(() => {
    if (draft.kind === "text") return;
    let live = true;
    const run = () => api<{ url: string | null }>(`/api/brand-assets/${asset.id}/preview`).then((r) => { if (live) setPreview(r.url); }).catch(() => { /* the frame falls back to the file */ });
    const id = setTimeout(run, 150);
    return () => { live = false; clearTimeout(id); };
  }, [asset.id, keyTag, draft.kind]);
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);

  const save = useCallback((changes: Partial<BrandAsset>, delay = 0) => {
    setDraft((d) => ({ ...d, ...changes }));
    if (timer.current) clearTimeout(timer.current);
    pending.current = { ...pending.current, ...changes };
    timer.current = setTimeout(async () => {
      const body = pending.current; pending.current = {};
      try { await api(`/api/brand-assets/${asset.id}`, { method: "PATCH", body }); reload(); } catch (e) { fail(e); setDraft(asset); }
    }, delay);
  }, [asset, reload, fail]);

  const box = draft.kind === "text" ? null : placeBox(draft, FRAME_W, FRAME_H);
  const name = draft.label || draft.filename || tr("Brand asset", "مادة العلامة");
  const kindName = { logo: tr("Logo", "شعار"), overlay_video: tr("Overlay video", "فيديو أوفرلاي"), end_card: tr("End card", "بطاقة نهاية"), text: tr("Required text", "نص مطلوب") }[draft.kind];
  const pct = (n: number, of: number) => `${(n / of) * 100}%`;
  const src = preview ?? (draft.media_kind === "image" ? draft.file_url : null);
  const label = (map: Record<string, [string, string]>, k: string) => (lang === "ar" ? map[k][1] : map[k][0]);

  return (
    <div className="ba-card" data-testid="brand-asset">
      <div className="row between">
        <span className="grow"><span className="title">{name}</span><span className="note small muted">{kindName}{draft.duration_s ? ` · ${draft.duration_s.toFixed(1)} s` : ""}</span></span>
        <label className="ba-switch"><input type="checkbox" role="switch" checked={draft.required} onChange={(e) => save({ required: e.target.checked })} /><span>{tr("Required", "إلزامي")}</span></label>
      </div>

      <div className="ba-body">
        <div className="ba-frame" aria-label={tr("Preview of where it lands on the clip", "معاينة مكانه على المقطع")} role="img">
          <i className="ba-hook" /><i className="ba-cap" /><i className="ba-safe" />
          {box && src && <img className="ba-logo" alt="" src={src} style={{ left: pct(box.x, FRAME_W), top: pct(box.y, FRAME_H), width: pct(box.w, FRAME_W), height: pct(box.h, FRAME_H) }} />}
          {draft.kind === "text" && <span className="ba-text">{draft.body_text}</span>}
        </div>

        <div className="ba-controls">
          {draft.kind !== "text" && draft.kind !== "end_card" && (
            <div className="field">
              <span className="label" id={`pos-${asset.id}`}>{tr("Position", "المكان")}</span>
              <div className="ba-grid" role="group" aria-labelledby={`pos-${asset.id}`}>
                {CORNERS.map((c) => <button key={c} type="button" aria-label={label(CORNER_LABEL, c)} aria-pressed={draft.corner === c} onClick={() => save({ corner: c })} />)}
              </div>
            </div>
          )}
          {draft.kind !== "text" && (
            <div className="field">
              <span className="label">{tr("Size", "الحجم")}</span>
              <div className="ba-step">
                <button type="button" className="btn" aria-label={tr("Smaller", "أصغر")} disabled={draft.size_pct <= 5} onClick={() => save({ size_pct: Math.max(5, draft.size_pct - SIZE_STEP) })}>−</button>
                <output aria-live="polite">{draft.size_pct}%</output>
                <button type="button" className="btn" aria-label={tr("Bigger", "أكبر")} disabled={draft.size_pct >= 100} onClick={() => save({ size_pct: Math.min(100, draft.size_pct + SIZE_STEP) })}>+</button>
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="field">
        <span className="label">{tr("When it shows", "متى يظهر")}</span>
        <div className="segmented" role="group" aria-label={tr("When it shows", "متى يظهر")}>
          {MODES.map((m) => <button key={m} type="button" aria-pressed={draft.mode === m} className={draft.mode === m ? "on" : ""} onClick={() => save({ mode: m })}>{label(MODE_LABEL, m)}</button>)}
        </div>
        {NEEDS_SECONDS.has(draft.mode) && (
          <div className="ba-step">
            <button type="button" className="btn" aria-label={tr("Fewer seconds", "ثواني أقل")} disabled={(draft.seconds ?? 3) <= 1} onClick={() => save({ seconds: Math.max(1, (draft.seconds ?? 3) - SECONDS_STEP) })}>−</button>
            <output aria-live="polite">{draft.seconds ?? 3} {tr("s", "ث")}</output>
            <button type="button" className="btn" aria-label={tr("More seconds", "ثواني أكثر")} onClick={() => save({ seconds: Math.min(120, (draft.seconds ?? 3) + SECONDS_STEP) })}>+</button>
          </div>
        )}
      </div>

      {draft.media_kind === "video" && (
        <div className="field">
          <span className="label">{tr("If the video is shorter than the clip", "إن كان الفيديو أقصر من المقطع")}</span>
          <div className="segmented" role="group" aria-label={tr("If the video is shorter than the clip", "إن كان الفيديو أقصر من المقطع")}>
            {(["loop", "hold", "once"] as const).map((m) => <button key={m} type="button" aria-pressed={draft.loop_mode === m} className={draft.loop_mode === m ? "on" : ""} onClick={() => save({ loop_mode: m })}>{label(LOOP_LABEL, m)}</button>)}
          </div>
          {draft.has_audio && <label className="check"><input type="checkbox" checked={draft.keep_audio} onChange={(e) => save({ keep_audio: e.target.checked })} /><span>{tr("Keep the video's own sound", "أبقِ صوت الفيديو نفسه")}</span></label>}
        </div>
      )}

      {keyable(draft) && (
        <div className="field ba-chroma">
          <label className="check"><input type="checkbox" checked={draft.chroma_on} onChange={(e) => save({ chroma_on: e.target.checked })} />
            <span className="row"><i className="ba-swatch" style={{ background: draft.key_color ?? "#00ff00" }} aria-hidden="true" />{tr("Remove the background colour", "أزل لون الخلفية")} <span className="small muted">{draft.key_color}</span></span></label>
          {draft.chroma_on && (<>
            <label className="ba-range"><span>{tr("Background removed", "إزالة الخلفية")}</span>
              <input type="range" min={0.05} max={0.5} step={0.01} value={draft.similarity} aria-label={tr("How much of the background colour to remove", "مقدار إزالة لون الخلفية")} onChange={(e) => save({ similarity: Number(e.target.value) }, 350)} /></label>
            <label className="ba-range"><span>{tr("Soft edges", "نعومة الحواف")}</span>
              <input type="range" min={0} max={0.3} step={0.01} value={draft.blend} aria-label={tr("How soft the edges are", "مقدار نعومة الحواف")} onChange={(e) => save({ blend: Number(e.target.value) }, 350)} /></label>
            <label className="check"><input type="checkbox" checked={draft.despill} onChange={(e) => save({ despill: e.target.checked })} /><span>{tr("Clean the coloured fringe on the edges", "نظّف الحافة الملوّنة")}</span></label>
          </>)}
        </div>
      )}
      {draft.has_alpha && <p className="small muted">{tr("This file already has a transparent background, so nothing is removed.", "هذا الملف خلفيته شفافة أصلاً، فلا يُزال شيء.")}</p>}
      {draft.kind === "text" && (
        <div className="field"><label className="label" htmlFor={`txt-${asset.id}`}>{tr("The line", "السطر")}</label>
          <input id={`txt-${asset.id}`} className="input" maxLength={140} value={draft.body_text ?? ""} onChange={(e) => save({ body_text: e.target.value }, 600)} /></div>
      )}

      <div className="row between">
        {asking ? (
          <span className="row"><button className="btn danger" onClick={async () => { try { await api(`/api/brand-assets/${asset.id}`, { method: "DELETE" }); reload(); } catch (e) { fail(e); } }}>{tr("Yes, remove", "نعم، احذف")}</button>
            <button className="btn ghost" onClick={() => setAsking(false)}>{tr("Cancel", "إلغاء")}</button></span>
        ) : <button className="btn ghost" onClick={() => setAsking(true)}>{tr("Remove", "احذف")}</button>}
        {box?.adjusted && <span className="small muted">{tr("Moved to stay clear of the title and captions.", "نُقل ليبتعد عن العنوان والترجمة.")}</span>}
      </div>
    </div>
  );
}
