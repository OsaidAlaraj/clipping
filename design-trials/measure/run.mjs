// Usage: node run.mjs  (servers must be up: shadcn :3101, mantine :3102, production builds)
import { chromium } from "playwright-core";
import fs from "node:fs";

const targets = { shadcn: "http://127.0.0.1:3101", mantine: "http://127.0.0.1:3102" };
const SWIPES = 24, RUNS = 3;
const q = (a, p) => { const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(p * s.length))]; };

async function swipe(cdp) {
  const t = (type, y) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: type === "touchEnd" ? [] : [{ x: 195, y }] });
  await t("touchStart", 700);
  for (let k = 1; k <= 12; k++) { await t("touchMove", 700 - k * 40); await new Promise((r) => setTimeout(r, 16)); }
  await t("touchEnd", 0);
}
async function once(browser, base, lang, cpu) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  const cdp = await ctx.newCDPSession(page);
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: cpu });
  await page.goto(`${base}/${lang}/feed`, { waitUntil: "load" });
  await page.waitForTimeout(2500);
  const kb = await page.evaluate(() => Math.round(performance.getEntriesByType("resource").filter((r) => r.name.endsWith(".js")).reduce((s, r) => s + (r.decodedBodySize || 0), 0) / 1024));
  await page.evaluate(() => {
    window.__f = []; window.__lt = 0; let last = performance.now();
    new PerformanceObserver((l) => l.getEntries().forEach((e) => (window.__lt += e.duration))).observe({ entryTypes: ["longtask"] });
    const loop = (n) => { window.__f.push(n - last); last = n; requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  });
  for (let i = 0; i < SWIPES; i++) {
    await swipe(cdp);
    await page.waitForTimeout(600);
  }
  const r = await page.evaluate(() => ({ f: window.__f.slice(5), lt: window.__lt, top: document.getElementById("feed").scrollTop, h: innerHeight }));
  await ctx.close();
  const f = r.f;
  return { frames: f.length, p50: q(f, .5), p95: q(f, .95), p99: q(f, .99), max: Math.max(...f), over25: f.filter((x) => x > 25).length, over50: f.filter((x) => x > 50).length, longTaskMs: Math.round(r.lt), scrolledCards: +(r.top / r.h).toFixed(1), jsKB: kb };
}

const browser = await chromium.launch({ channel: "msedge", args: ["--autoplay-policy=no-user-gesture-required"] });
const out = {};
for (const cpu of [1, 4]) for (const lang of ["en", "ar"]) for (const [name, base] of Object.entries(targets)) {
  const runs = [];
  for (let i = 0; i < (lang === "ar" ? 1 : RUNS); i++) runs.push(await once(browser, base, lang, cpu));
  out[`${name}|${lang}|cpu${cpu}x`] = runs;
  console.log(name, lang, `cpu${cpu}x`, JSON.stringify(runs.map((r) => ({ p50: +r.p50.toFixed(1), p95: +r.p95.toFixed(1), p99: +r.p99.toFixed(1), max: +r.max.toFixed(0), o25: r.over25, o50: r.over50, lt: r.longTaskMs, cards: r.scrolledCards, js: r.jsKB }))));
}
await browser.close();
fs.mkdirSync("../results", { recursive: true });
fs.writeFileSync("../results/smoothness.json", JSON.stringify(out, null, 1));
