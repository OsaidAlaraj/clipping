"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";

import { api, ApiError, money, PLATFORM_LABEL } from "@/lib/api";
import { cachedKeys, mutate, peek, useData } from "@/lib/data";
import { showToast } from "@/lib/toast";
import { useLang } from "@/lib/i18n";
import { Button } from "@mantine/core";
import { IconPlus } from "@tabler/icons-react";
import { useAdd } from "./Add";
import { Empty, PageHead, UiIcon } from "./ui";
import { initials, tintFor } from "./Home";
import { DetailSkeleton, ExploreSkeleton } from "./Skeleton";

export type Rank = {
  modelled: boolean; score: number | null; fixed_first?: boolean; language_mismatch?: boolean; p25_per_clip?: number; mean_per_clip?: number; p25_per_hour?: number; mean_per_hour?: number;
  p_clear?: number | null; p_budget?: number; p_approve?: number; geo_share?: number; reasons: string[];
  account: { id: string; handle: string; platform: string } | null;
};
export type Listing = {
  id: string; title: string; brand: string | null; board_slug: string | null; agency: string | null; campaign_type: string | null;
  pay_model: string | null; platforms: string[]; niche: string | null; rate_per_1k: number | null; net_per_1k: number | null;
  budget_left: number | null; budget_total: number | null; drain_p50: string | null; alpha_score: number | null; open_join: boolean | null;
  audience: string | null; board_fee_pct: number | null; brief_grade: string | null; new_at: string | null; campaign_id: string | null;
  page_url: string | null; brief_url: string | null; min_payout: number | null; max_payout: number | null; payout_window_days: number | null;
  rank: Rank;
};

const BOARD_LABEL: Record<string, string> = {
  "content-rewards": "Content Rewards", "promote-fun": "Promote.fun", clipster: "Clipster", clipstake: "Clipstake", vyro: "Vyro", evangelist: "Evangelist",
};
const FEED_PLATFORM: Record<string, string> = { tiktok: "TikTok", instagram: "Instagram", youtube: "YouTube", x: "X", facebook: "Facebook", twitch: "Twitch", kick: "Kick" };
const NICHE_LABEL: Record<string, string> = {
  podcast: "Podcast", streams: "Streams", gaming: "Gaming", sports: "Sports", "film-and-tv": "Film & TV", music: "Music",
  "brand-ads": "Brand ads", "ugc-and-apps": "UGC & apps", "behind-the-scenes": "Behind the scenes",
};
const SORTS = [["rank", "For you"], ["newest", "New"], ["ending", "Ending soon"], ["rate", "Highest pay"]] as const;

export function daysLeft(iso: string | null): number | null {
  if (!iso) return null;
  return Math.max(0, (new Date(iso).getTime() - Date.now()) / 86400000);
}
function daysText(iso: string | null): string {
  const d = daysLeft(iso);
  if (d === null) return "No run-out date";
  return d < 1 ? "Ends today" : `${Math.round(d)} days left`;
}
function pct(x: number | null | undefined): string {
  return x === undefined || x === null ? "—" : `${Math.round(x * 100)}%`;
}
function boardName(slug: string | null): string {
  return slug ? BOARD_LABEL[slug] ?? slug : "Captured";
}

type Filters = {
  platform: string; niches: string[]; board: string; minRate: string; minDays: string; openOnly: boolean; feeKnown: boolean; goodBrief: boolean;
  payModel: string; maxViews: string; maxHold: string; minBudget: string; noCountryRule: boolean;
};
const EMPTY: Filters = {
  platform: "", niches: [], board: "", minRate: "", minDays: "", openOnly: false, feeKnown: false, goodBrief: false,
  payModel: "", maxViews: "", maxHold: "", minBudget: "", noCountryRule: false,
};
const PAY_MODEL_LABEL: Record<string, string> = { cpm: "Per 1,000 views", milestone: "Milestones", hybrid: "Hybrid", flat: "Flat fee" };
const isNum = (v: string) => v.trim() !== "" && !Number.isNaN(Number(v));

