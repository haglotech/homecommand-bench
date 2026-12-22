/* HomeCommand Bench: charts, filters, comparison and sentence browser. Plain JavaScript, no dependencies, no tracking.
   All numbers come from data/bench.js, which tools/build_site.py writes from results/. */
(() => {
"use strict";
const HCB = window.HCB, D = document, body = D.body, root = body.dataset.root, lang = D.documentElement.lang;
if (!HCB) return;
const SYS = HCB.systems, SCEN = HCB.scen, t = HCB.text[lang], LAB = HCB.labels[lang], NAMES = HCB.names[lang];
const INK = "#11161c", SOFT = "#4d5762", FAINT = "#6b7580", LINE = "#dde1e6", BAD = "#c4161c", BLANK = "#eceff2";
const FONT = '"Libre Franklin",system-ui,-apple-system,"Segoe UI",sans-serif';
const $ = (s, el = D) => el.querySelector(s), $$ = (s, el = D) => [...el.querySelectorAll(s)];
const store = { get(k) { try { return sessionStorage.getItem(k); } catch { return null; } }, set(k, v) { try { sessionStorage.setItem(k, v); } catch { /* private mode */ } } };

// ---- numbers and names ----------------------------------------------------------------------------------------------
const num = (x, d = 0) => x.toLocaleString(lang, { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: false });
const dur = ms => ms == null ? "–" : ms >= 1000 ? num(ms / 1000, 1) + "\u00a0s" : num(ms, ms >= 20 ? 0 : 1) + "\u00a0ms";
// 99.6 is not 100: a share that would only round to 0 or 100 keeps one decimal
const share100 = (a, b) => { const v = 100 * a / b, r = Math.round(v); return num(v, (r === 100 && a < b) || (r === 0 && a > 0) ? 1 : 0) + "\u00a0%"; };
const pct = p => !p || !p[1] ? "–" : share100(p[0], p[1]);
const fill = (s, o) => s.replace(/\{(\w+)\}/g, (_, k) => o[k]);
const name = s => NAMES[s][0], short = s => NAMES[s][1], size = s => NAMES[s][2], color = s => SYS[s].color;
const link = p => { const [a, b = ""] = p.split("?"); return root + HCB.paths[lang] + a + (body.dataset.ix === "1" && (!a || a.endsWith("/")) ? "index.html" : "") + (b ? "?" + b : ""); };

// ---- state: test set, scope and chosen systems, kept in the address and for the visit ------------------------------------
const P = new URLSearchParams(location.search);
const st = {
  set: ["en", "de"].includes(P.get("set")) ? P.get("set") : store.get("hc.set." + lang) || lang,
  scope: ["local", "cloud"].includes(P.get("scope")) ? P.get("scope") : "all",
  pick: P.get("systems") ? P.get("systems").split(",").filter(s => SYS[s]) : null,
};
const inScope = s => st.scope === "all" || SYS[s].local === (st.scope === "local");
const visible = s => inScope(s) && (!st.pick || st.pick.includes(s));
const rows = () => HCB.sets[st.set].rows.filter(r => visible(r.s));
const allRows = () => HCB.sets[st.set].rows;
const query = (extra = {}) => {
  const q = new URLSearchParams();
  if (st.set !== lang) q.set("set", st.set);
  if (st.scope !== "all") q.set("scope", st.scope);
  if (st.pick) q.set("systems", st.pick.join(","));
  for (const [k, v] of Object.entries(extra)) v ? q.set(k, v) : q.delete(k);
  const s = q.toString().replace(/%2C/g, ",");
  return s ? "?" + s : "";
};

// ---- small DOM and SVG helpers -----------------------------------------------------------------------------------------
const add = (el, kids) => { for (const k of kids.flat(9)) if (k != null && k !== false) el.append(k); return el; };
const h = (tag, a = {}, ...kids) => {
  const el = D.createElement(tag);
  for (const [k, v] of Object.entries(a)) {
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (k === "style") el.style.cssText = v;
    else if (v === true) el.setAttribute(k, "");
    else if (v != null && v !== false) el.setAttribute(k, v);
  }
  return add(el, kids);
};
const NS = "http://www.w3.org/2000/svg";
const g = (tag, a = {}, ...kids) => {
  const el = D.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(a)) if (v != null) el.setAttribute(k, v);
  return add(el, kids);
};
const svg = (w, hh, label) => g("svg", { viewBox: `0 0 ${w} ${hh}`, width: w, height: hh, role: "img", "aria-label": label, "font-family": FONT, "font-size": 14, fill: INK });
const txt = (x, y, s, a = {}) => g("text", { x, y, ...a }, s);
const line = (x1, y1, x2, y2, a = {}) => g("line", { x1, y1, x2, y2, stroke: LINE, ...a });
const cv = D.createElement("canvas").getContext("2d");
const wide = (s, px = 14, w = 400) => { cv.font = `${w} ${px}px ${FONT}`; return cv.measureText(s).width; };
const barR = (x, y, w, hh, a) => { const r = Math.min(3, w); return g("path", { d: `M${x} ${y}h${w - r}q${r} 0 ${r} ${r}v${hh - 2 * r}q0 ${r} ${-r} ${r}h${r - w}z`, ...a }); };
const barU = (x, y, w, hh, a) => { const r = Math.min(3, hh); return g("path", { d: `M${x} ${y + hh}v${r - hh}q0 ${-r} ${r} ${-r}h${w - 2 * r}q${r} 0 ${r} ${r}v${hh - r}z`, ...a }); };

const tip = h("div", { class: "tip", role: "status" }); tip.hidden = true; body.append(tip);
const showTip = (lines, x, y) => {
  tip.replaceChildren(...lines.map((l, i) => Array.isArray(l) ? h("span", {}, l[0], h("em", {}, l[1])) : i ? h("span", {}, l) : h("b", {}, l)));
  tip.hidden = false;
  const r = tip.getBoundingClientRect();
  tip.style.left = Math.max(8, Math.min(innerWidth - r.width - 8, x + 16)) + "px";
  tip.style.top = (y + 18 + r.height > innerHeight ? y - r.height - 14 : y + 18) + "px";
};
/** Invisible hit area with a tooltip; also reachable with the keyboard. */
const hit = (x, y, w, hh, lines, href) => {
  const el = g("rect", { x, y, width: Math.max(w, 1), height: Math.max(hh, 1), fill: "transparent", tabindex: 0, "aria-label": lines.flat().join(" "), "data-hit": "" });
  el.addEventListener("pointermove", e => showTip(lines, e.clientX, e.clientY));
  el.addEventListener("pointerleave", () => { tip.hidden = true; });
  el.addEventListener("focus", () => { const r = el.getBoundingClientRect(); showTip(lines, r.left + r.width / 2, r.top + r.height / 2); });
  el.addEventListener("blur", () => { tip.hidden = true; });
  if (href) { el.style.cursor = "pointer"; el.addEventListener("click", e => { if (e.pointerType !== "touch") location.href = href; }); el.addEventListener("keydown", e => { if (e.key === "Enter") location.href = href; }); }
  return el;
};
const modelUrl = s => link(`models/${s}/`);

// ---- charts -----------------------------------------------------------------------------------------------------------
/** Columns for the three charts at the top. */
function columns(W, items, o) {
  const H = 340, top = 26, many = items.length > 4, x0 = many ? Math.max(0, ...items.map((d, i) => wide(d.name, 13) * .76 - W / items.length * (i + .5) * .9)) : 0, step = Math.min((W - x0) / items.length, 150), bw = Math.min(step * (many ? .72 : .62), 84);
  const longest = Math.max(...items.map(d => wide(d.name, 13)));
  const foot = many ? Math.min(longest * .69 + 24, 124) : 46, base = H - foot, max = Math.max(o.max || 0, ...items.map(d => d.hi || d.v)) || 1;
  const vs = many ? Math.max(10, Math.min(13, 13 * (step - 5) / Math.max(...items.map(d => wide(d.text, 13, 700))))) : 19;   // value labels never touch
  const s = svg(W, H, o.label), y = v => base - (base - top) * v / max;
  for (const v of o.ticks || []) add(s, [line(x0, y(v), W, y(v), { stroke: "#eceff2" })]);
  items.forEach((d, i) => {
    const cx = x0 + step * (i + .5), hh = base - y(d.v);
    if (d.v > 0) add(s, [barU(cx - bw / 2, y(d.v), bw, Math.max(hh, 1.5), { fill: d.color, "fill-opacity": d.part ? .38 : 1 })]);
    if (d.hi) add(s, [line(cx, y(d.lo), cx, y(d.hi), { stroke: INK, "stroke-width": 1.4 }), line(cx - 5, y(d.hi), cx + 5, y(d.hi), { stroke: INK, "stroke-width": 1.4 }), line(cx - 5, y(d.lo), cx + 5, y(d.lo), { stroke: INK, "stroke-width": 1.4 })]);
    add(s, [txt(cx, y(d.hi || d.v) - 8, d.text, { "text-anchor": "middle", "font-weight": 700, "font-size": vs, "letter-spacing": many ? 0 : "-.02em" })]);
    if (many) add(s, [txt(cx + 5, base + 15, d.name, { "text-anchor": "end", "font-size": 13, fill: SOFT, transform: `rotate(-42 ${cx + 5} ${base + 15})` })]);
    else d.name.split(" · ").forEach((n, k) => add(s, [txt(cx, base + 20 + 17 * k, n, { "text-anchor": "middle", "font-size": 14, fill: k ? FAINT : INK, "font-weight": k ? 400 : 600 })]));
    add(s, [hit(cx - step / 2, 0, step, H, d.tip, d.href)]);
  });
  add(s, [line(x0, base, W, base, { stroke: INK, "stroke-width": 1.2 })]);
  return s;
}

/** Horizontal bars with the 95 % range. */
function hbars(W, items, o) {
  const small = W < 620, left = small ? 0 : Math.min(250, 28 + Math.max(...items.map(d => wide(d.name, 15, 600)))), right = small ? 58 : 76, rh = small ? 58 : 46, top = o.ref ? 30 : 6;
  const max = o.max || Math.max(1, ...items.map(d => d.hi || d.v || 0)), x = v => left + (W - left - right) * v / max;
  const ys = [top]; for (const d of items) ys.push(ys[ys.length - 1] + (d.v == null ? 32 : rh));
  const H = ys[items.length] + (o.ticks ? 28 : 6), s = svg(W, H, o.label);
  for (const v of o.ticks || []) add(s, [line(x(v), top, x(v), H - 26, { stroke: v ? "#eceff2" : LINE }), txt(x(v), H - 8, o.fmt ? o.fmt(v) : v, { "text-anchor": v ? "middle" : "start", "font-size": 13, fill: FAINT })]);
  if (o.ref) add(s, [line(x(o.ref), top - 8, x(o.ref), H - 26, { stroke: FAINT, "stroke-dasharray": "3 4" }), txt(x(o.ref), top - 14, o.refLabel, { "text-anchor": "middle", "font-size": 13, fill: FAINT })]);
  items.forEach((d, i) => {
    const y = ys[i], by = d.v == null ? y + 5 : small ? y + 26 : y + 12, bh = small ? 20 : 22;
    const dim = o.focus && o.focus !== d.s;
    add(s, [txt(0, small && d.v != null ? y + 18 : by + 16, d.name, { "font-size": 15, "font-weight": o.focus === d.s || !o.focus && d.v != null ? 600 : 400, fill: dim || d.v == null ? SOFT : INK })]);
    if (d.v == null) add(s, [txt(small ? W : left, by + 16, d.none, { fill: FAINT, "font-size": 14, "text-anchor": small ? "end" : "start" })]);
    else {
      if (d.v > 0) add(s, [barR(left, by, Math.max(x(d.v) - left, 1.5), bh, { fill: d.color, "fill-opacity": dim ? .32 : d.part ? .38 : 1 })]);
      if (d.hi) add(s, [line(x(d.lo), by + bh / 2, Math.min(x(d.hi), W), by + bh / 2, { stroke: INK, "stroke-width": 1.4 }), line(x(d.lo), by + 6, x(d.lo), by + bh - 6, { stroke: INK, "stroke-width": 1.4 }), line(Math.min(x(d.hi), W), by + 6, Math.min(x(d.hi), W), by + bh - 6, { stroke: INK, "stroke-width": 1.4 })]);
      const lx = Math.min(x(Math.max(d.hi || 0, d.v)) + 10, W - wide(d.text, 16, 700));
      add(s, [txt(lx, by + 17, d.text, { "font-weight": 700, "font-size": 16, fill: d.bad ? BAD : INK })]);
      if (d.after && lx + wide(d.text, 16, 700) + 9 + wide(d.after, 13.5) <= W) add(s, [txt(lx + wide(d.text, 16, 700) + 9, by + 16.5, d.after, { "font-size": 13.5, fill: FAINT })]);
    }
    add(s, [hit(0, y, W, ys[i + 1] - y, d.tip, d.href)]);
  });
  return s;
}

/** Lines over a few ordered steps, named at their right end. */
function lines(W, series, o) {
  const small = W < 620, right = small ? 16 : 28 + Math.max(...series.map(d => wide(d.name, 14))), left = 46, H = small ? 330 : 390, top = 14, base = H - 48;
  const s = svg(W, H, o.label), n = o.x.length, x = i => left + (W - left - right) * i / (n - 1), y = v => base - (base - top) * v / 100;
  for (const v of [0, 25, 50, 75, 100]) add(s, [line(left, y(v), W - right + 8, y(v), { stroke: v ? "#eceff2" : INK }), txt(left - 10, y(v) + 4.5, v + (v === 100 ? " %" : ""), { "text-anchor": "end", "font-size": 13, fill: FAINT })]);
  o.x.forEach((l, i) => add(s, [txt(x(i), base + 22, small && o.xs ? o.xs[i] : l, { "text-anchor": !small ? "middle" : i === 0 ? "start" : i === n - 1 ? "end" : "middle", "font-size": 13, fill: SOFT }), o.sub && !small && txt(x(i), base + 39, o.sub[i], { "text-anchor": "middle", "font-size": 12.5, fill: FAINT })]));
  const ends = series.map(d => ({ d, y: y(d.v[n - 1]) })).sort((a, b) => a.y - b.y);
  for (let k = 0; k < 40; k++) for (let i = 1; i < ends.length; i++) { const gap = ends[i].y - ends[i - 1].y; if (gap < 18) { ends[i].y += (18 - gap) / 2; ends[i - 1].y -= (18 - gap) / 2; } }
  const over = ends.length ? ends[ends.length - 1].y - (base + 2) : 0; if (over > 0) for (let i = ends.length - 1, lim = base + 2; i >= 0; i--, lim -= 18) ends[i].y = Math.min(ends[i].y, lim);
  for (const d of series) add(s, [g("polyline", { points: d.v.map((v, i) => x(i) + "," + y(v)).join(" "), fill: "none", stroke: d.color, "stroke-width": 2.5, "stroke-linejoin": "round" }), d.v.map((v, i) => g("circle", { cx: x(i), cy: y(v), r: 4.5, fill: d.color, stroke: "#fff", "stroke-width": 2 }))]);
  if (!small) for (const e of ends) add(s, [txt(W - right + 16, e.y + 5, e.d.name, { "font-size": 14, "font-weight": 600 })]);
  const sw = (W - left - right) / (n - 1);
  o.x.forEach((l, i) => add(s, [hit(x(i) - sw / 2, 0, sw, H, [l, ...[...series].sort((a, b) => b.v[i] - a.v[i]).map(d => [d.name, d.t[i]])])]));
  return s;
}

/** Points: response time or size against quality, with the line of systems that nothing beats on both. */
function scatter(W, items, o) {
  const small = W < 620, H = small ? 380 : 480, left = 50, top = 24, base = H - 52, right = small ? 14 : 24, s = svg(W, H, o.label);
  const lx = Math.log10, a = lx(o.x[0]), b = lx(o.x[1]), x = v => left + (W - left - right) * (lx(v) - a) / (b - a), y = v => base - (base - top) * (v - o.y[0]) / (o.y[1] - o.y[0]);
  for (const v of o.yt) add(s, [line(left, y(v), W - right, y(v), { stroke: "#eceff2" }), txt(left - 10, y(v) + 4.5, v, { "text-anchor": "end", "font-size": 13, fill: FAINT })]);
  o.xt.forEach(v => add(s, [line(x(v), top, x(v), base, { stroke: "#eceff2" }), txt(x(v), base + 21, o.xf(v), { "text-anchor": "middle", "font-size": 13, fill: FAINT })]));
  add(s, [line(left, base, W - right, base, { stroke: INK }), txt(W - right, base + 43, o.xl, { "text-anchor": "end", "font-size": 13, fill: SOFT }), txt(left + 8, top + 14, "↖ " + t.best, { "font-size": 13, fill: FAINT })]);
  const front = [...items].sort((p, q) => p.x - q.x || q.y - p.y).filter((p, i, all) => all.slice(0, i).every(q => q.y < p.y));
  if (front.length > 1) add(s, [g("polyline", { points: front.map(p => x(p.x) + "," + y(p.y)).join(" "), fill: "none", stroke: FAINT, "stroke-width": 1.5, "stroke-dasharray": "2 5", "stroke-linecap": "round" })]);
  const boxes = items.map(p => [x(p.x) - 9, y(p.y) - 9, x(p.x) + 9, y(p.y) + 9]);
  front.slice(1).forEach((p, i) => { const q = front[i], n = 40; for (let k = 1; k < n; k++) { const a = x(q.x) + (x(p.x) - x(q.x)) * k / n, b = y(q.y) + (y(p.y) - y(q.y)) * k / n; boxes.push([a - 2, b - 2, a + 2, b + 2]); } });
  const free = b => b[0] > left && b[2] < W - 2 && b[1] > 2 && b[3] < base && boxes.every(c => b[2] < c[0] || b[0] > c[2] || b[3] < c[1] || b[1] > c[3]);
  for (const p of items) {
    const cx = x(p.x), cy = y(p.y), w = wide(p.name, 13.5, 600);
    const spots = [[cx + 13, cy + 5, "start"], [cx - 13, cy + 5, "end"], [cx, cy - 14, "middle"], [cx, cy + 24, "middle"], [cx + 10, cy - 11, "start"], [cx + 10, cy + 20, "start"], [cx - 10, cy - 11, "end"], [cx - 10, cy + 20, "end"], [cx + 10, cy - 26, "start"], [cx - 10, cy + 36, "end"]];
    const box = ([tx, ty, an]) => { const l = an === "start" ? tx : an === "end" ? tx - w : tx - w / 2; return [l, ty - 12, l + w, ty + 4]; };
    const spot = spots.find(q => free(box(q)));
    add(s, [g("circle", { cx, cy, r: 8, fill: p.color, stroke: "#fff", "stroke-width": 2 })]);
    if (spot) { boxes.push(box(spot)); add(s, [txt(spot[0], spot[1], p.name, { "text-anchor": spot[2], "font-size": 13.5, "font-weight": 600 })]); }
  }
  for (const p of items) add(s, [hit(x(p.x) - 14, y(p.y) - 14, 28, 28, p.tip, p.href)]);
  return s;
}

/** One column per scenario, one row per system. On small screens the scenarios are stacked. */
function matrix(W, rs, focus) {
  const small = W < 760, max = 2200;
  const cell = (s, r, k, x0, w, y, bh) => {
    const v = r.scen[k], x = z => x0 + w * Math.max(0, Math.min(z, max)) / max, dim = focus && focus !== r.s;
    add(s, [line(x0, y + bh / 2, x0 + w, y + bh / 2, { stroke: "#eceff2" })]);
    if (!v) return add(s, [txt(x0, y + bh / 2 + 5, "–", { fill: "#9aa3ad" })]);
    add(s, [line(x(v[0] - v[1]), y + bh / 2, x(v[0] + v[1]), y + bh / 2, { stroke: color(r.s), "stroke-width": 2.5, "stroke-opacity": dim ? .25 : .45 }),
      g("circle", { cx: x(v[0]), cy: y + bh / 2, r: 6.5, fill: color(r.s), stroke: "#fff", "stroke-width": 1.5, "fill-opacity": dim ? .4 : 1 }),
      txt(Math.max(x0 + 14, Math.min(x(v[0]), x0 + w - 14)), y + bh / 2 - 12, v[0], { "text-anchor": "middle", "font-size": 13, "font-weight": 650, fill: dim ? SOFT : INK }),
      hit(x0, y - 8, w, bh + 12, [`${name(r.s)}, ${LAB.scen[k]}`, [t.points, String(v[0])], [t.range, `${v[0] - v[1]} – ${v[0] + v[1]}`], [t.correct, `${v[2]} ${t.of} ${v[3]}`]])]);
  };
  if (small) {
    const rh = 44, head = 40, all = SCEN.map(k => rs.filter(r => r.scen[k])), H = all.reduce((a, l) => a + head + rh * l.length + 14, 0), s = svg(W, H, LAB.charts.scenarios), nw = Math.min(W * .42, 6 + Math.max(...rs.map(r => wide(short(r.s), 13))));
    let y = 0;
    SCEN.forEach((k, i) => {
      add(s, [txt(0, y + 22, LAB.scen[k], { "font-weight": 700, "font-size": 16 }), line(0, y + 32, W, y + 32, { stroke: INK })]); y += head;
      for (const r of all[i]) { add(s, [txt(0, y + 26, short(r.s), { "font-size": 13 })]); cell(s, r, k, nw + 6, W - nw - 12, y + 10, 24); y += rh; }
      y += 14;
    });
    return s;
  }
  const nw = Math.min(230, 24 + Math.max(...rs.map(r => wide(name(r.s), 14, 600)))), gap = 26, w = (W - nw - gap * 5) / 6, rh = 48, top = 58, s = svg(W, top + rh * rs.length + 6, LAB.charts.scenarios);
  SCEN.forEach((k, i) => {
    const x0 = nw + (w + gap) * i, half = x0 + w * 1000 / max;
    add(s, [txt(x0, 16, LAB.scen[k], { "font-weight": 650, "font-size": 14 }), txt(x0, 34, `${HCB.sets[st.set].homes[k].devices} ${t.devices}`, { "font-size": 13, fill: FAINT }), line(half, top - 8, half, top + rh * rs.length, { stroke: LINE, "stroke-dasharray": "3 4" })]);
  });
  add(s, [line(0, top - 10, W, top - 10, { stroke: INK })]);
  rs.forEach((r, j) => {
    const y = top + rh * j;
    if (j) add(s, [line(0, y - 1, W, y - 1, { stroke: "#eceff2" })]);
    add(s, [g("circle", { cx: 6, cy: y + 26, r: 5.5, fill: color(r.s) }), txt(20, y + 31, name(r.s), { "font-size": 14, "font-weight": !focus || focus === r.s ? 600 : 400 })]);
    SCEN.forEach((k, i) => cell(s, r, k, nw + (w + gap) * i, w, y + 16, 22));
  });
  return s;
}

const ERR = ["#d5dbe1", "#8a97a5", "#e39a1f", BAD, "#2f7f8f", "#2b333c"];
function stacked(W, items, label) {
  const small = W < 620, left = small ? 0 : 24 + Math.max(...items.map(d => wide(d.name, 14, 600))), rh = small ? 56 : 42, s = svg(W, rh * items.length + 4, label);
  items.forEach((d, i) => {
    const y = rh * i + (small ? 24 : 9), sum = d.v.reduce((a, b) => a + b, 0); let x = left;
    add(s, [txt(0, small ? y - 7 : y + 17, d.name, { "font-size": 14, "font-weight": 600 })]);
    d.v.forEach((v, k) => {
      const w = (W - left) * v / sum; if (!v) return;
      add(s, [g("rect", { x: x + 1, y, width: Math.max(w - 2, 1), height: 25, fill: ERR[k] })]);
      const l = share100(v, sum); if (w > 48) add(s, [txt(x + 9, y + 17.5, l, { "font-size": 13, "font-weight": 600, fill: k === 0 || k === 2 || k === 1 ? INK : "#fff" })]);
      add(s, [hit(x, y - 4, w, 33, [d.name, [LAB.err[k], `${v} ${t.of} ${sum}`]])]); x += w;
    });
  });
  return s;
}

function ranges(W, items, o) {
  const small = W < 620, left = small ? 0 : 28 + Math.max(...items.map(d => wide(d.name, 14, 600))), right = small ? 10 : 60, rh = small ? 54 : 42, top = 26, H = top + rh * items.length + 30, s = svg(W, H, o.label);
  const f = o.log ? Math.log10 : v => v, x = v => left + (W - left - right) * (f(v) - f(o.x[0])) / (f(o.x[1]) - f(o.x[0]));
  for (const v of o.ticks) add(s, [line(x(v), top - 4, x(v), H - 28, { stroke: "#eceff2" }), txt(x(v), H - 9, o.fmt(v), { "text-anchor": v === o.x[0] && small ? "start" : "middle", "font-size": 13, fill: FAINT })]);
  if (o.limit) add(s, [line(x(o.limit), top - 8, x(o.limit), H - 28, { stroke: BAD, "stroke-dasharray": "3 4" }), txt(x(o.limit), top - 13, o.limitLabel, { "text-anchor": small ? "end" : "middle", "font-size": 13, fill: BAD })]);
  items.forEach((d, i) => {
    const y = top + rh * i + (small ? 34 : 21);
    add(s, [txt(0, small ? y - 15 : y + 5, d.name, { "font-size": 14, "font-weight": 600 }), line(x(d.a), y, x(d.b), y, { stroke: d.color, "stroke-width": 5, "stroke-opacity": .35 }),
      g("circle", { cx: x(d.b), cy: y, r: 6, fill: "#fff", stroke: d.color, "stroke-width": 2.5 }), g("circle", { cx: x(d.a), cy: y, r: 7, fill: d.color, stroke: "#fff", "stroke-width": 1.5 })]);
    if (!small) add(s, [o.log ? txt(x(d.a) - 14, y + 5, d.text, { "text-anchor": "end", "font-size": 14, "font-weight": 600 }) : txt(Math.max(x(d.a), x(d.b)) + 14, y + 5, d.text, { "font-size": 14, "font-weight": 600 })]);
    add(s, [hit(0, y - rh / 2, W, rh, d.tip, d.href)]);
  });
  return s;
}

const none = m => h("p", { class: "fn" }, m || t.none);
const legend = items => h("div", { class: "legend" }, items.map(([c, l]) => h("span", {}, h("i", { style: `background:${c}` }), l)));
const niceMax = v => Math.ceil(v / 200) * 200;
const ixTip = r => r.index == null ? [name(r.s), fill(LAB.noindex, { k: Object.keys(r.scen).length })] : [name(r.s), [t.index, String(r.index)], [t.range, `${r.index - r.pm} – ${r.index + r.pm}`], [LAB.crit, String(r.crit)]];

const CHART = {
  index(W, fig, focus) {
    const rs = rows(); if (!rs.length) return none();
    return hbars(W, rs.map(r => ({ s: r.s, name: name(r.s), color: color(r.s), v: r.index, lo: r.index - r.pm, hi: r.index == null ? null : r.index + r.pm, text: String(r.index), after: W > 620 ? "± " + r.pm : "", none: fill(W < 620 ? LAB.noindex_s : LAB.noindex, { k: Object.keys(r.scen).length }), tip: ixTip(r), href: modelUrl(r.s) })),
      { max: Math.max(1800, ...rs.map(r => r.index ? niceMax(r.index + r.pm) : 0)), ticks: W < 620 ? [0, 500, 1000, 1500] : [0, 250, 500, 750, 1000, 1250, 1500, 1750], ref: 1000, refLabel: t.half, label: LAB.charts.index, focus });
  },
  tradeoff(W, fig) {
    const tab = fig.dataset.v, yk = fig.dataset.y || "index", yv = r => yk === "index" ? r.index : r.scen[yk] && r.scen[yk][0];
    const xv = r => tab === "time" ? r.ms : typeof SYS[r.s].params === "number" ? SYS[r.s].params : null;
    const it = rows().filter(r => yv(r) != null && xv(r) != null).map(r => ({ x: xv(r), y: yv(r), name: name(r.s), color: color(r.s), href: modelUrl(r.s),
      tip: [name(r.s), [yk === "index" ? t.index : LAB.scen[yk], String(yv(r))], [t.median, dur(r.ms)], [LAB.size, size(r.s)]] }));
    if (it.length < 2) return none(t.few);
    const ys = it.map(p => p.y), lo = Math.floor((Math.min(...ys) - 100) / 200) * 200, hi = Math.ceil((Math.max(...ys) + 100) / 200) * 200, yt = []; for (let v = lo; v <= hi; v += hi - lo > 1200 ? 400 : 200) yt.push(v);
    return scatter(W, it, tab === "time" ? { x: [1, 12000], xt: [1, 10, 100, 1000, 10000], xf: v => v >= 1000 ? v / 1000 + " s" : v + " ms", xl: t.x_time, y: [lo, hi], yt, label: LAB.charts.tradeoff }
      : { x: [.2, 4], xt: [.25, .5, 1, 2, 4], xf: v => num(v, v < 1 ? v === .25 ? 2 : 1 : 0) + "B", xl: t.x_size, y: [lo, hi], yt, label: LAB.charts.tradeoff });
  },
  scenarios(W, fig, focus) { const rs = rows(); return rs.length ? matrix(W, rs, focus) : none(); },
  devices(W) {
    const rs = rows().filter(r => r.size); if (!rs.length) return none();
    const n = HCB.sets[st.set].bucket_n;
    return withLegend(W, rs, lines(W, rs.map(r => ({ name: name(r.s), color: color(r.s), v: r.size.map(p => p[1] ? 100 * p[0] / p[1] : 0), t: r.size.map(p => `${p[0]} ${t.of} ${p[1]}`) })), { x: LAB.devices, xs: LAB.devices_s, sub: n.map(k => `${k} ${t.commands}`), label: LAB.charts.devices }));
  },
  everyday(W) {
    const rs = rows(); if (!rs.length) return none();
    return withLegend(W, rs, lines(W, rs.map(r => ({ name: name(r.s), color: color(r.s), v: r.levels.map(p => 100 * p[0] / p[1]), t: r.levels.map(p => `${p[0]} ${t.of} ${p[1]}`) })), { x: [1, 2, 3, 4, 5].map(i => `${t.level} ${i}`), xs: [1, 2, 3, 4, 5].map(i => W < 420 && i > 1 ? String(i) : `${t.level} ${i}`), label: LAB.charts.everyday }));
  },
  errors(W, fig) {
    const k = fig.dataset.v === "big" ? "errors_big" : "errors", rs = rows().filter(r => r[k]); if (!rs.length) return none();
    return [legend(LAB.err.map((l, i) => [ERR[i], l])), stacked(W, rs.map(r => ({ name: name(r.s), v: r[k] })), LAB.charts.errors)];
  },
  errors1(W, fig, s) {
    const r = allRows().find(r => r.s === s); if (!r) return none(t.nm);
    return [legend(LAB.err.map((l, i) => [ERR[i], l])), stacked(W, [["everyday", "errors"], ["big", "errors_big"]].filter(x => r[x[1]]).map(([n, k]) => ({ name: LAB.tab[n], v: r[k] })), LAB.charts.errors)];
  },
  safety(W) {
    const rs = [...rows()].sort((a, b) => (a.index == null) - (b.index == null) || a.crit - b.crit); if (!rs.length) return none();
    return hbars(W, rs.map(r => ({ s: r.s, name: name(r.s), color: color(r.s), v: r.crit, text: String(r.crit), bad: r.crit > 0, part: r.index == null, after: r.index == null ? fill(LAB.partly, { k: Object.keys(r.scen).length }) : "", tip: [name(r.s), [LAB.crit, String(r.crit)], [LAB.safety, `${r.safety[0]} ${t.of} ${r.safety[1]}`]], href: modelUrl(r.s) })),
      { label: LAB.charts.safety, max: Math.max(...rs.map(r => r.crit), 4) * 1.35 });
  },
  speed(W) {
    const rs = rows().filter(r => r.ms).sort((a, b) => a.ms - b.ms); if (!rs.length) return none();
    return ranges(W, rs.map(r => ({ name: name(r.s), color: color(r.s), a: r.ms, b: r.p95, text: dur(r.ms), tip: [name(r.s), [t.median, dur(r.ms)], [t.p95, dur(r.p95)], r.hw], href: modelUrl(r.s) })),
      { log: true, x: [1, 20000], ticks: [1, 10, 100, 1000, 10000], fmt: v => v >= 1000 ? v / 1000 + " s" : v + " ms", limit: 10000, limitLabel: t.limit, label: LAB.charts.speed });
  },
  hidden(W) {
    const rs = rows().filter(r => r.hidden != null); if (!rs.length) return none();
    return [h("div", { class: "legend" }, h("span", {}, "● " + LAB.pub), h("span", {}, "○ " + LAB.hid)), ranges(W, rs.map(r => ({ name: name(r.s), color: color(r.s), a: r.overall, b: r.hidden, text: `${num(r.overall)} → ${num(r.hidden)} %`, tip: [name(r.s), [LAB.pub, num(r.overall, 1) + " %"], [LAB.hid, num(r.hidden, 1) + " %"]], href: modelUrl(r.s) })),
      { x: [0, 108], ticks: [0, 25, 50, 75, 100], fmt: v => v + " %", label: LAB.charts.hidden })];
  },
  scenario(W, fig, k) {
    const rs = rows().filter(r => r.scen[k]).sort((a, b) => b.scen[k][0] - a.scen[k][0]); if (!rs.length) return none();
    return hbars(W, rs.map(r => { const v = r.scen[k]; return { s: r.s, name: name(r.s), color: color(r.s), v: v[0], lo: Math.max(0, v[0] - v[1]), hi: v[0] + v[1], text: String(v[0]), after: "", tip: [name(r.s), [t.points, String(v[0])], [t.range, `${v[0] - v[1]} – ${v[0] + v[1]}`], [t.correct, `${v[2]} ${t.of} ${v[3]}`]], href: modelUrl(r.s) }; }),
      { max: Math.max(1800, ...rs.map(r => r.scen[k][0] + r.scen[k][1])) * 1.02, ticks: [0, 500, 1000, 1500, 2000].filter(v => v <= Math.max(1800, ...rs.map(r => r.scen[k][0] + r.scen[k][1]))), ref: 1000, refLabel: t.half, label: LAB.scen[k] });
  },
};
const withLegend = (W, rs, el) => W < 620 ? [legend(rs.map(r => [color(r.s), name(r.s)])), el] : el;

const MINI = {
  index(W) {
    const rs = rows().filter(r => r.index != null); if (!rs.length) return none(LAB.hi_none);
    return columns(W, rs.map(r => ({ name: name(r.s).replace("Home Assistant Assist", "HA Assist"), v: r.index, lo: r.index - r.pm, hi: r.index + r.pm, text: String(r.index), color: color(r.s), tip: ixTip(r), href: modelUrl(r.s) })), { label: LAB.charts.index, ticks: [500, 1000, 1500] });
  },
  time(W) {
    const rs = rows().filter(r => r.ms).sort((a, b) => a.ms - b.ms); if (!rs.length) return none();
    return columns(W, rs.map(r => ({ name: short(r.s), v: r.ms, text: r.ms >= 100 ? num(r.ms / 1000, 1) + " s" : num(r.ms) + " ms", color: color(r.s), tip: [name(r.s), [t.median, dur(r.ms)], [t.p95, dur(r.p95)], r.hw], href: modelUrl(r.s) })), { label: LAB.charts.speed });
  },
  crit(W) {
    const rs = [...rows()].sort((a, b) => (a.index == null) - (b.index == null) || a.crit - b.crit); if (!rs.length) return none();
    return columns(W, rs.map(r => ({ name: short(r.s), v: r.crit, text: String(r.crit), color: color(r.s), part: r.index == null, tip: [name(r.s), [LAB.crit, String(r.crit)], fill(LAB.partly, { k: Object.keys(r.scen).length })], href: modelUrl(r.s) })), { label: LAB.charts.safety, max: 4 });
  },
};

function draw() {
  tip.hidden = true;
  for (const m of $$("[data-mini]")) { const W = Math.floor(m.clientWidth); if (W) m.replaceChildren(...[MINI[m.dataset.mini](W)].flat()); }
  for (const f of $$(".chart")) {
    const v = f.dataset.v || "", [kind, arg] = f.dataset.chart.split(":"), plot = $(".plot", f);
    for (const x of $$(".tbl", f)) x.classList.toggle("cur", !x.dataset.for || x.dataset.for === v);
    f.classList.toggle("only-table", v === "skills");
    const W = Math.floor(plot.clientWidth || f.clientWidth);
    if (W && CHART[kind] && v !== "skills") plot.replaceChildren(...[CHART[kind](W, f, arg)].flat());
  }
}

// ---- controls -------------------------------------------------------------------------------------------------------------
function apply(push = true) {
  for (const b of $$("[data-set]")) b.setAttribute("aria-pressed", b.dataset.set === st.set);
  for (const b of $$("[data-scope]")) b.setAttribute("aria-pressed", b.dataset.scope === st.scope);
  for (const e of $$(".set")) e.hidden = !e.classList.contains("set-" + st.set);
  for (const r of $$("tr[data-s]")) if (!r.closest(".p-model table")) r.hidden = !visible(r.dataset.s);
  for (const c of $$("[data-c]")) c.hidden = !visible(c.dataset.c);
  const all = allRows(), n = rows().length;
  for (const c of $$("[data-count]")) c.textContent = fill(LAB.ofn, { n, m: all.length });
  for (const i of $$(".picker input")) i.checked = visible(i.value);
  store.set("hc.set." + lang, st.set);
  if (push) history.replaceState(null, "", location.pathname + query(PAGE ? PAGE.params() : {}) + location.hash);
  draw();
  if (PAGE) PAGE.render();
}
function controls() {
  for (const b of $$("[data-set]")) b.addEventListener("click", () => { st.set = b.dataset.set; apply(); });
  for (const b of $$("[data-scope]")) b.addEventListener("click", () => { st.scope = b.dataset.scope; st.pick = null; apply(); });
  for (const p of $$(".picker")) {
    const pick = l => { st.pick = l; st.scope = "all"; apply(); };
    p.append(h("div", { class: "row" }, h("button", { type: "button", onclick: () => pick(null) }, LAB.all), h("button", { type: "button", onclick: () => pick(allRows().filter(r => r.index != null).map(r => r.s)) }, LAB.withindex)),
      ...allRows().map(r => h("label", {}, h("input", { type: "checkbox", value: r.s, onchange: () => { const l = $$("input:checked", p).map(i => i.value); pick(l.length === allRows().length ? null : l); } }), h("i", { class: "dot", style: `background:${color(r.s)};margin:0` }), name(r.s))));
    D.addEventListener("click", e => { const d = p.closest("details"); if (d.open && !d.contains(e.target)) d.open = false; });
  }
  D.addEventListener("keydown", e => { if (e.key === "Escape") { tip.hidden = true; for (const d of $$(".pick[open],.menu[open]")) d.open = false; } });
  for (const a of $$("[data-lang]")) a.addEventListener("click", () => store.set("hcLang", "1"));
  const menu = $(".menu"), mq = matchMedia("(max-width:1000px)"), sync = () => { menu.open = !mq.matches; }; mq.addEventListener("change", sync); sync();
}
function figures() {
  for (const f of $$(".chart")) {
    f.addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      if (b.dataset.tab) { f.dataset.v = b.dataset.tab; for (const x of $$("[data-tab]", f)) x.setAttribute("aria-selected", x === b); draw(); }
      if (b.dataset.y) { f.dataset.y = b.dataset.y; for (const x of $$("[data-y]", f)) x.setAttribute("aria-pressed", x === b); draw(); }
      if (b.dataset.tool === "table") { const on = f.classList.toggle("as-table"); b.textContent = on ? LAB.tool.chart : LAB.tool.table; if (!on) draw(); }
      if (b.dataset.tool === "link") {
        const id = (f.closest("section[id]") || {}).id, url = location.origin + location.pathname + query({ set: st.set }) + (id ? "#" + id : ""), old = b.textContent;
        navigator.clipboard && navigator.clipboard.writeText(url).then(() => { b.textContent = LAB.tool.copied; setTimeout(() => { b.textContent = old; }, 1600); });
      }
      if (b.dataset.tool === "image") save(f);
    });
  }
}

