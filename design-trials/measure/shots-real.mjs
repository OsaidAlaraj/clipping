// Screenshots of the real app (production build) with the API mocked in the browser, phone size, English and Arabic.
// Usage: node shots-real.mjs <baseUrl> <outDir>
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_CORE || "L:/Projects/Clipping/.claude/worktrees/r1-design-research-48d7b2/design-trials/measure/node_modules/playwright-core");
const [base = "http://127.0.0.1:3107", out = "L:/Projects/Clipping/.scratch/f1/shots"] = process.argv.slice(2);
const SAMPLE = "L:/Projects/Clipping/.claude/worktrees/r1-design-research-48d7b2/design-trials/mantine/public/sample.mp4";
const video = fs.readFileSync(SAMPLE);
fs.mkdirSync(out, { recursive: true });

const card = (id, name, extra = {}) => ({ id, name, status: "approved", status_reason: null, marketplace: "Content Rewards", niche: "gaming", rate_per_1k: 2, fee_known: true, est_net_rate_per_1k: 1.8,
  budget_left_pct: 62, hours_to_deadline: 300, compliance_status: "pass", platforms: ["tiktok"], clips_ready: 0, unclear_fields: [], ...extra });
const home = { stories: [], today: { hours_logged: 1.5, hours_cap: 5, clips_accepted: 4, posts_done: 1, posts_due: 2, to_review: 6 },
  net_per_hour: { this_week: { with_pending_per_hour: 31.2, paid_usd: 0, hours: 4 }, month_to_date: { with_pending_per_hour: 20, paid_usd: "86.40", hours: 9 }, confidence: "low" },
  attention: [{ id: "a1", severity: "warn", message: "Joey x Streetbike Tommy: the fetch source step failed." }],
  campaigns: [card("a1", "Joey x Streetbike Tommy Jet Ski Backflip", { clips_ready: 6 }), card("a2", "Founders Table", { status: "pending_approval", clips_ready: 0 }), card("a3", "AWWAL MARRA", { status: "paused" }), card("pr", "Practice · My first video", { is_practice: true, clips_ready: 9 })],
  kill_switch: { active: false } };
const clip = (n) => ({ id: `c${n}`, status: "ready_for_review", campaign_id: "a1", campaign_name: "Joey x Streetbike Tommy", account_handle: "own_tt", platform: "tiktok", language: "en", duration_s: 13.4, compliance_status: "pass",
  compliance_report: null, priority_reason: "Top-paying campaign", caption_text: `Caption ${n} #ad`, hashtags: [], mentions: [], video_url: `/api/media/c${n}.mp4`, hook_text: `Hook ${n}`, hooks: [], park_reason: null, deadline: null, due_at: null,
  rate_per_1k: 2, max_payout_per_clip: 100, render_meta: {}, start_s: 5, end_s: 18, moment_reason: "A story with a clear payoff", post_targets: [], quality: null });
const spec = { version: 1, warnings: [], blocking: [], links: [{ url: "https://drive.google.com/file/d/abc", text: "FOOTAGE", kind: "footage", fetch: { status: "fetched", note: "" } }], items: [
  { id: "i1", layer: "payout", key: "payout.model", value: "cpm", source_quote: "CPM campaign", confidence: 0.9, status: "stated", origin: "rule" },
  { id: "i2", layer: "payout", key: "payout.rate_per_1k", value: 2, source_quote: "$2.00 / 1K views", confidence: 0.9, status: "stated", origin: "rule" },
  { id: "i3", layer: "payout", key: "payout.budget_total", value: 2500, source_quote: "Total budget $2,500", confidence: 0.9, status: "stated", origin: "rule" },
  { id: "i4", layer: "platforms", key: "platforms.allowed", value: ["instagram"], source_quote: "Instagram Reels only", confidence: 0.9, status: "stated", origin: "rule" },
  { id: "i5", layer: "audience", key: "audience.language", value: null, source_quote: null, confidence: 0, status: "unclear", origin: "rule" },
  { id: "i6", layer: "length", key: "length.min_s", value: 30, source_quote: "30 seconds", confidence: 0.9, status: "stated", origin: "rule" },
  { id: "i7", layer: "length", key: "length.max_s", value: 60, source_quote: "max 60", confidence: 0.9, status: "stated", origin: "rule" },
  { id: "i8", layer: "content", key: "content.forbidden", value: "No purchased views or bots", source_quote: "No bots", confidence: 0.9, status: "stated", origin: "rule" }] };
