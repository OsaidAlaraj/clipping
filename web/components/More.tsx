"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";

import { api, ApiError, Clip, ConnectionsData, money, PLATFORM_LABEL, reviewAction, uploadBase } from "@/lib/api";
import { plainAlert } from "@/lib/alertText";
import { clearCache, useData } from "@/lib/data";
import { useLang } from "@/lib/i18n";
import type { Spec } from "@/lib/briefSpec";
import { pasteToMarkdown } from "@/lib/richPaste";
import { clock, dialectLabel, percent, providerLabel } from "@/lib/transcript";
import { setSoundOn, useSound } from "@/lib/sound";
import { BrandAssets } from "./BrandAssets";
import { BriefReview } from "./BriefReview";
import { RejectSheet } from "./Feed";
import { DetailSkeleton, RowsSkeleton } from "./Skeleton";
import { useAdd } from "./Add";
import { Empty, PageHead, UiIcon } from "./ui";

/** A screen's data: the last copy at once if there is one, refreshed in the background. */
function useLoad<T>(path: string) {
  const result = useData<T>(path);
  const [error, setError] = useState("");
  useEffect(() => { if (result.error) setError(result.error instanceof ApiError ? result.error.message : "No connection."); }, [result.error]);
  useEffect(() => { if (result.data !== undefined) setError(""); }, [result.data]);
  const load = useCallback(() => result.reload(), [result.reload]);
  return { data: (result.data ?? null) as T | null, error, setError, load };
}

export function Head({ title, back = "/profile" }: { title: string; back?: string }) {
  return <PageHead title={title} back={back} />;
}

type Folder = { campaign_id: string; campaign_name: string; deadline: string | null; closed: boolean; count: number; clips: Clip[] };

export function ReviewLater() {
  const { tr } = useLang();
  const { data, error, setError, load } = useLoad<{ folders: Folder[] }>("/api/review-later");
  const soundOn = useSound(); // owner note 11: the same sound choice as the feed
  const [rejecting, setRejecting] = useState<string | null>(null);
  const act = async (fn: () => Promise<unknown>) => { try { await fn(); load(); } catch (e) { setError(e instanceof ApiError ? e.message : "No connection."); } };
  return (
    <div className="page">
      <Head title={tr("Review later", "للمراجعة لاحقاً")} />
      {error && <p className="error">{error}</p>}
      {data === null && !error && <RowsSkeleton />}
      {data?.folders.length === 0 && <Empty icon={UiIcon.video} title={tr("Nothing saved for later", "لا شيء محفوظ لاحقاً")} body={tr("Clips you set aside while reviewing collect here, grouped by campaign.", "المقاطع التي تؤجّلها أثناء المراجعة تُجمع هنا حسب الحملة.")} />}
      {data?.folders.map((folder) => (
        <section key={folder.campaign_id} className="card stack" aria-label={folder.campaign_name} style={{ opacity: folder.closed ? 0.75 : 1 }}>
          <div className="row between">
            <strong>{folder.campaign_name}</strong>
            <span className="badge">{folder.count} clip{folder.count === 1 ? "" : "s"}{folder.closed ? " · closed" : ""}</span>
          </div>
          <span className="small muted">{folder.deadline ? `Deadline ${new Date(folder.deadline).toLocaleDateString()}` : "No deadline"}{folder.closed ? ". This campaign is closed, so these clips can no longer be accepted." : ""}</span>
          {folder.clips.map((clip) => (
            <div key={clip.id} className="later-row">
              {clip.video_url && <video src={clip.video_url} muted={!soundOn} controls playsInline preload="metadata" />}
              <div className="stack" style={{ gap: 6 }}>
                <span dir="auto" style={{ fontWeight: 600 }}>{clip.hook_text}</span>
                {clip.video_url && <button className="chip" style={{ alignSelf: "start" }} aria-pressed={soundOn} onClick={() => setSoundOn(!soundOn)}>{soundOn ? "Mute" : "Sound on"}</button>}
                <span className="small muted">Parked: {clip.park_reason ?? "no reason given"}</span>
                {!folder.closed && (
                  <div className="row">
                    <button className="btn primary grow" onClick={() => act(() => reviewAction("accept", clip.id))}>Accept</button>
                    <button className="btn danger grow" onClick={() => setRejecting(clip.id)}>Reject</button>
                  </div>
                )}
              </div>
            </div>
          ))}
        </section>
      ))}
      {rejecting && <RejectSheet onClose={() => setRejecting(null)}
        onSubmit={(reason, notes) => { const id = rejecting; setRejecting(null); act(() => reviewAction("reject", id, { reason_code: reason, notes: notes || null })); }} />}
    </div>
  );
}