/** Saves the chart as a PNG with title, test set and source, so that it can be cited. */
async function save(f) {
  const src = $(".plot svg", f); if (!src || f.classList.contains("only-table")) return;
  const w = +src.getAttribute("width"), hh = +src.getAttribute("height"), pad = 32, W = w + 2 * pad, leg = $$(".plot .legend span", f), head = 74 + (leg.length ? 30 : 0), H = hh + head + 54 + pad;
  let font = "";
  try { const b = await (await fetch(root + "fonts/libre-franklin.woff2")).blob(); font = await new Promise(r => { const fr = new FileReader(); fr.onload = () => r(fr.result); fr.readAsDataURL(b); }); } catch { /* saved with the system font */ }
  const s = svg(W, H, f.dataset.label), in_ = src.cloneNode(true); s.setAttribute("xmlns", NS); for (const x of $$("[data-hit]", in_)) x.remove();
  in_.setAttribute("x", pad); in_.setAttribute("y", head);
  add(s, [g("style", {}, `@font-face{font-family:"Libre Franklin";src:url(${font});font-weight:100 900}`), g("rect", { width: W, height: H, fill: "#fff" }), txt(pad, 46, f.dataset.label, { "font-size": 24, "font-weight": 740, "letter-spacing": "-.02em" })]);
  let lx = pad; for (const l of leg) { const i = $("i", l), c = i ? i.style.background : null; if (c) add(s, [g("rect", { x: lx, y: 66, width: 12, height: 12, fill: c })]); add(s, [txt(lx + (c ? 18 : 0), 77, l.textContent, { "font-size": 13, fill: SOFT })]); lx += wide(l.textContent, 13) + 42; }
  add(s, [in_, line(pad, H - 48, W - pad, H - 48), txt(pad, H - 24, fill(t.foot, { v: HCB.version, s: t.setname[st.set] }), { "font-size": 13, fill: FAINT })]);
  const img = new Image(); img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(s));
  await img.decode(); await new Promise(r => setTimeout(r, 60));
  const c = D.createElement("canvas"); c.width = W * 2; c.height = H * 2; const x = c.getContext("2d"); x.scale(2, 2); x.drawImage(img, 0, 0, W, H);
  const a = h("a", { download: `homecommand-bench-${f.dataset.chart.replace(/\W+/g, "-")}-${st.set}.png`, href: c.toDataURL("image/png") }); a.click();
}

