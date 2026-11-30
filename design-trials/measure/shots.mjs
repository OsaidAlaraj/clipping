import { chromium } from "playwright-core";
const b = await chromium.launch({ channel: "msedge" });
for (const [n, base] of [["shadcn","http://127.0.0.1:3101"],["mantine","http://127.0.0.1:3102"]]) for (const l of ["en","ar"]) {
  const p = await b.newPage({ viewport: { width: 430, height: 1000 } });
  await p.goto(`${base}/${l}`); await p.waitForTimeout(800);
  await p.getByRole("tab").nth(2).click(); await p.waitForTimeout(400);
  await p.screenshot({ path: `../results/${n}-${l}-review.png` });
  await p.close();
}
await b.close();
