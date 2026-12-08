// Phone-width text-visibility check. Serves website/dist, opens it at 390 x 844 and fails if any
// text inside a scroll region, the seed grids or the interval chart is cut off at 100% text size.
// The general QA runner lets content scroll inside a named region; this check does not, because a
// clipped number on the first phone screen is a wrong reading of the result.
// Usage: node website/tools/check_phone_text.mjs <package_dir>
import { chromium } from "../../toolkit/qa/node_modules/playwright/index.mjs";
import http from "node:http";
import fs from "node:fs";
import path from "node:path";

const pkg = path.resolve(process.argv[2] || ".");
const dist = path.join(pkg, "website", "dist");
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json" };
const server = http.createServer((req, res) => {
  let rel = decodeURIComponent(new URL(req.url, "http://x").pathname).replace(/^\//, "") || "index.html";
  const file = path.join(dist, rel);
  if (!file.startsWith(dist) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream" });
  res.end(fs.readFileSync(file));
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const home = `http://127.0.0.1:${server.address().port}/`;

const checks = [];
const record = (name, ok, detail = "") => { checks.push({ name, ok: !!ok, detail }); console.log(`${ok ? "ok  " : "FAIL"} ${name}${detail ? " : " + detail : ""}`); };

const measure = (page) => page.evaluate(() => {
  const out = { regions: [], cells: [], svgText: [], strings: {} };
  for (const r of document.querySelectorAll("[role=region].scroll-region")) {
    out.regions.push({ label: r.getAttribute("aria-label"), scrollWidth: r.scrollWidth, clientWidth: r.clientWidth });
  }
  for (const wrap of document.querySelectorAll(".seeds-wrap")) {
    const box = wrap.getBoundingClientRect();
    for (const c of wrap.querySelectorAll("th, td")) {
      const r = c.getBoundingClientRect();
      if (r.right > box.right + 1 || r.left < box.left - 1) out.cells.push({ grid: wrap.getAttribute("aria-label"), text: c.textContent, right: r.right, boxRight: box.right });
    }
  }
  for (const svg of document.querySelectorAll("#chart svg")) {
    const region = svg.closest(".scroll-region").getBoundingClientRect();
    for (const t of svg.querySelectorAll("text, line, circle")) {
      const r = t.getBoundingClientRect();
      if (r.right > region.right + 1 || r.left < region.left - 1) out.svgText.push({ tag: t.tagName, text: t.textContent, left: r.left, right: r.right, regionRight: region.right });
    }
  }
  // Rendered text the reader must see in full: each Total cell and each chart value label.
  out.strings.totals = [...document.querySelectorAll(".seeds tr td.mono")].map((td) => td.textContent);
  out.strings.chart = [...document.querySelectorAll("#chart text.vlab")].map((t) => t.textContent);
  return out;
});

const browser = await chromium.launch({ channel: "chrome", headless: true });
for (const scheme of ["light", "dark"]) {
  for (const ds of ["PROTEINS", "IMDB-BINARY"]) {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    const page = await context.newPage();
    await page.goto(home, { waitUntil: "domcontentloaded" });
    await page.waitForSelector("#app[data-ready]", { state: "attached", timeout: 15000 });
    if (ds !== "PROTEINS") await page.click(`input[value=${ds}]`);
    await page.click("#cases li:nth-child(9) button");
    await page.selectOption("#compare", "0");
    await page.waitForTimeout(300);
    const m = await measure(page);
    const tag = `390px ${scheme} ${ds}`;
    const hidden = m.regions.filter((r) => r.scrollWidth > r.clientWidth + 1);
    record(`${tag}: no scroll region hides content (${m.regions.length} regions)`, hidden.length === 0, JSON.stringify(hidden));
    record(`${tag}: every seed-grid cell inside its card`, m.cells.length === 0, JSON.stringify(m.cells.slice(0, 3)));
    record(`${tag}: every chart label and interval inside the frame`, m.svgText.length === 0, JSON.stringify(m.svgText.slice(0, 3)));
    // Selecting a graph resets the seed step-through to seed 0, so its grid reads "N of 1"; both forms must be whole.
    const totalsOk = m.strings.totals.length > 0 && m.strings.totals.every((t) => /^\d of [1-5]$/.test(t));
    record(`${tag}: ${m.strings.totals.length} Total cells read in full as "N of M"`, totalsOk, m.strings.totals.join(" | "));
    record(`${tag}: chart labels read in full`, m.strings.chart.includes("+3.61 [+1.33, +5.89]") && m.strings.chart.includes("+6.88 [+4.26, +9.50]"), m.strings.chart.join(" | "));
    await page.screenshot({ path: path.join(pkg, "qa", "screenshots", `phone-text-${scheme}-${ds.toLowerCase()}.png`), fullPage: true });
    await context.close();
  }
}
await browser.close();
server.close();
const passed = checks.filter((c) => c.ok).length;
fs.writeFileSync(path.join(pkg, "qa", "phone-text-check.json"), JSON.stringify({ viewport: "390x844", text_scale: "100%", passed, total: checks.length, ok: passed === checks.length, checks }, null, 1));
console.log(`${passed} of ${checks.length} phone text checks passed`);
process.exit(passed === checks.length ? 0 : 1);