function spy() {
  const a = $$(".toc a"); if (!a.length) return;
  const el = a.map(x => D.getElementById(decodeURIComponent(x.hash.slice(1)))), on = () => {
    let k = 0; el.forEach((e, i) => { if (e && e.getBoundingClientRect().top < innerHeight * .35) k = i; });
    if (innerHeight + scrollY > D.documentElement.scrollHeight - 4) k = a.length - 1;
    a.forEach((x, i) => x.classList.toggle("on", i === k));
  };
  addEventListener("scroll", on, { passive: true }); on();
}

// ---- search across systems, scenarios and tasks ("/" or Ctrl K) -------------------------------------------------------------
function search() {
  const nav = $(".menu nav"); if (!nav || !window.HTMLDialogElement) return;
  const items = [...Object.keys(SYS).map(s => [name(s), SYS[s].vendor, modelUrl(s)]), ...SCEN.map(k => [LAB.scen[k], LAB.nav.scenarios, link(`scenarios/${HCB.slugs[k]}/`)]), ...$$(".menu nav a:not([data-lang])").map(a => [a.textContent, LAB.nav.page, a.href]), ...Object.entries(LAB.tasks).map(([k, n]) => [n, LAB.nav.task, link(`sentences/?task=${k}`)])];
  const list = h("ul"), input = h("input", { type: "search", placeholder: LAB.nav.find_p, "aria-label": LAB.nav.find }), dlg = h("dialog", { class: "find" }, input, list);
  let sel = 0;
  const show = () => {
    const q = input.value.trim().toLowerCase(), hits = items.filter(i => !q || (i[0] + " " + i[1]).toLowerCase().includes(q)).slice(0, q ? 9 : 9);
    if (q.length > 2) hits.push([fill(LAB.nav.find_s, { q: input.value.trim() }), LAB.nav.sentences, link("sentences/?q=" + encodeURIComponent(input.value.trim()))]);
    sel = Math.max(0, Math.min(sel, hits.length - 1));
    list.replaceChildren(...hits.map((i, k) => h("li", {}, h("a", { href: i[2], class: k === sel ? "on" : "" }, i[0], h("small", {}, i[1])))));
  };
  const open = () => { input.value = ""; sel = 0; show(); dlg.showModal(); };
  input.addEventListener("input", () => { sel = 0; show(); });
  input.addEventListener("keydown", e => { if (e.key === "ArrowDown") { sel++; show(); e.preventDefault(); } if (e.key === "ArrowUp") { sel--; show(); e.preventDefault(); } if (e.key === "Enter") { const a = $("a.on", list); if (a) location.href = a.href; } });
  dlg.addEventListener("click", e => { if (e.target === dlg) dlg.close(); });
  body.append(dlg);
  nav.insertBefore(h("button", { type: "button", class: "find", onclick: open }, LAB.nav.find, h("kbd", {}, "/")), $("[data-gh]", nav));
  D.addEventListener("keydown", e => { if ((e.key === "/" && !/^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) || (e.key.toLowerCase() === "k" && (e.metaKey || e.ctrlKey))) { e.preventDefault(); if (!dlg.open) open(); } });
}