// ------------------------------------------------------------------ Ledger

const NEXT_STATUS: Record<string, string[]> = {
  submitted: ["tracking", "rejected"], tracking: ["approved", "rejected", "capped", "budget_exhausted"],
  approved: ["held", "rejected", "capped", "budget_exhausted"], held: ["paid", "rejected"],
};

export function Ledger() {
  const { tr } = useLang();
  const { data, error, setError, load } = useLoad<any>("/api/ledger");
  const [views, setViews] = useState<Record<string, string>>({});
  const month = new Date().toISOString().slice(0, 7);
  const act = async (fn: () => Promise<unknown>) => { try { setError(""); await fn(); load(); } catch (e) { setError(e instanceof ApiError ? e.message : "No connection."); } };
  const overall = data?.net_per_hour.overall;
  return (
    <div className="page">
      <Head title={tr("Ledger", "السجل المالي")} />
      {error && <p className="error" role="alert">{error}</p>}
      {data === null && !error && <RowsSkeleton />}
      {data && (
        <>
          <section className="group" aria-label={tr("Net pay per hour", "صافي الأجر في الساعة")}>
            <div className="item" style={{ display: "grid", gap: 4 }}>
              <span className="eyebrow">{tr("Net pay per hour, paid and pending", "صافي الأجر في الساعة، المدفوع والمعلّق")}</span>
              <span className="money xl">{overall.with_pending_per_hour === null ? "—" : money(overall.with_pending_per_hour)}</span>
              <span className="small muted">{tr("Confidence", "درجة الثقة")}: {data.net_per_hour.confidence} · {overall.hours} h · {tr("paid", "مدفوع")} {money(overall.paid_usd)} · {tr("pending", "معلّق")} {money(overall.pending_usd)}</span>
            </div>
            <div className="stats">
              <div><span className="num">{overall.paid_per_hour === null ? "—" : money(overall.paid_per_hour)}</span><span className="lab">{tr("Paid / h", "المدفوع / س")}</span></div>
              <div><span className="num">{data.weekly.median_net_per_hour === null ? "—" : money(data.weekly.median_net_per_hour)}</span><span className="lab">{tr("Weekly median", "وسيط الأسبوع")}</span></div>
              <div><span className="num">{data.net_per_hour.clips_clearing_threshold}/{data.net_per_hour.clips_posted}</span><span className="lab">{tr("Clips over minimum", "مقاطع تجاوزت الحدّ")}</span></div>
            </div>
          </section>
          <a className="btn" href={`/api/export.csv?month=${month}`}>Export {month} as CSV</a>
          {data.rows.length === 0 && <Empty icon={UiIcon.flag} title={tr("No posts recorded yet", "لا منشورات مسجّلة بعد")} body={tr("When you post an accepted clip, its views and payout appear here.", "عندما تنشر مقطعاً مقبولاً تظهر مشاهداته ودفعته هنا.")} />}
          {data.rows.map((row: any) => (
            <section key={row.payout_id} className="card stack">
              <div className="row between"><strong>{row.campaign_name}</strong><span className="badge">{row.status}{row.disputed ? " · disputed" : ""}</span></div>
              <span className="small muted">@{row.account_handle} · {PLATFORM_LABEL[row.platform] ?? row.platform} · posted {new Date(row.posted_at).toLocaleDateString()} · <a href={row.post_url} target="_blank" rel="noreferrer">post</a></span>
              <table className="ledger"><tbody>
                <tr><th>Views (48 h / 7 d)</th><td>{row.views_h48 ?? "—"} / {row.views_d7 ?? "—"}{row.below_min_views ? " · below the minimum" : ""}</td></tr>
                <tr><th>Gross</th><td>{money(row.gross_usd)}</td></tr>
                <tr><th>Creator fee</th><td>{row.fee_usd === null ? "fee unknown" : money(row.fee_usd)}</td></tr>
                <tr><th>Withdrawal fee</th><td>{row.withdrawal_fee_usd === null ? "unknown" : money(row.withdrawal_fee_usd)}</td></tr>
                <tr><th>Net</th><td>{row.net_usd === null ? "—" : money(row.net_usd)}</td></tr>
              </tbody></table>
              <div className="row wrap">
                <input className="input" style={{ width: 130 }} inputMode="numeric" placeholder="Views" aria-label="Views" value={views[row.post_id] ?? ""} onChange={(event) => setViews({ ...views, [row.post_id]: event.target.value })} />
                {(["h48", "d7"] as const).map((window) => (
                  <button key={window} className="btn" disabled={!/^\d+$/.test(views[row.post_id] ?? "")}
                    onClick={() => act(() => api(`/api/posts/${row.post_id}/views`, { body: { window, views: Number(views[row.post_id]) } }))}>Log {window === "h48" ? "48 h" : "7 d"}</button>
                ))}
              </div>
              <div className="row wrap">
                {(NEXT_STATUS[row.status] ?? []).map((status) => (
                  <button key={status} className="btn" onClick={() => act(() => api(`/api/payouts/${row.payout_id}`, { body: { status } }))}>Mark {status.replace("_", " ")}</button>
                ))}
                {!row.disputed && <button className="btn ghost" onClick={() => act(() => api(`/api/payouts/${row.payout_id}`, { body: { disputed: true } }))}>Mark disputed</button>}
              </div>
            </section>
          ))}
        </>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ Alerts

export function bookmarkletCode(origin: string): string {
  return `javascript:(()=>{const t=(getSelection().toString()||document.body.innerText).slice(0,20000);`
    + `window.open('${origin}/new?url='+encodeURIComponent(location.href)+'&title='+encodeURIComponent(document.title)+'&text='+encodeURIComponent(t),'_blank')})()`;
}

type AccuracyRow = { provider: string; dialect: string; wer: number; words: number };

/** How often each transcription provider got the words wrong, per dialect, measured from the owner's own corrections. */
export function AccuracySection() {
  const { data, error } = useLoad<AccuracyRow[]>("/api/transcripts/accuracy");
  return (
    <section className="card stack" aria-label="Transcript accuracy" aria-busy={data === null && !error}>
      <h2>Transcript accuracy</h2>
      <p className="small muted">Measured from the transcripts you fix: the share of words you had to change. Lower is better.</p>
      {data === null && !error && [0, 1].map((n) => <div key={n} className="row between"><i className="sk" style={{ width: "55%", height: 16 }} /><i className="sk" style={{ width: 64, height: 16 }} /></div>)}
      {error && <p className="small muted">Accuracy could not be loaded. {error}</p>}
      {data?.length === 0 && <p className="small muted">Fix a transcript and its accuracy appears here.</p>}
      {data?.map((row) => (
        <div key={`${row.provider}:${row.dialect}`} className="stack" style={{ gap: 6 }} data-testid="accuracy-row">
          <div className="row between">
            <span><strong>{providerLabel(row.provider)}</strong> <span className="muted" dir="auto">{dialectLabel(row.dialect)}</span></span>
            <strong>{percent(row.wer)}</strong>
          </div>
          <div className="bar" aria-hidden="true"><i className={row.wer > 0.15 ? "low" : undefined} style={{ width: `${Math.min(100, Math.round(row.wer * 100))}%` }} /></div>
          <span className="small muted">{row.words.toLocaleString()} words checked</span>
        </div>
      ))}
    </section>
  );
}

// ------------------------------------------------------------------ Add campaign (manual paste) and campaign detail

// ------------------------------------------------------------------ Connected accounts (shown in Profile)

const CONNECT_TEXT = {
  en: {
    title: "Connected accounts", intro: "Connect an account so a post can go out through its official API after your confirm tap. Your passwords are never asked for or stored.",
    connect: "Connect", reconnect: "Reconnect", disconnect: "Disconnect", confirmDisconnect: "Yes, disconnect", cancel: "Cancel", none: "Not connected",
    connected: "Connected", expiring: "Expiring soon", needs_reconnect: "Needs reconnect", noVault: "Connecting is off until TOKEN_VAULT_KEY is set in .env (see .env.example). Then restart.",
    justConnected: "Connected.", offline: "No connection.", loadFailed: "Could not load your connections.", busy: "Working…",
    platform: { youtube_shorts: "YouTube", instagram_reels: "Instagram", tiktok: "TikTok" },
  },
  ar: {
    title: "الحسابات المربوطة", intro: "اربط حساباً ليُنشر المقطع عبر الواجهة الرسمية للمنصّة بعد أن تضغط على تأكيد. لا نطلب كلمات مرورك ولا نخزّنها.",
    connect: "اربط", reconnect: "أعد الربط", disconnect: "افصل", confirmDisconnect: "نعم، افصل", cancel: "إلغاء", none: "غير مربوط",
    connected: "متصل", expiring: "ينتهي قريباً", needs_reconnect: "يحتاج إعادة ربط", noVault: "الربط متوقف حتى تضبط TOKEN_VAULT_KEY في ملف .env (انظر .env.example) ثم تعيد التشغيل.",
    justConnected: "تم الربط.", offline: "لا يوجد اتصال.", loadFailed: "تعذّر تحميل الحسابات المربوطة.", busy: "جارٍ العمل…",
    platform: { youtube_shorts: "يوتيوب", instagram_reels: "إنستغرام", tiktok: "تيك توك" },
  },
} as const;

const STATE_BADGE: Record<string, string> = { connected: "pass", expiring: "review", needs_reconnect: "fail" };

/** Each platform's connections with their state, a Connect button and a two-step Disconnect. Tokens never reach this screen. */
export function Connections() {
  const { lang, rtl } = useLang();
  const tx = CONNECT_TEXT[lang];
  const { data, error, setError, load } = useLoad<ConnectionsData>("/api/connections");
  const [busy, setBusy] = useState<string | null>(null);
  const [asking, setAsking] = useState<string | null>(null);
  const [note, setNote] = useState("");
  useEffect(() => {
    const params = new URLSearchParams(typeof window === "undefined" ? "" : window.location.search);
    if (params.get("connect_error")) setError(params.get("connect_error") as string);
    else if (params.get("connected")) setNote(tx.justConnected);
  }, [setError, tx.justConnected]);

  const fail = (e: unknown) => setError(e instanceof ApiError ? e.message : tx.offline);
  const connect = async (platform: string, accountId?: string) => {
    setBusy(platform); setError(""); setNote("");
    try { window.location.assign((await api<{ url: string }>(`/api/connections/${platform}/start`, { body: { account_id: accountId ?? null } })).url); }
    catch (e) { fail(e); setBusy(null); }
  };
  const disconnect = async (id: string) => {
    setBusy(id); setError(""); setAsking(null);
    try { await api(`/api/connections/${id}/disconnect`, { body: {} }); load(); } catch (e) { fail(e); } finally { setBusy(null); }
  };

  return (
    <section className="stack" aria-label={tx.title} dir={rtl ? "rtl" : "ltr"}>
      <h2>{tx.title}</h2>
      <p className="small muted">{tx.intro}</p>
      {error && <p className="error" role="alert">{error}</p>}
      {note && <p className="small" role="status">{note}</p>}
      {data === null && !error && <i className="sk" style={{ height: 260, borderRadius: 18 }} aria-hidden="true" />}
      {data && !data.vault_ready && <p className="small muted" role="status">{tx.noVault}</p>}
      {data?.platforms.map(({ platform }) => {
        const mine = data.connections.filter((c) => c.platform === platform);
        return (
          <div key={platform} className="card stack" aria-label={tx.platform[platform as keyof typeof tx.platform]}>
            <div className="row between"><strong>{tx.platform[platform as keyof typeof tx.platform]}</strong>
              {mine.length === 0 && <span className="small muted">{tx.none}</span>}</div>
            {mine.map((c) => (
              <div key={c.id} className="row between wrap" data-testid={`connection-${c.id}`}>
                <span dir="ltr">@{c.handle}</span>
                <span className="row">
                  <span className={`badge ${STATE_BADGE[c.state] ?? ""}`}>{tx[c.state as "connected" | "expiring" | "needs_reconnect"]}</span>
                  {c.state === "needs_reconnect" && <button className="btn" disabled={!data.vault_ready || busy === platform} onClick={() => connect(platform, c.account_id)}>{tx.reconnect}</button>}
                  {asking === c.id
                    ? <><button className="btn danger" disabled={busy === c.id} onClick={() => disconnect(c.id)}>{tx.confirmDisconnect}</button><button className="btn ghost" onClick={() => setAsking(null)}>{tx.cancel}</button></>
                    : <button className="btn ghost" disabled={busy === c.id} onClick={() => setAsking(c.id)}>{tx.disconnect}</button>}
                </span>
              </div>
            ))}
            <button className="btn primary" disabled={!data.vault_ready || busy === platform} onClick={() => connect(platform)}>
              {busy === platform ? tx.busy : `${tx.connect} ${tx.platform[platform as keyof typeof tx.platform]}`}</button>
          </div>
        );
      })}
    </section>
  );
}
