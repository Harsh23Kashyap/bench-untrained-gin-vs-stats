import "./base.css";
import "./site.css";
import { loadData, type StudyData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { Playback, reducedMotion } from "./playback";
import { downloadJson } from "./export";

interface Case { graph: number; label: number; group: string; nodes: number; mean_degree: number; hist: number[]; correct: Record<string, number[]> }
interface Block { n_graphs: number; arms: string[]; helped_total: number; hurt_total: number; cases: Case[] }
interface Primary { diff_pts: number; ci95: [number, number]; per_seed_diff: number[] }

const PREFS_KEY = "gcl-untrained-baselines-prefs";
const ARM_NAMES: Record<string, string> = { stats: "Statistics", stats_gin: "Statistics plus GIN", gin: "GIN", gin_mean: "GIN, mean pooling" };
const SVG = "http://www.w3.org/2000/svg";

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;

let data: StudyData;
let dataset = "PROTEINS";
let selected = 0;
let compareWith = -1;
let shownSeed = -1;
let playback: Playback | undefined;

const fmt = (v: number, d = 2) => v.toFixed(d);
const blocks = () => data.datasets as Record<string, Block>;

function el<K extends keyof HTMLElementTagNameMap>(tag: K, cls?: string, text?: string): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function svgEl(tag: string, attrs: Record<string, string | number>): SVGElement {
  const e = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  return e;
}

// The signature: degree strip (the statistics vector) beside the arm-by-seed correctness grid.
function strip(ds: string, c: Case, upToSeed: number, where: string): HTMLElement {
  const box = el("div", "strip");
  const head = el("p", "strip-head");
  head.append(el("span", "mono", `${ds} graph ${c.graph}`), el("span", "strip-sub", `Class ${c.label}, ${c.group === "gin helped" ? "the GIN arm helped" : "the GIN arm hurt"}`));
  box.append(head);
  const body = el("div", "strip-body");
  const hist = svgEl("svg", { viewBox: "0 0 110 64", class: "hist", role: "img", "aria-label": `Degree histogram: ${c.hist.map((h) => Math.round(h * 100) + "%").join(", ")} of nodes in bins 1 to 5` });
  hist.append(svgEl("line", { x1: 0, y1: 56, x2: 110, y2: 56, class: "axis" }));
  c.hist.forEach((h, i) => hist.append(svgEl("rect", { x: 4 + i * 21, y: 56 - Math.max(h * 52, h > 0 ? 1.5 : 0), width: 16, height: Math.max(h * 52, h > 0 ? 1.5 : 0), class: "bar" })));
  const histWrap = el("div", "hist-wrap");
  histWrap.append(hist);
  const facts = el("dl", "pair-list facts");
  for (const [k, v] of [["Nodes", String(c.nodes)], ["Mean degree", fmt(c.mean_degree)], ["Degree bins", c.hist.map((h) => fmt(h)).join("  ")]]) {
    facts.append(el("dt", "", k), el("dd", "mono", v));
  }
  histWrap.append(facts);
  const table = el("table", "seeds");
  const cap = el("caption", "", "Correct on seed (filled) or wrong (open)");
  table.append(cap);
  const hr = el("tr");
  hr.append(el("th", "", "Arm"));
  for (let s = 0; s < 5; s++) { const th = el("th", "mono", String(s)); th.setAttribute("scope", "col"); hr.append(th); }
  hr.append(el("th", "", "Total"));
  table.append(hr);
  for (const arm of Object.keys(c.correct)) {
    const tr = el("tr", arm === "stats_gin" ? "accent-row" : "");
    const th = el("th", "", ARM_NAMES[arm]);
    th.setAttribute("scope", "row");
    tr.append(th);
    c.correct[arm].forEach((ok, s) => {
      const td = el("td", "cell");
      const visible = upToSeed < 0 || s <= upToSeed;
      td.dataset.state = visible ? (ok ? "right" : "wrong") : "hidden";
      td.setAttribute("aria-label", visible ? (ok ? "correct" : "wrong") : "not shown yet");
      td.append(el("span", "dot"));
      tr.append(td);
    });
    const shown = c.correct[arm].filter((_, s) => upToSeed < 0 || s <= upToSeed);
    tr.append(el("td", "mono", `${shown.reduce((a, b) => a + b, 0)} of ${shown.length}`));
    table.append(tr);
  }
  const tableWrap = el("div", "scroll-region seeds-wrap");
  tableWrap.setAttribute("role", "region");
  tableWrap.setAttribute("aria-label", `Seed grid, ${where}, ${ds} graph ${c.graph}`);
  tableWrap.tabIndex = 0;
  tableWrap.append(table);
  body.append(histWrap, tableWrap);
  box.append(body);
  return box;
}

function renderCases(): void {
  const block = blocks()[dataset];
  const list = document.querySelector<HTMLUListElement>("#cases")!;
  list.replaceChildren();
  block.cases.forEach((c, i) => {
    const li = el("li");
    const b = el("button", "case");
    b.type = "button";
    b.dataset.graph = String(c.graph);
    b.setAttribute("aria-pressed", String(i === selected));
    b.append(el("span", "mono", `graph ${c.graph}`), el("span", "case-group", c.group === "gin helped" ? "GIN helped" : "GIN hurt"));
    b.addEventListener("click", () => { selected = i; compareWith = -1; shownSeed = -1; playback?.reset(); renderAll(); });
    li.append(b);
    list.append(li);
  });
  document.querySelector("#bench-hint")!.textContent =
    `${block.helped_total} of ${block.n_graphs.toLocaleString("en-US")} graphs were right with the GIN added and wrong without it on at least 4 of 5 seeds; ${block.hurt_total} went the other way. The list shows the first 8 of each.`;
}

function renderEvidence(): void {
  const block = blocks()[dataset];
  const c = block.cases[selected];
  document.querySelector("#case-title")!.textContent = `Selected: ${dataset} graph ${c.graph}`;
  document.querySelector("#case-strip")!.replaceChildren(strip(dataset, c, shownSeed, "selected graph"));
  const sel = document.querySelector<HTMLSelectElement>("#compare")!;
  sel.replaceChildren(new Option("no second graph", "-1"));
  block.cases.forEach((o, i) => { if (i !== selected) sel.append(new Option(`graph ${o.graph} (${o.group === "gin helped" ? "GIN helped" : "GIN hurt"})`, String(i))); });
  sel.value = String(compareWith);
  const cmp = document.querySelector("#compare-strip")!;
  cmp.replaceChildren(compareWith >= 0 ? strip(dataset, block.cases[compareWith], -1, "second graph") : el("p", "small", "Pick a second graph to set its strip beside this one."));
}

function renderChart(): void {
  const prim = data.primary as Record<string, Primary>;
  const wrap = document.querySelector<HTMLElement>("#chart")!;
  // Draw at the container's own pixel width so text stays 12px and every label stays inside the frame on a phone.
  const avail = Math.round(wrap.clientWidth || 640);
  const w = Math.max(280, Math.min(640, avail));
  const narrow = w < 520;
  const rowH = narrow ? 84 : 64, top = narrow ? 36 : 16, left = narrow ? 12 : 120, right = narrow ? 12 : 24, h = top + rowH * 2 + 32;
  const lo = -2, hi = 11;
  const x = (v: number) => left + ((v - lo) / (hi - lo)) * (w - left - right);
  const svg = svgEl("svg", { viewBox: `0 0 ${w} ${h}`, width: w, height: h, role: "img", "aria-label": "PROTEINS +3.61, CI +1.33 to +5.89; IMDB-BINARY +6.88, CI +4.26 to +9.50; tie margin 3.0 points" });
  svg.append(svgEl("rect", { x: x(lo), y: top - 8, width: x(3) - x(lo), height: rowH * 2, class: "band" }));
  svg.append(svgEl("line", { x1: x(0), y1: top - 8, x2: x(0), y2: top + rowH * 2 - 8, class: "zero" }));
  const label = (t: string, xx: number, yy: number, cls = "tick", anchor = "middle") => { const e = svgEl("text", { x: xx, y: yy, class: cls, "text-anchor": anchor }); e.textContent = t; svg.append(e); };
  label("0", x(0), h - 8);
  label("+3.0 margin", x(3), h - 8);
  const shown = { PROTEINS: ["+3.61", "+1.33", "+5.89"], "IMDB-BINARY": ["+6.88", "+4.26", "+9.50"] } as Record<string, string[]>;
  Object.entries(prim).forEach(([ds, p], r) => {
    const cy = top + r * rowH + rowH / 2 - 8;
    const text = `${shown[ds][0]} [${shown[ds][1]}, ${shown[ds][2]}]`;
    if (narrow) {
      // Phone: dataset name and value share one line above the interval, value anchored to the right edge.
      label(ds, left, cy - 18, "rowlab", "start");
      label(text, w - right, cy - 18, "vlab", "end");
    } else {
      label(ds, 8, cy + 4, "rowlab", "start");
      label(text, x(p.ci95[1]) - 4, cy - 10, "vlab", "end");
    }
    p.per_seed_diff.forEach((d) => svg.append(svgEl("circle", { cx: x(d), cy: cy + 14, r: 3, class: "seed" })));
    svg.append(svgEl("line", { x1: x(p.ci95[0]), y1: cy, x2: x(p.ci95[1]), y2: cy, class: ds === dataset ? "ci on" : "ci" }));
    svg.append(svgEl("circle", { cx: x(p.diff_pts), cy, r: 5, class: ds === dataset ? "pt on" : "pt" }));
  });
  const region = el("div", "scroll-region");
  region.setAttribute("role", "region");
  region.setAttribute("aria-label", "Interval chart");
  region.tabIndex = 0;
  region.append(svg);
  const note = el("p", "small", "Small dots below each interval are the 5 per-seed differences.");
  wrap.replaceChildren(region, note);
  wrap.dataset.width = String(w);
}

function renderClaims(): void {
  const byId = Object.fromEntries(data.claims.map((c) => [c.id, c.text]));
  document.querySelectorAll<HTMLElement>("[data-claim]").forEach((li) => { li.textContent = byId[li.dataset.claim!] ?? ""; });
}

function renderLead(): void {
  const block = blocks().PROTEINS;
  document.querySelector("#lead-strip")!.replaceChildren(strip("PROTEINS", block.cases[0], -1, "saved example"));
}

function renderAll(): void {
  renderCases();
  renderEvidence();
  renderChart();
}

function setupControls(): void {
  document.querySelectorAll<HTMLInputElement>("input[name=dataset]").forEach((r) => {
    r.checked = r.value === dataset;
    r.addEventListener("change", () => {
      if (!r.checked) return;
      dataset = r.value; selected = 0; compareWith = -1; shownSeed = -1; playback?.reset();
      writePrefs(PREFS_KEY, { dataset });
      renderAll();
    });
  });
  document.querySelector<HTMLSelectElement>("#compare")!.addEventListener("change", (e) => { compareWith = Number((e.target as HTMLSelectElement).value); renderEvidence(); });
  document.querySelector("#open-case")!.addEventListener("click", () => {
    dataset = "PROTEINS"; selected = 0; compareWith = -1;
    document.querySelector<HTMLInputElement>("input[value=PROTEINS]")!.checked = true;
    renderAll();
  });
  const play = document.querySelector<HTMLButtonElement>("#play")!;
  const playstate = document.querySelector<HTMLElement>("#playstate")!;
  if (reducedMotion.matches) { play.hidden = true; playstate.textContent = "all seeds shown"; }
  playback = new Playback(5, 700, (i) => { shownSeed = i; renderEvidence(); }, (s) => {
    playstate.textContent = s;
    play.textContent = s === "playing" ? "Pause" : "Step through the seeds";
    if (s === "done") shownSeed = -1;
  });
  play.addEventListener("click", () => {
    if (play.textContent === "Pause") { playback!.pause(); return; }
    if (shownSeed < 0) playback!.jump(0);
    playback!.play();
  });
  document.querySelector("#export")!.addEventListener("click", () => {
    const block = blocks()[dataset];
    const c = block.cases[selected];
    const other = compareWith >= 0 ? block.cases[compareWith] : null;
    downloadJson(`gcl-untrained-case-${dataset.toLowerCase()}-${c.graph}.json`, { dataset, case: c, compared_with: other }, data, ["C1", "C2", "C3"]);
  });
}

function render(d: StudyData): void {
  data = d;
  const prefs = readPrefs(PREFS_KEY, { dataset: "PROTEINS" });
  dataset = typeof prefs.dataset === "string" && prefs.dataset in blocks() ? prefs.dataset : "PROTEINS";
  renderClaims();
  renderLead();
  setupControls();
  renderAll();
  let lastW = 0;
  new ResizeObserver(() => {
    const cw = Math.round(document.querySelector<HTMLElement>("#chart")!.clientWidth);
    if (Math.abs(cw - lastW) < 2) return;
    lastW = cw;
    renderChart();
  }).observe(document.querySelector<HTMLElement>("#chart")!);
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const d = await loadData();
    if (!d.datasets || !d.primary) throw new Error("unexpected data shape");
    render(d);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results loaded";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();