// ---- leaderboard --------------------------------------------------------------------------------------------------------------
function board() {
  const w = $(".lbw"); if (!w) return;
  for (const b of $$("[data-g]", w)) b.addEventListener("click", () => { w.dataset.group = b.dataset.g; for (const x of $$("[data-g]", w)) x.setAttribute("aria-selected", x === b); });
  for (const tb of $$("table.lb", w)) $$("th button", tb).forEach(b => b.addEventListener("click", () => {
    const th = b.parentElement, i = th.cellIndex, was = th.getAttribute("aria-sort"), up = was === "none" ? !(th.classList.contains("r") && (th.classList.contains("g0") && !th.classList.contains("g2") || th.classList.contains("g1") || i === 14 || i === 15)) : was === "descending";
    for (const x of $$("th[aria-sort]", tb)) x.setAttribute("aria-sort", "none"); th.setAttribute("aria-sort", up ? "ascending" : "descending");
    const key = r => { const k = r.cells[i].dataset.k; return k === "" ? null : isNaN(k) ? k : +k; };
    const l = [...tb.tBodies[0].rows].sort((a, c) => { const x = key(a), y = key(c); return x === null ? 1 : y === null ? -1 : (x < y ? -1 : x > y ? 1 : 0) * (up ? 1 : -1); });
    tb.tBodies[0].append(...l);
  }));
  const a = $(".cmp", w), base = a.getAttribute("href"), chosen = new Set();
  w.addEventListener("change", e => {
    const i = e.target; if (i.type !== "checkbox") return;
    if (i.checked && chosen.size >= 4) { i.checked = false; return; }
    i.checked ? chosen.add(i.value) : chosen.delete(i.value);
    for (const x of $$("input[type=checkbox]", w)) x.checked = chosen.has(x.value);
    a.classList.toggle("on", chosen.size > 1); a.textContent = chosen.size > 1 ? fill(a.dataset.some, { n: chosen.size }) : a.dataset.none;
    a.href = base + (chosen.size > 1 ? "?s=" + [...chosen].join(",") + (st.set !== lang ? "&set=" + st.set : "") : "");
  });
  a.addEventListener("click", e => { if (chosen.size < 2) e.preventDefault(); });
}