function FilterSheet({ value, onChange, onClose, allNiches }: { value: Filters; onChange: (f: Filters) => void; onClose: () => void; allNiches: string[] }) {
  const [draft, setDraft] = useState(value);
  const toggleNiche = (n: string) => setDraft({ ...draft, niches: draft.niches.includes(n) ? draft.niches.filter((x) => x !== n) : [...draft.niches, n] });
  return (
    <div className="scrim" onClick={onClose}>
      <div className="sheet" role="dialog" aria-modal="true" aria-label="Filters" onClick={(e) => e.stopPropagation()}>
        <div className="row between"><h1>Filters</h1><button className="btn ghost" onClick={() => setDraft(EMPTY)}>Clear</button></div>
        <div className="field"><label htmlFor="f-platform">Where you post</label>
          <select id="f-platform" className="input" value={draft.platform} onChange={(e) => setDraft({ ...draft, platform: e.target.value })}>
            <option value="">Any platform</option>
            {Object.entries(FEED_PLATFORM).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select></div>
        <div className="stack"><span className="label">Niches</span>
          <div className="row wrap">{allNiches.map((n) => (
            <button key={n} className="chip-pill" aria-pressed={draft.niches.includes(n)} onClick={() => toggleNiche(n)}
              style={{ border: "1.5px solid var(--line)" }}>{NICHE_LABEL[n] ?? n}</button>
          ))}</div></div>
        <div className="field"><label htmlFor="f-board">Marketplace</label>
          <select id="f-board" className="input" value={draft.board} onChange={(e) => setDraft({ ...draft, board: e.target.value })}>
            <option value="">Any marketplace</option>
            {Object.entries(BOARD_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select></div>
        <div className="row wrap">
          <div className="field grow"><label htmlFor="f-rate">Min pay per 1,000 views ($)</label>
            <input id="f-rate" className="input" inputMode="decimal" value={draft.minRate} onChange={(e) => setDraft({ ...draft, minRate: e.target.value })} /></div>
          <div className="field grow"><label htmlFor="f-days">At least this many days of budget</label>
            <input id="f-days" className="input" inputMode="numeric" value={draft.minDays} onChange={(e) => setDraft({ ...draft, minDays: e.target.value })} /></div>
        </div>
        <div className="field"><label htmlFor="f-pay">How it pays</label>
          <select id="f-pay" className="input" value={draft.payModel} onChange={(e) => setDraft({ ...draft, payModel: e.target.value })}>
            <option value="">Any pay model</option>
            {Object.entries(PAY_MODEL_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select></div>
        <div className="row wrap">
          <div className="field grow"><label htmlFor="f-views">Views needed to get paid, at most</label>
            <input id="f-views" className="input" inputMode="numeric" value={draft.maxViews} onChange={(e) => setDraft({ ...draft, maxViews: e.target.value })} /></div>
          <div className="field grow"><label htmlFor="f-hold">Days until paid, at most</label>
            <input id="f-hold" className="input" inputMode="numeric" value={draft.maxHold} onChange={(e) => setDraft({ ...draft, maxHold: e.target.value })} /></div>
          <div className="field grow"><label htmlFor="f-budget">Budget left, at least ($)</label>
            <input id="f-budget" className="input" inputMode="numeric" value={draft.minBudget} onChange={(e) => setDraft({ ...draft, minBudget: e.target.value })} /></div>
        </div>
        <label className="check"><input type="checkbox" checked={draft.noCountryRule} onChange={(e) => setDraft({ ...draft, noCountryRule: e.target.checked })} /><span>No audience country rule (good for Arabic clips)</span></label>
        <label className="check"><input type="checkbox" checked={draft.openOnly} onChange={(e) => setDraft({ ...draft, openOnly: e.target.checked })} /><span>Open to join, no application</span></label>
        <label className="check"><input type="checkbox" checked={draft.feeKnown} onChange={(e) => setDraft({ ...draft, feeKnown: e.target.checked })} /><span>Fee is known</span></label>
        <label className="check"><input type="checkbox" checked={draft.goodBrief} onChange={(e) => setDraft({ ...draft, goodBrief: e.target.checked })} /><span>Clear briefs only (grade A to C)</span></label>
        <button className="btn primary block" onClick={() => { onChange(draft); onClose(); }}>Show campaigns</button>
      </div>
    </div>
  );
}

function ListingCard({ l, i }: { l: Listing; i: number }) {
  const budget = l.budget_total ? Math.round(((l.budget_left ?? 0) / l.budget_total) * 100) : null;
  return (
    <Link href={`/listing?id=${l.id}`} className="tile-card" data-testid="listing-card">
      <div className="cover" style={{ background: tintFor(l.id), minHeight: [140, 110, 165][Math.floor(i / 2) % 3] }}>
        <span className="mk">{boardName(l.board_slug)}</span>
        {l.brief_grade && <span className="mk" style={{ insetInlineStart: "auto", insetInlineEnd: 10 }}>Brief {l.brief_grade}</span>}
        <span className="big-num">{l.rate_per_1k !== null ? money(l.rate_per_1k) : "?"}</span>
      </div>
      <div className="body">
        <span style={{ fontWeight: 600, fontSize: "0.9rem" }}>{l.title}</span>
        {budget !== null && <div className="bar" aria-hidden="true"><i className={budget < 25 ? "low" : undefined} style={{ width: `${budget}%` }} /></div>}
        <span className="small muted">{daysText(l.drain_p50)}{l.rank.modelled && l.rank.p_clear !== undefined && l.rank.p_clear !== null ? ` · ${pct(l.rank.p_clear)} reach the minimum` : ""}</span>
        {l.rank.reasons[0] && <span className="small" style={{ color: "var(--muted)" }}>{l.rank.reasons[0]}</span>}
      </div>
    </Link>
  );
}

function ListingTable({ rows }: { rows: Listing[] }) {
  return (
    <section className="card" style={{ padding: 8, overflowX: "auto" }} aria-label="Campaigns">
      <table className="ledger" style={{ minWidth: 960 }}>
        <thead><tr>
          <th scope="col">Campaign</th><th scope="col">Rate / 1K</th><th scope="col">Cautious $ / clip</th><th scope="col">Reach minimum</th>
          <th scope="col">Budget left</th><th scope="col">Days left</th><th scope="col">Audience</th><th scope="col">Fee</th><th scope="col">Brief</th>
        </tr></thead>
        <tbody>
          {rows.map((l) => (
            <tr key={l.id} className="listing-row" data-testid="listing-row">
              <td><Link href={`/listing?id=${l.id}`} className="row" style={{ textDecoration: "none" }}>
                <span className="avatar-sm" style={{ background: tintFor(l.id), width: 36, height: 36 }} aria-hidden="true">{initials(l.title)}</span>
                <span className="stack" style={{ gap: 0 }}><strong>{l.title}</strong><span className="small muted">{boardName(l.board_slug)}{l.agency ? ` · ${l.agency}` : ""}</span></span>
              </Link></td>
              <td className="display">{l.rate_per_1k !== null ? money(l.rate_per_1k) : "?"}</td>
              <td>{l.rank.modelled ? money(l.rank.p25_per_clip) : "not modelled"}</td>
              <td>{l.rank.modelled ? pct(l.rank.p_clear) : "—"}</td>
              <td>{l.budget_left !== null ? `$${Math.round(l.budget_left).toLocaleString()}` : "—"}</td>
              <td>{daysLeft(l.drain_p50) === null ? "—" : Math.round(daysLeft(l.drain_p50)!)}</td>
              <td>{l.audience ?? "Any"}</td>
              <td>{l.board_fee_pct === null ? "Unknown" : `${Math.round(l.board_fee_pct * 100)}%`}</td>
              <td>{l.brief_grade ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

const PAGE = 30;
type ListingsData = { listings: Listing[]; market: any; last_refresh: string | null; hidden_out_of_reach?: number };

export default function ExploreScreen() {
  const [showAll, setShowAll] = useState(false);
  const [filters, setFilters] = useState<Filters>(EMPTY);
  const [sort, setSort] = useState<string>("rank");
  const [query, setQuery] = useState("");
  const [settledQuery, setSettledQuery] = useState("");
  const [sheet, setSheet] = useState(false);
  const [view, setView] = useState<"cards" | "table">("cards");
  const [note, setNote] = useState("");
  const [tab, setTab] = useState<"market" | "inbox">("market");
  const { tr } = useLang();
  const add = useAdd();
  const [limit, setLimit] = useState(PAGE);
  const meData = useData<{ niches: string[]; all_niches: string[] }>("/api/me");
  const me = meData.data ?? null;
  const seeded = useRef(false);

  useEffect(() => {
    if (typeof window !== "undefined" && window.matchMedia?.("(min-width: 900px)").matches) setView("table");
  }, []);
  useEffect(() => {
    if (meData.data && !seeded.current) { seeded.current = true; setFilters((f) => ({ ...f, niches: meData.data!.niches ?? [] })); }
  }, [meData.data]);
  useEffect(() => { const t = setTimeout(() => setSettledQuery(query), query ? 250 : 0); return () => clearTimeout(t); }, [query]);

  const listingsKey = useMemo(() => {
    const p = new URLSearchParams({ sort });
    if (filters.platform) p.set("platform", filters.platform);
    if (filters.board) p.set("board", filters.board);
    if (filters.minRate && !Number.isNaN(Number(filters.minRate))) p.set("min_rate", filters.minRate);
    if (filters.minDays && !Number.isNaN(Number(filters.minDays))) p.set("min_days_left", filters.minDays);
    if (filters.openOnly) p.set("open_only", "true");
    if (filters.feeKnown) p.set("fee_known", "true");
    if (filters.goodBrief) p.set("min_grade", "C");
    if (filters.payModel) p.set("pay_model", filters.payModel);
    if (isNum(filters.maxViews)) p.set("max_min_views", filters.maxViews);
    if (isNum(filters.maxHold)) p.set("max_hold_days", filters.maxHold);
    if (isNum(filters.minBudget)) p.set("min_budget_left", filters.minBudget);
    if (filters.noCountryRule) p.set("no_country_rule", "true");
    if (showAll) p.set("show_out_of_reach", "true");
    if (settledQuery.trim()) p.set("q", settledQuery.trim());
    return `/api/listings?${p.toString()}`;
  }, [filters, sort, settledQuery, showAll]);
  // Changing a filter keeps the old list on screen until the new one arrives, so the page never blanks or jumps.
  const result = useData<ListingsData>(listingsKey);
  const lastData = useRef<ListingsData | undefined>(undefined);
  if (result.data) lastData.current = result.data;
  const data = result.data ?? lastData.current ?? null;
  useEffect(() => {
    if (result.error) setNote(result.error instanceof ApiError ? result.error.message : "Could not load campaigns.");
  }, [result.error]);
  const nicheKey = filters.niches.join(",");
  useEffect(() => setLimit(PAGE), [listingsKey, nicheKey]);

  const filtered = useMemo(() => (data?.listings ?? []).filter((l) => filters.niches.length === 0 || (l.niche !== null && filters.niches.includes(l.niche))), [data, filters.niches]);
  const shown = useMemo(() => filtered.slice(0, limit), [filtered, limit]);
  // A very long list draws a page at a time and adds the next one just before the end is reached.
  const sentinel = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = sentinel.current;
    if (!el || limit >= filtered.length) return;
    if (typeof IntersectionObserver === "undefined") { setLimit(filtered.length); return; }
    const observer = new IntersectionObserver((entries) => { if (entries.some((e) => e.isIntersecting)) setLimit((n) => n + PAGE); }, { rootMargin: "900px" });
    observer.observe(el);
    return () => observer.disconnect();
  }, [filtered.length, limit]);
  const active = [filters.platform && FEED_PLATFORM[filters.platform], ...filters.niches.map((n) => NICHE_LABEL[n] ?? n), filters.board && BOARD_LABEL[filters.board],
    filters.minRate && `≥ $${filters.minRate}/1K`, filters.minDays && `≥ ${filters.minDays} days`, filters.openOnly && "Open to join", filters.feeKnown && "Fee known",
    filters.goodBrief && "Clear briefs", filters.payModel && PAY_MODEL_LABEL[filters.payModel],
    isNum(filters.maxViews) && `≤ ${Number(filters.maxViews).toLocaleString()} views needed`, isNum(filters.maxHold) && `Paid within ${filters.maxHold} days`,
    isNum(filters.minBudget) && `≥ $${Number(filters.minBudget).toLocaleString()} left`, filters.noCountryRule && "No country rule"].filter(Boolean) as string[];

  const refresh = async () => {
    setNote("");
    try { await api("/api/discovery/refresh", { body: {} }); setNote("Checking marketplaces. New campaigns appear in a minute."); }
    catch (e) { setNote(e instanceof ApiError ? e.message : "No connection."); }
  };
  const saveNiches = async (niches: string[]) => {
    const before = peek<{ niches: string[] }>("/api/me")?.niches ?? [];
    mutate<{ niches: string[]; all_niches: string[] }>("/api/me", (m) => ({ ...(m as any), niches })); // shown at once; a refusal puts the old choice back
    setFilters((f) => ({ ...f, niches }));
    try { await api("/api/me/niches", { method: "PUT", body: { niches } }); }
    catch (e) {
      mutate<{ niches: string[]; all_niches: string[] }>("/api/me", (m) => ({ ...(m as any), niches: before }));
      setFilters((f) => ({ ...f, niches: before }));
      setNote(e instanceof ApiError ? e.message : "No connection.");
    }
  };

  const cpm = data?.market?.data?.cpm;
  if (!data && !result.error) return <ExploreSkeleton />;
  return (
    <div className="page">
      <PageHead title={tr("Discover", "اكتشف")} sub={tr("Paid campaigns worth your time, ranked for you. Add one with a tap, or paste a brief.", "حملات مدفوعة تستحق وقتك، مرتّبة لك. أضف واحدة بضغطة، أو الصق بريف.")}>
        <span className="grow" />
        <Button variant="default" leftSection={<IconPlus size={16} />} onClick={() => add.open({ kind: "campaign" })}>{tr("Paste a brief", "الصق بريف")}</Button>
      </PageHead>
      <div className="seg" role="tablist" aria-label={tr("Source", "المصدر")} style={{ maxWidth: 360 }}>
        <button role="tab" aria-selected={tab === "market"} onClick={() => setTab("market")}>{tr("Marketplaces", "المنصّات")}</button>
        <button role="tab" aria-selected={tab === "inbox"} onClick={() => setTab("inbox")}>{tr("Inbox", "الوارد")}</button>
      </div>
      {tab === "inbox" && (
        <Empty icon={UiIcon.inbox} title={tr("Your Discord inbox is coming", "وارد ديسكورد قادم")}
          body={tr("Campaign announcements from the Discord servers you follow will land here, ready to add in one tap. It will use an official bot you invite, never your own account.", "ستصل هنا إعلانات الحملات من سيرفرات ديسكورد التي تتابعها، جاهزة للإضافة بضغطة. سيعمل ببوت رسمي تدعوه أنت، وليس بحسابك الشخصي أبداً.")} />
      )}
      {tab === "market" && <>
      {cpm && <p className="small muted">Typical pay across campaigns: ${Number(cpm.medianUsd).toFixed(2)} per 1,000 views (most pay ${Number(cpm.p25Usd).toFixed(2)} to ${Number(cpm.p75Usd).toFixed(2)}).</p>}
      {me && me.niches.length === 0 && (
        <section className="card stack" aria-label="Pick your niches">
          <strong>Which niches do you want to clip?</strong>
          <p className="small muted">Pick what you enjoy. People who clip footage they like keep going; Explore will show these first.</p>
          <div className="row wrap">{me.all_niches.map((n) => (
            <button key={n} className="chip-pill" style={{ border: "1.5px solid var(--line)" }}
              aria-pressed={filters.niches.includes(n)}
              onClick={() => setFilters({ ...filters, niches: filters.niches.includes(n) ? filters.niches.filter((x) => x !== n) : [...filters.niches, n] })}>
              {NICHE_LABEL[n] ?? n}</button>
          ))}</div>
          <button className="btn primary" disabled={filters.niches.length === 0} onClick={() => saveNiches(filters.niches)}>Save my niches</button>
        </section>
      )}
      <label className="row" style={{ background: "var(--surface)", borderRadius: 24, padding: "0 16px", minHeight: 48 }}>
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="M20 20l-4-4" /></svg>
        <span className="sr-only">Search campaigns</span>
        <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder={tr("Search brands, campaigns, agencies", "ابحث عن علامات أو حملات أو وكالات")}
          style={{ flex: 1, border: 0, outline: 0, background: "transparent", minHeight: 46 }} />
        <button className="btn ghost" onClick={() => setSheet(true)} aria-label="Filters">{tr("Filters", "تصفية")}{active.length ? ` · ${active.length}` : ""}</button>
      </label>
      <div className="row wrap between">
        <div className="segmented" role="tablist" aria-label="Sort">
          {SORTS.map(([id, label]) => <button key={id} role="tab" aria-selected={sort === id} onClick={() => setSort(id)}>{label}</button>)}
        </div>
        <div className="segmented" role="group" aria-label="View">
          <button aria-pressed={view === "cards"} aria-selected={view === "cards"} onClick={() => setView("cards")}>Cards</button>
          <button aria-pressed={view === "table"} aria-selected={view === "table"} onClick={() => setView("table")}>Table</button>
        </div>
      </div>
      {active.length > 0 && <div className="row wrap" aria-label="Active filters">{active.map((a) => <span key={a} className="chip-pill on">{a}</span>)}</div>}
      {note && <div className="banner" role="status">{note}</div>}
      {!!data?.hidden_out_of_reach && !showAll && (
        <div className="row between small muted" role="status">
          <span>{data.hidden_out_of_reach} hidden: your clips would rarely reach their minimum views.</span>
          <button className="btn ghost" onClick={() => setShowAll(true)}>Show them</button>
        </div>
      )}
      {data && filtered.length === 0 && <p className="muted">No campaigns match. Loosen a filter, or tap “Check now”.</p>}
      {view === "cards" ? <div className="masonry">{shown.map((l, i) => <ListingCard key={l.id} l={l} i={i} />)}</div> : <ListingTable rows={shown} />}
      {limit < filtered.length && <div ref={sentinel} className="more-sentinel" aria-hidden="true" />}
      <div className="row between small muted">{data?.last_refresh ? <span>{tr("Updated", "آخر تحديث")} {new Date(data.last_refresh).toLocaleString()}</span> : <span />}<button className="btn" onClick={refresh}>{tr("Check now", "تحقّق الآن")}</button></div>
      <p className="small muted">Campaign data: ClippingAlpha (clippingalpha.com), CC BY 4.0. Each marketplace's own page is the source of truth. “Cautious $ / clip” is the 25th-percentile outcome for your best account, after fees, audience rules, minimums, approval and budget.</p>
      </>}
      {sheet && me && <FilterSheet value={filters} allNiches={me.all_niches} onChange={setFilters} onClose={() => setSheet(false)} />}
    </div>
  );
}

// ---------------------------------------------------------------- one campaign, like a brand's profile

type Removed = { key: string; listing: Listing; at: number }[];

/** Take a listing out of every cached list at once. Returns what was removed, so it can be put back. */
function removeFromLists(id: string): Removed {
  const removed: Removed = [];
  for (const key of cachedKeys("/api/listings?")) {
    const current = peek<ListingsData>(key);
    const at = current?.listings.findIndex((x) => x.id === id) ?? -1;
    if (current && at >= 0) {
      removed.push({ key, listing: current.listings[at], at });
      mutate<ListingsData>(key, (c) => ({ ...c!, listings: c!.listings.filter((x) => x.id !== id) }));
    }
  }
  return removed;
}

function restoreToLists(removed: Removed) {
  for (const { key, listing, at } of removed) {
    mutate<ListingsData>(key, (c) => {
      if (!c || c.listings.some((x) => x.id === listing.id)) return c as ListingsData;
      const next = [...c.listings];
      next.splice(Math.min(at, next.length), 0, listing);
      return { ...c, listings: next };
    });
  }
}

export function ListingPage({ id }: { id: string }) {
  const router = useRouter();
  const { tr } = useLang();
  const detail = useData<any>(`/api/listings/${id}`);
  const l = detail.data ?? null;
  const [tab, setTab] = useState<"rules" | "pay" | "why">("rules");
  const [category, setCategory] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const cats: string[] = l?.categories ?? [];
  const chosen = category ?? (l && (l.niche === "gaming" || l.niche === "streams") ? "gaming" : "podcast");

  useEffect(() => {
    if (detail.error) setError(detail.error instanceof ApiError ? detail.error.message : "Could not load.");
  }, [detail.error]);

  const add = async () => {
    setBusy(true); setError("");
    try { const res = await api(`/api/listings/${id}/add`, { body: { category: chosen } }); router.push(`/campaign?id=${res.campaign.id}`); }
    catch (e) { setError(e instanceof ApiError ? e.message : "No connection."); } finally { setBusy(false); }
  };
  // Not for me: leave at once and take the campaign off the lists. Undo brings it back; a refusal puts it back with a note.
  const dismiss = () => {
    const removed = removeFromLists(id);
    router.push("/explore");
    api(`/api/listings/${id}/dismiss`, { body: {} }).then(
      () => showToast("Campaign dismissed.", { action: { label: "Undo", run: () => {
        restoreToLists(removed);
        api(`/api/listings/${id}/dismiss?undo=true`, { body: {} }).catch((e) => { removeFromLists(id); showToast(`Could not undo: ${e instanceof ApiError ? e.message : "no connection"}.`, { tone: "error" }); });
      } } }),
      (e) => { restoreToLists(removed); showToast(`Could not dismiss it. ${e instanceof ApiError ? e.message : "No connection."} It is back in the list.`, { tone: "error" }); },
    );
  };

  if (!l) return error ? <div className="page"><p className="muted">{error}</p></div> : <DetailSkeleton />;
  const r: Rank = l.rank;
  return (
    <div className="page" style={{ maxWidth: 860 }}>
      <PageHead title={tr("Campaign", "حملة")} back="/explore" />
      {l.feed_note && <div className="banner" role="status">{l.feed_note} Rules and minimums will show once the brief is read.</div>}
      <section className="card stack" style={{ gap: 14 }}>
        <div className="row">
          <span className="avatar-sm" style={{ background: tintFor(l.id), width: 56, height: 56, fontSize: "1.1rem" }} aria-hidden="true">{initials(l.title)}</span>
          <div className="grow stack" style={{ gap: 2 }}>
            <h1 style={{ fontSize: "1.35rem" }}>{l.title}</h1>
            <span className="small muted">{boardName(l.board_slug)}{l.agency ? ` · by ${l.agency}` : ""}{l.niche ? ` · ${NICHE_LABEL[l.niche] ?? l.niche}` : ""}</span>
          </div>
          {l.brief_grade && <span className={`badge ${l.brief_grade <= "B" ? "pass" : l.brief_grade <= "C" ? "review" : "fail"}`}>Brief {l.brief_grade}</span>}
        </div>
        <div className="tiles">
          <div><div className="num display">{l.rate_per_1k !== null ? money(l.rate_per_1k) : "?"}</div><div className="small muted">per 1,000 views</div></div>
          <div><div className="num display">{r.modelled ? money(r.p25_per_clip) : "—"}</div><div className="small muted">cautious per clip</div></div>
          <div><div className="num display">{r.modelled ? pct(r.p_clear) : "—"}</div><div className="small muted">reach the minimum</div></div>
          <div><div className="num display">{daysLeft(l.drain_p50) === null ? "—" : Math.round(daysLeft(l.drain_p50)!)}</div><div className="small muted">days of budget</div></div>
        </div>
        {r.account && <p className="small muted">Worked out for @{r.account.handle} on {PLATFORM_LABEL[r.account.platform] ?? r.account.platform}.</p>}
        {l.campaign_id ? (
          <Link className="btn primary block" href={`/campaign?id=${l.campaign_id}`}>Open in my campaigns</Link>
        ) : (
          <div className="row wrap">
            <div className="field" style={{ flex: "1 1 160px" }}><label htmlFor="l-cat">Your niche for this</label>
              <select id="l-cat" className="input" value={chosen} onChange={(e) => setCategory(e.target.value)}>
                {(cats.length ? cats : ["podcast"]).map((c) => <option key={c} value={c}>{c.replace("_", " ")}</option>)}
              </select></div>
            <button className="btn primary" style={{ flex: "2 1 220px", alignSelf: "end" }} disabled={busy} onClick={add}>Add to my campaigns</button>
            <button className="btn" style={{ alignSelf: "end" }} onClick={dismiss}>Not for me</button>
          </div>
        )}
        <p className="small muted">Adding reads the brief and checks the rules. You still approve it before anything is produced.</p>
        {error && <p className="error" role="alert">{error}</p>}
      </section>

      <div className="segmented" role="tablist" aria-label="Campaign details">
        <button role="tab" aria-selected={tab === "rules"} onClick={() => setTab("rules")}>Rules</button>
        <button role="tab" aria-selected={tab === "pay"} onClick={() => setTab("pay")}>Pay</button>
        <button role="tab" aria-selected={tab === "why"} onClick={() => setTab("why")}>Why this rank</button>
      </div>

      {tab === "rules" && (
        <section className="stack" aria-label="Rules">
          {(l.rules ?? []).length === 0 && <p className="muted">No rules were listed. Read the brief on the marketplace before adding.</p>}
          {(l.rules ?? []).map((g: any) => (
            <div key={g.key} className="card stack">
              <h2>{g.title}</h2>
              {(g.items ?? []).filter((i: any) => !i.chips).map((i: any, n: number) => <p key={n} className="small">{i.text}</p>)}
            </div>
          ))}
        </section>
      )}
      {tab === "pay" && (
        <section className="card stack" aria-label="Pay">
          <div className="row between"><span className="muted">Marketplace fee</span><strong>{l.board_fee_pct === null ? "Unknown" : `${Math.round(l.board_fee_pct * 100)}%`}</strong></div>
          <div className="row between"><span className="muted">Smallest payout</span><strong>{l.min_payout ? money(l.min_payout) : "—"}</strong></div>
          <div className="row between"><span className="muted">Most per clip</span><strong>{l.max_payout ? money(l.max_payout) : "No cap listed"}</strong></div>
          <div className="row between"><span className="muted">Payout window</span><strong>{l.payout_window_days ? `${l.payout_window_days} days` : "—"}</strong></div>
          <div className="row between"><span className="muted">Budget</span><strong>{l.budget_left !== null ? `$${Math.round(l.budget_left).toLocaleString()} of $${Math.round(l.budget_total ?? 0).toLocaleString()}` : "—"}</strong></div>
          <div className="row between"><span className="muted">Audience rule</span><strong>{l.audience ?? "None listed"}</strong></div>
        </section>
      )}
      {tab === "why" && (
        <section className="card stack" aria-label="Why this rank">
          {r.reasons.map((x) => <p key={x} className="small">• {x}</p>)}
          {r.modelled && <p className="small muted">Chance the clip is approved {pct(r.p_approve)} · budget lasts through payout {pct(r.p_budget)} · share of your views that count {pct(r.geo_share)}.</p>}
          {(l.verdicts ?? []).map((v: any) => <div key={v.key} className="row between small"><span className="muted">{v.label}</span><span>{v.verdict}{v.fact ? ` · ${v.fact}` : ""}</span></div>)}
        </section>
      )}
      <div className="row wrap">
        {(l.brief_url || l.page_url) && <a className="btn" href={l.brief_url || l.page_url} target="_blank" rel="noreferrer">Open on the marketplace</a>}
      </div>
      <p className="small muted">Campaign data: ClippingAlpha (clippingalpha.com), CC BY 4.0. The marketplace page is the source of truth.</p>
    </div>
  );
}
