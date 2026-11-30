// The smoothness gate on the REAL app (run.mjs method, production build, phone viewport, real touch swipes, rAF deltas).
// Usage: node feed-real.mjs <label> <baseUrl> [runs=3]
//   e.g. NEXT_DIST_DIR=.next-f1 next start -p 3105  then  node feed-real.mjs after http://127.0.0.1:3105
// The API is mocked in the browser (page.route): 40 clips that all play the same 540x960 sample, every other call answers {}.
// Nothing reaches the owner's running backend, so swiping (skip, accept) cannot change his real clips.
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_CORE || "L:/Projects/Clipping/.claude/worktrees/r1-design-research-48d7b2/design-trials/measure/node_modules/playwright-core");
const [label = "run", base = "http://127.0.0.1:3105", runsArg = "3"] = process.argv.slice(2);
const SAMPLE = process.env.SAMPLE_MP4 || "L:/Projects/Clipping/.claude/worktrees/r1-design-research-48d7b2/design-trials/mantine/public/sample.mp4";
const SWIPES = 24, RUNS = Number(runsArg);
const q = (a, p) => { const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(p * s.length))]; };
const video = fs.readFileSync(SAMPLE);

const clip = (n) => ({
  id: `c${n}`, status: "ready_for_review", campaign_id: "camp-1", campaign_name: "Joey x Streetbike Tommy", account_handle: "own_tt", platform: "tiktok", language: "en", duration_s: 13.4,
  compliance_status: "pass", compliance_report: null, priority_reason: "Top-paying campaign", caption_text: `Caption for clip c${n} #ad`, hashtags: ["#ad"], mentions: [],
  video_url: `/api/media/c${n}.mp4?exp=1&sig=x`, hook_text: `Hook for c${n}`, hooks: [{ id: `h${n}`, text: `Hook for c${n}`, hook_type: "question", chosen: true, rank: 1, score: 0.9 }],
  park_reason: null, deadline: null, due_at: null, rate_per_1k: 1.5, max_payout_per_clip: 150, render_meta: { hook_id: `h${n}` }, start_s: 5, end_s: 18.4,
  moment_reason: "A story with a clear payoff", post_targets: [], quality: null,
});
const feed = { clips: Array.from({ length: 40 }, (_, i) => clip(i + 1)), kill_switch: false, filtered: [], undo_window_s: 10, session_length_min: 25, pay_per_clip_display: "summary" };

async function newPage(browser, lang, cpu) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true, serviceWorkers: "block" });
  await ctx.addInitScript((l) => { try { localStorage.setItem("clipping_lang", l); } catch {} }, lang);
  const page = await ctx.newPage();
  await page.route("**/api/**", (route) => {
    const url = new URL(route.request().url());
    const json = (body) => route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
    if (url.pathname.endsWith(".mp4")) return route.fulfill({ status: 200, contentType: "video/mp4", body: video });
    if (url.pathname === "/api/feed") return json(feed);
    if (url.pathname === "/api/sessions") return json({ id: "s1", resume_position: null });
    if (url.pathname === "/api/counts") return json({ to_review: 40, alerts: 0 });
    return json({});
  });
  const cdp = await ctx.newCDPSession(page);
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: cpu });
  return { ctx, page, cdp };
}

async function swipeUp(cdp) {
  const t = (type, y) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: type === "touchEnd" ? [] : [{ x: 195, y }] });
  await t("touchStart", 700);
  for (let k = 1; k <= 12; k++) { await t("touchMove", 700 - k * 40); await new Promise((r) => setTimeout(r, 16)); }
  await t("touchEnd", 0);
}

const current = (page) => page.evaluate(() => {
  const el = document.querySelector('[data-testid="clip-card"]');
  return el?.getAttribute("data-clip") || el?.querySelector(".caption")?.textContent || el?.textContent?.slice(0, 40) || "";
});

async function once(browser, lang, cpu) {
  const { ctx, page, cdp } = await newPage(browser, lang, cpu);
  await page.goto(`${base}/review`, { waitUntil: "load" });
  await page.waitForSelector('[data-testid="clip-card"]', { timeout: 20000 });
  await page.waitForTimeout(2500);
  const kb = await page.evaluate(() => Math.round(performance.getEntriesByType("resource").filter((r) => r.name.endsWith(".js")).reduce((s, r) => s + (r.decodedBodySize || 0), 0) / 1024));
  await page.evaluate(() => {
    window.__f = []; window.__lt = 0; let last = performance.now();
    new PerformanceObserver((l) => l.getEntries().forEach((e) => (window.__lt += e.duration))).observe({ entryTypes: ["longtask"] });
    const loop = (n) => { window.__f.push(n - last); last = n; requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  });
  const seen = new Set([await current(page)]);
  for (let i = 0; i < SWIPES; i++) {
    await swipeUp(cdp);
    await page.waitForTimeout(600);
    seen.add(await current(page));
  }
  const r = await page.evaluate(() => ({ f: window.__f.slice(5), lt: window.__lt }));
  await ctx.close();
  const f = r.f;
  return { frames: f.length, p50: q(f, 0.5), p95: q(f, 0.95), p99: q(f, 0.99), max: Math.max(...f), over25: f.filter((x) => x > 25).length, over50: f.filter((x) => x > 50).length, longTaskMs: Math.round(r.lt), cardsSeen: seen.size, jsKB: kb };
}

const browser = await chromium.launch({ channel: "msedge", args: ["--autoplay-policy=no-user-gesture-required"] });
const out = {};
for (const cpu of [1, 4]) for (const lang of ["en", "ar"]) {
  const runs = [];
  for (let i = 0; i < (lang === "ar" ? 1 : RUNS); i++) runs.push(await once(browser, lang, cpu));
  out[`${label}|${lang}|cpu${cpu}x`] = runs;
  console.log(label, lang, `cpu${cpu}x`, JSON.stringify(runs.map((r) => ({ p50: +r.p50.toFixed(1), p95: +r.p95.toFixed(1), p99: +r.p99.toFixed(1), max: +r.max.toFixed(0), o25: r.over25, o50: r.over50, lt: r.longTaskMs, cards: r.cardsSeen, js: r.jsKB }))));
}
await browser.close();
const dir = path.resolve(import.meta.dirname, "../results");
fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(path.join(dir, `feed-real-${label}.json`), JSON.stringify(out, null, 1));