let PAGE = null;
// ---- comparison ----------------------------------------------------------------------------------------------------------------
function comparePage(el) {
  let sel = (P.get("s") || "").split(",").filter((s, i, a) => SYS[s] && a.indexOf(s) === i).slice(0, 4);
  if (!sel.length) sel = allRows().filter(r => r.index != null).slice(0, 3).map(r => r.s);
  const row = s => allRows().find(r => r.s === s), C = LAB.cp;
  const set = l => { sel = l; apply(); };
  return {
    params: () => ({ s: sel.join(",") }),
    render() {
      const rs = sel.map(row), n = sel.length;
      const share = p => p && p[1] ? { v: p[0] / p[1], text: pct(p), sub: `${p[0]}/${p[1]}`, bar: p[0] / p[1] } : null;
      const pts = v => v ? { v: v[0], text: String(v[0]), sub: "± " + v[1], bar: v[0] / 2200 } : null;
      const line_ = (label, f, dir = 1) => {
        const c = rs.map(r => r ? f(r) : null), vals = c.filter(x => x && x.v != null).map(x => x.v), top = vals.length > 1 && new Set(vals).size > 1 ? (dir > 0 ? Math.max(...vals) : Math.min(...vals)) : null;
        return h("tr", {}, h("th", { scope: "row" }, label), c.map((x, i) => x ? h("td", {}, h("span", { class: dir && x.v === top ? "best" : "" }, x.text), x.sub && h("small", {}, x.sub), x.bar != null && h("span", { class: "bx", style: `width:${Math.max(1, 88 * Math.min(1, x.bar))}%;background:${color(sel[i])}` })) : h("td", { class: "m" }, "–")), n < 4 && h("td"));
      };
      const group = l => h("tr", { class: "g" }, h("th", { colspan: n + 1 + (n < 4 ? 1 : 0), scope: "colgroup" }, l));
      const rest = Object.keys(SYS).filter(s => !sel.includes(s));
      const table = h("table", { class: "cmpt" }, h("thead", {}, h("tr", {}, h("th"), sel.map(s => h("th", {}, h("span", { class: "dot", style: `background:${color(s)}` }), h("a", { href: modelUrl(s) }, name(s)), n > 1 && h("button", { type: "button", onclick: () => set(sel.filter(x => x !== s)) }, C.remove))),
        n < 4 && h("th", {}, h("select", { "aria-label": C.add, onchange: e => set([...sel, e.target.value]) }, h("option", { value: "" }, C.add), rest.map(s => h("option", { value: s }, name(s))))))),
        h("tbody", {}, line_(t.index, r => r.index == null ? { v: null, text: "–", sub: fill(LAB.noindex_s, { k: Object.keys(r.scen).length }) } : pts([r.index, r.pm])), line_(LAB.crit, r => ({ v: r.index == null ? null : r.crit, text: String(r.crit), sub: r.index == null ? fill(LAB.partly, { k: Object.keys(r.scen).length }) : "" }), -1),
          group(C.g_scen), SCEN.map(k => line_(LAB.scen[k], r => pts(r.scen[k]))),
          group(C.g_level), [0, 1, 2, 3, 4].map(i => line_(`${t.level} ${i + 1}`, r => share(r.levels[i]))),
          group(C.g_safe), line_(LAB.safety, r => share(r.safety)), line_(LAB.clarify, r => share(r.clarify)), line_(LAB.wrong, r => ({ v: r.wrong, text: String(r.wrong) }), -1),
          group(C.g_speed), line_(t.median, r => ({ v: r.ms, text: dur(r.ms) }), -1), line_(t.p95, r => ({ v: r.p95, text: dur(r.p95) }), -1), line_(LAB.big, r => r.ms_big == null ? null : { v: r.ms_big, text: dur(r.ms_big) }, -1),
          group(C.g_model), line_(LAB.vendor, r => ({ text: SYS[r.s].vendor }), 0), line_(LAB.runs, r => ({ text: SYS[r.s].local ? t.local : t.cloud }), 0), line_(LAB.size, r => ({ text: size(r.s) }), 0), line_(LAB.hw, r => ({ text: r.hw }), 0)));
      const bits = HCB.sets[st.set].bits, duels = [];
      for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
        const a = bits[sel[i]], b = bits[sel[j]], c = [0, 0, 0, 0]; if (!a || !b) continue;
        for (let k = 0; k < a.length; k++) if (a[k] !== "-" && b[k] !== "-") c[a[k] === "r" ? b[k] === "r" ? 0 : 1 : b[k] === "r" ? 2 : 3]++;
        const sum = c.reduce((x, y) => x + y, 0); if (!sum) continue;
        const keys = [["#cfd6dd", C.both, 0], [color(sel[i]), fill(C.only, { s: name(sel[i]) }), 1, sel[i], sel[j]], [color(sel[j]), fill(C.only, { s: name(sel[j]) }), 2, sel[j], sel[i]], ["#eceff2", C.neither, 3]];
        duels.push(h("div", { class: "duel" }, h("b", {}, `${name(sel[i])} – ${name(sel[j])}`), h("div", { class: "track" }, [0, 1, 2, 3].map(k => c[k] ? h("span", { style: `flex:${c[k]};background:${keys[k][0]}` }) : null)),
          h("div", { class: "keys" }, keys.map(([bg, l, k, w, f]) => h("span", {}, h("i", { style: `background:${bg}` }), `${l}: ${c[k]} `, w && c[k] ? h("a", { href: link(`sentences/?right=${w}&wrong=${f}${st.set !== lang ? "&set=" + st.set : ""}`) }, C.open) : null)))));
      }
      el.replaceChildren(h("div", { class: "scroll" }, table), h("div", { class: "h2h" }, h("h2", {}, C.h2h), h("p", { class: "lead" }, C.h2h_p), duels.length ? duels : h("p", { class: "fn" }, n > 1 ? C.none : C.add)));
    },
  };
}