const settings = [
  { key: "hours_cap_per_day", value: 5, default: 5, min: 1, max: 8, allowed: null, scope: "operator" }, { key: "session_length_min", value: 40, default: 25, min: 10, max: 60, allowed: null, scope: "operator" },
  { key: "undo_window_s", value: 10, default: 10, min: 5, max: 30, allowed: null, scope: "operator" }, { key: "pay_per_clip_display", value: "summary", default: "summary", min: null, max: null, allowed: ["card", "summary", "off"], scope: "operator" }];

const routes = {
  "/api/home": home, "/api/counts": { to_review: 6, alerts: 1 }, "/api/progress": { active: false, items: [] }, "/api/alerts": { alerts: [
    { id: "a1", type: "x", severity: "warn", entity_type: "campaigns", entity_id: "a1", message: "Joey x Streetbike Tommy: the fetch source step failed.", created_at: "2026-11-30T03:10:00Z" },
    { id: "a2", type: "x", severity: "warn", entity_type: "campaigns", entity_id: "a1", message: "Joey x Streetbike Tommy: the fetch source step failed.", created_at: "2026-11-30T03:03:00Z" }] },
  "/api/feed": { clips: Array.from({ length: 6 }, (_, i) => clip(i + 1)), kill_switch: false, filtered: [], undo_window_s: 10, session_length_min: 25, pay_per_clip_display: "summary" },
  "/api/sessions": { id: "s1", resume_position: null }, "/api/settings": { settings, kill_switch: { active: false, reason: null } }, "/api/reference": { adapters: [], accounts: [], categories: [], marketplaces: [] },
  "/api/campaigns/a1": { campaign: { id: "a1", name: "Joey x Streetbike Tommy Jet Ski Backflip", status: "pending_approval", status_reason: null }, version: { version_no: 1, compliance_status: "review", hard_blocks: [], unclear_fields: [], fee_pct: 10,
    rules_json: { spec, payout: {}, platforms_allowed: ["instagram"], content_rules: [] } }, sources: [] },
  "/api/campaigns/a1/brand-assets": { assets: [] },
};

for (const scheme of ["light", "dark"]) for (const lang of ["en", "ar"]) {
  const browser = await chromium.launch({ channel: "msedge" });
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true, serviceWorkers: "block" });
  await ctx.addInitScript((l) => { try { localStorage.setItem("clipping_lang", l[0]); localStorage.setItem("clipping_theme", l[1]); } catch {} }, [lang, scheme]);
  const page = await ctx.newPage();
  await page.route("**/api/**", (route) => {
    const url = new URL(route.request().url());
    if (url.pathname.endsWith(".mp4")) return route.fulfill({ status: 200, contentType: "video/mp4", body: video });
    const body = routes[url.pathname] ?? {};
    return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });
  for (const [name, p] of [["home", "/"], ["campaigns", "/campaigns"], ["campaign", "/campaign?id=a1"], ["alerts", "/alerts"], ["settings", "/settings"], ["review", "/review"]]) {
    await page.goto(base + p, { waitUntil: "load" });
    await page.waitForTimeout(name === "review" ? 2500 : 1200);
    await page.screenshot({ path: path.join(out, `${scheme}-${lang}-${name}.png`) });
    if (name === "review") {
      await page.getByRole("button", { name: /More about this clip|المزيد عن هذا المقطع/ }).click();
      await page.waitForTimeout(400);
      await page.screenshot({ path: path.join(out, `${scheme}-${lang}-review-menu.png`) });
    }
  }
  await browser.close();
}
console.log("shots in", out);