// ---- sentence browser ---------------------------------------------------------------------------------------------------------------
function sentencesPage(el) {
  const F = t.fl, X = t.ex, cache = {}, f = { scen: "", task: "", right: "", wrong: "", q: "", crit: "", nobody: "", id: "" };
  for (const k of Object.keys(f)) f[k] = P.get(k) || "";
  let limit = 50, box, list, count, run = 0, other = !P.get("set");
  const loadS = k => cache[st.set + k] || (cache[st.set + k] = fetch(`${root}data/cases/${st.set}/${k}.json?v=${HCB.stamp}`).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }));
  const state = s => s.split("|").map(p => t.state[p] || p).join(", ").replace(/hue (\d+)°/g, (_, x) => LAB.hue + " " + x + "°").replace(/(\d)\.(\d)/g, lang === "de" ? "$1,$2" : "$1.$2");
  const devs = (names, l, val = true) => {
    const more = l.filter(e => typeof e === "number")[0], items = l.filter(e => typeof e !== "number").map(e => typeof e === "string" ? names[e] || e : val && e[1] ? `${names[e[0]] || e[0]}: ${state(e[1])}` : names[e[0]] || e[0]);
    return items.join("; ") + (more ? "; " + fill(X.more, { n: more }) : "");
  };
  const want = (c, names) => {
    const x = c.x; if (x.t === "action") {
      const all = devs(names, x.e), box_ = h("span", {}, x.e.length > 8 ? devs(names, x.e.slice(0, 6)) + " … " : all);
      if (x.e.length > 8) box_.append(h("button", { type: "button", class: "morebtn", style: "margin:0;font-size:14.5px", onclick: () => { box_.textContent = all; } }, X.showall));
      return h("div", { class: "want" }, h("b", {}, x.e.length > 3 ? `${X.action}: ${fill(X.devs, { n: x.e.length })}` : X.action), box_, x.n ? h("span", { class: "fn" }, " " + X.alt) : null);
    }
    return h("div", { class: "want" }, h("b", {}, x.t === "answer" ? X.answer : X[x.t] || X.none), x.a ? x.a.join(", ") : null, x.n ? h("span", { class: "fn" }, " " + X.alt) : null);
  };
  const answer = (s, v, names) => {
    if (!v) return h("div", { class: "ans" }, h("span", { class: "m" }, name(s)), h("p", { class: "m" }, X.nm), h("span"));
    const [code, ms, speech, kind, d, crit] = v, p = [];
    if (crit) p.push(h("p", { class: "crt" }, X.critical));
    if (kind) p.push(h("p", {}, t.kind[kind]));
    if (d) { if (d.w) p.push(h("p", {}, `${X.wrong}: ${devs(names, d.w)}`)); if (d.x) p.push(h("p", {}, `${X.extra}: ${devs(names, d.x)}`)); if (d.m && kind !== "nothing") p.push(h("p", {}, `${X.missing}: ${devs(names, d.m)}`)); }
    p.push(h("p", {}, `${X.reply}: `, speech ? (lang === "de" ? "„" + speech + "“" : "“" + speech + "”") : X.noreply));
    return h("div", { class: "ans" }, h("span", {}, h("span", { class: "mk " + code }), name(s)), h("div", {}, p), h("span", {}, dur(ms)));
  };
  const item = (c, names, open) => {
    const vis = allRows().map(r => r.s), ok = vis.filter(s => c.r[s]), li = h("li", { id: c.i }), det = h("details", {}, h("summary", {}, h("div", {}, h("p", { class: "q" }, c.q.join(" → ")), h("p", { class: "fn" }, `${LAB.scen[c.k]} · ${LAB.tasks[c.c] || c.c}`)), h("span", { class: "score" }, h("span", { class: "strip", "aria-hidden": "true" }, vis.map(s => h("i", { class: c.r[s] ? c.r[s][0] + (c.r[s][5] ? " c" : "") : "", title: `${name(s)}: ${c.r[s] ? t.res[c.r[s][0]] : t.nm}` }))), `${ok.filter(s => c.r[s][0] === "r").length} ${t.of} ${ok.length} ${t.correct}`)));
    const build = () => { if (det.children.length > 1) return; det.append(h("div", { class: "det" }, want(c, names), vis.map(s => answer(s, c.r[s], names)), h("p", { class: "fn" }, h("a", { href: link(`sentences/?set=${st.set}&id=${c.i}`) }, X.link)))); };
    det.addEventListener("toggle", build); if (open) { build(); det.open = true; }
    li.append(det); return li;
  };
  const sel = (key, label, opts) => h("label", {}, label, h("select", { id: "f-" + key, onchange: e => { f[key] = e.target.value; f.id = ""; limit = 50; apply(); } }, opts.map(([v, n]) => h("option", { value: v }, n))));
  const chk = (key, label) => h("label", { class: "chk" }, h("input", { type: "checkbox", id: "f-" + key, onchange: e => { f[key] = e.target.checked ? "1" : ""; f.id = ""; limit = 50; apply(); } }), label);
  const sysOpts = [["", F.any], ...allRows().map(r => [r.s, name(r.s)])];
  let timer;
  box = h("div", { class: "filters" }, h("label", { class: "wide" }, F.search, h("input", { type: "search", id: "f-q", oninput: e => { clearTimeout(timer); const v = e.target.value; timer = setTimeout(() => { f.q = v.trim(); f.id = ""; limit = 50; apply(); }, 220); } })),
    sel("scen", F.scen, [["", F.allscen], ...SCEN.map(k => [k, LAB.scen[k]])]), sel("task", F.task, [["", F.alltask], ...Object.entries(LAB.tasks)]), sel("right", F.right, sysOpts), sel("wrong", F.wrong, sysOpts), chk("nobody", F.nobody), chk("crit", F.crit));
  count = h("div", { class: "count" }); list = h("ul", { class: "cases" });
  const more = h("button", { type: "button", class: "morebtn", onclick: () => { limit += 100; PAGE.render(); } }, F.more);
  el.replaceChildren(box, count, list, more);
  return {
    params: () => f,
    async render() {
      const id = ++run;
      for (const k of ["scen", "task", "right", "wrong"]) $("#f-" + k).value = f[k];
      if (D.activeElement !== $("#f-q")) $("#f-q").value = f.q;
      $("#f-crit").checked = !!f.crit; $("#f-nobody").checked = !!f.nobody;
      if (!list.children.length) count.textContent = F.loading + " …";
      let data; const keys = f.scen && !f.id ? [f.scen] : SCEN;
      try { data = await Promise.all(keys.map(loadS)); } catch { count.textContent = LAB.failed; return; }
      if (id !== run) return;
      const q = f.q.toLowerCase(), hits = [];
      data.forEach((d, i) => { for (const c of d.cases) {
        if (f.id) { if (c.i === f.id) hits.push([c, d.names, keys[i]]); continue; }
        if (f.task && c.c !== f.task) continue;
        if (f.right && !(c.r[f.right] && c.r[f.right][0] === "r")) continue;
        if (f.wrong && !(c.r[f.wrong] && c.r[f.wrong][0] !== "r")) continue;
        if (f.crit && !Object.values(c.r).some(v => v[5])) continue;
        if (f.nobody && Object.values(c.r).some(v => v[0] === "r")) continue;
        if (q && !c.q.join(" ").toLowerCase().includes(q)) continue;
        hits.push([c, d.names, keys[i]]);
      } });
      // a link to one sentence works without naming its language
      if (f.id && !hits.length && other) { other = false; st.set = st.set === "en" ? "de" : "en"; apply(); return; }
      const used = Object.values(f).some(Boolean);
      count.replaceChildren(h("span", {}, hits.length ? hits.length === 1 && LAB.one ? LAB.one : fill(F.count, { n: hits.length }) : F.empty), used ? h("button", { type: "button", onclick: () => { for (const k of Object.keys(f)) f[k] = ""; limit = 50; apply(); } }, F.reset) : "", h("span", { class: "strip key" }, ["r", "f", "n", ""].map(k => h("span", {}, h("i", { class: k }), k ? t.res[k] : t.nm))));
      list.replaceChildren(...hits.slice(0, limit).map(([c, n, k]) => { c.k = k; return item(c, n, !!f.id); }));
      more.hidden = hits.length <= limit;
    },
  };
}

// ---- start -----------------------------------------------------------------------------------------------------------------------------
controls(); figures(); search(); board();
if ($("#compare")) PAGE = comparePage($("#compare"));
if ($("#sentences")) PAGE = sentencesPage($("#sentences"));
apply(false); spy();
let w0 = innerWidth, rt; addEventListener("resize", () => { if (innerWidth !== w0) { w0 = innerWidth; clearTimeout(rt); rt = setTimeout(draw, 120); } });
if (D.fonts && D.fonts.ready) D.fonts.ready.then(draw);
if (location.hash) { const e = D.getElementById(location.hash.slice(1)); if (e) requestAnimationFrame(() => e.scrollIntoView()); }
})();
