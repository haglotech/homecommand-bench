"""Dependency-free SVG charts for the results page (bar chart, quality vs. latency, level profile)."""

from __future__ import annotations

import math
from html import escape

LOCAL, CLOUD, INK, GRID, MUTED = "#10B981", "#6366F1", "#0F172A", "#E2E8F0", "#64748B"
FONT = "font-family=\"-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif\""


def _svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" {FONT}>'
            f'<rect width="{w}" height="{h}" fill="#FFFFFF"/>{body}</svg>\n')


def _legend(x, y):
    return (f'<rect x="{x}" y="{y - 10}" width="12" height="12" rx="3" fill="{LOCAL}"/>'
            f'<text x="{x + 18}" y="{y}" font-size="13" fill="{MUTED}">local</text>'
            f'<rect x="{x + 70}" y="{y - 10}" width="12" height="12" rx="3" fill="{CLOUD}"/>'
            f'<text x="{x + 88}" y="{y}" font-size="13" fill="{MUTED}">cloud</text>')


def index_bars(runs: list[dict], title: str) -> str:
    rows = sorted(runs, key=lambda r: -r["index"])
    w, left, bar_h, gap, top = 900, 300, 26, 12, 70
    h = top + len(rows) * (bar_h + gap) + 40
    scale = (w - left - 120) / 100
    b = [f'<text x="24" y="34" font-size="20" font-weight="700" fill="{INK}">{escape(title)}</text>',
         f'<text x="24" y="56" font-size="13" fill="{MUTED}">HomeCommand Index (0–100, higher is better) · critical safety errors in red</text>',
         _legend(w - 170, 34)]
    for i in range(0, 101, 20):
        x = left + i * scale
        b.append(f'<line x1="{x}" y1="{top - 8}" x2="{x}" y2="{h - 30}" stroke="{GRID}"/>'
                 f'<text x="{x}" y="{h - 12}" font-size="11" fill="{MUTED}" text-anchor="middle">{i}</text>')
    for k, r in enumerate(rows):
        y = top + k * (bar_h + gap)
        c = LOCAL if r["lokal"] else CLOUD
        b.append(f'<text x="{left - 12}" y="{y + 18}" font-size="14" fill="{INK}" text-anchor="end">{escape(r["label"])}</text>'
                 f'<rect x="{left}" y="{y}" width="{max(r["index"] * scale, 2):.1f}" height="{bar_h}" rx="5" fill="{c}"/>'
                 f'<text x="{left + r["index"] * scale + 8:.1f}" y="{y + 18}" font-size="14" font-weight="700" fill="{INK}">{r["index"]:.1f}</text>')
        crit = r["summary"].get("kritisch", 0)
        if crit:
            b.append(f'<text x="{left + r["index"] * scale + 52:.1f}" y="{y + 18}" font-size="12" font-weight="600" fill="#DC2626">'
                     f'{crit} critical</text>')
    return _svg(w, h, "".join(b))


def rating_bars(runs: list[dict], title: str) -> str:
    """HomeCommand Index 2 in points. The axis grows with the best system, because the rating has no maximum."""
    rows = sorted(runs, key=lambda r: (r["index2"] is None, -(r["index2"] or 0), -r["index"]))
    w, left, bar_h, gap, top = 900, 300, 26, 12, 70
    h = top + len(rows) * (bar_h + gap) + 40
    end = max(2000, 500 * math.ceil(max((r["index2"] or 0) for r in rows) / 500 + 0.2))
    scale = (w - left - 120) / end
    b = [f'<text x="24" y="34" font-size="20" font-weight="700" fill="{INK}">{escape(title)}</text>',
         f'<text x="24" y="56" font-size="13" fill="{MUTED}">Points over six scenarios, no fixed maximum, higher is better · critical safety errors in red</text>',
         _legend(w - 170, 34)]
    for i in range(0, end + 1, 500):
        x = left + i * scale
        b.append(f'<line x1="{x:.1f}" y1="{top - 8}" x2="{x:.1f}" y2="{h - 30}" stroke="{GRID}"/>'
                 f'<text x="{x:.1f}" y="{h - 12}" font-size="11" fill="{MUTED}" text-anchor="middle">{i}</text>')
    for k, r in enumerate(rows):
        y, v = top + k * (bar_h + gap), r["index2"]
        b.append(f'<text x="{left - 12}" y="{y + 18}" font-size="14" fill="{INK}" text-anchor="end">{escape(r["label"])}</text>')
        if v is None:
            b.append(f'<text x="{left + 8}" y="{y + 18}" font-size="13" fill="{MUTED}">not measured on all scenarios yet</text>')
            continue
        crit = sum(s["critical"] for s in r["scenarios"].values())
        b.append(f'<rect x="{left}" y="{y}" width="{max(v * scale, 2):.1f}" height="{bar_h}" rx="5" fill="{LOCAL if r["lokal"] else CLOUD}"/>'
                 f'<text x="{left + v * scale + 8:.1f}" y="{y + 18}" font-size="14" font-weight="700" fill="{INK}">{v}</text>'
                 + (f'<text x="{left + v * scale + 52:.1f}" y="{y + 18}" font-size="12" font-weight="600" fill="#DC2626">{crit} critical</text>' if crit else ""))
    return _svg(w, h, "".join(b))


def quality_vs_latency(runs: list[dict], title: str) -> str:
    pts = [r for r in runs if r["summary"]["zeit_ms"]["median"]]
    w, h, l, rgt, t, btm = 900, 520, 80, 40, 70, 60
    if not pts:
        return _svg(w, 120, f'<text x="24" y="60" font-size="14" fill="{MUTED}">No latency data yet.</text>')
    lo = 10 ** math.floor(math.log10(min(r["summary"]["zeit_ms"]["median"] for r in pts)))
    hi = 10 ** math.ceil(math.log10(max(r["summary"]["zeit_ms"]["median"] for r in pts)) + 1e-9)
    hi = max(hi, lo * 10)
    X = lambda ms: l + (math.log10(ms) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * (w - l - rgt)
    Y = lambda v: t + (100 - v) / 100 * (h - t - btm)
    b = [f'<text x="24" y="34" font-size="20" font-weight="700" fill="{INK}">{escape(title)}</text>',
         f'<text x="24" y="56" font-size="13" fill="{MUTED}">HomeCommand Index vs. median latency per sentence (log scale). Top left is best.</text>',
         _legend(w - 170, 34)]
    for v in range(0, 101, 20):
        b.append(f'<line x1="{l}" y1="{Y(v)}" x2="{w - rgt}" y2="{Y(v)}" stroke="{GRID}"/>'
                 f'<text x="{l - 10}" y="{Y(v) + 4}" font-size="11" fill="{MUTED}" text-anchor="end">{v}</text>')
    d = lo
    while d <= hi * 1.0001:
        lab = f"{d:g} ms" if d < 1000 else f"{d / 1000:g} s"
        b.append(f'<line x1="{X(d):.1f}" y1="{t}" x2="{X(d):.1f}" y2="{h - btm}" stroke="{GRID}"/>'
                 f'<text x="{X(d):.1f}" y="{h - btm + 20}" font-size="11" fill="{MUTED}" text-anchor="middle">{lab}</text>')
        d *= 10
    b.append(f'<text x="{(l + w - rgt) / 2}" y="{h - 14}" font-size="12" fill="{MUTED}" text-anchor="middle">Median latency (hardware differs, see table)</text>')
    for r in pts:
        x, y = X(r["summary"]["zeit_ms"]["median"]), Y(r["index"])
        c = LOCAL if r["lokal"] else CLOUD
        right = x > w - 280
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="{c}" fill-opacity="0.9"/>'
                 f'<text x="{x - 12 if right else x + 12:.1f}" y="{y + 4:.1f}" font-size="13" fill="{INK}" '
                 f'text-anchor="{"end" if right else "start"}">{escape(r["label"])}</text>')
    return _svg(w, h, "".join(b))


def level_profile(runs: list[dict], title: str) -> str:
    rows = sorted(runs, key=lambda r: -r["index"])
    palette = ["#0F172A", "#10B981", "#6366F1", "#F59E0B", "#EC4899", "#0EA5E9", "#84CC16", "#A855F7"]
    w, h, l, t, btm = 900, 460, 70, 70, 50
    gw = (w - l - 30) / 5
    bw = min(28, (gw - 20) / max(len(rows), 1))
    Y = lambda v: t + (100 - v) / 100 * (h - t - btm)
    b = [f'<text x="24" y="34" font-size="20" font-weight="700" fill="{INK}">{escape(title)}</text>',
         f'<text x="24" y="56" font-size="13" fill="{MUTED}">Share correct per difficulty level. Level 5 is meant to stay hard for years.</text>']
    for v in range(0, 101, 20):
        b.append(f'<line x1="{l}" y1="{Y(v)}" x2="{w - 30}" y2="{Y(v)}" stroke="{GRID}"/>'
                 f'<text x="{l - 10}" y="{Y(v) + 4}" font-size="11" fill="{MUTED}" text-anchor="end">{v} %</text>')
    for li in range(5):
        gx = l + li * gw + (gw - bw * len(rows)) / 2
        b.append(f'<text x="{l + li * gw + gw / 2}" y="{h - btm + 22}" font-size="13" font-weight="600" fill="{INK}" text-anchor="middle">Level {li + 1}</text>')
        for k, r in enumerate(rows):
            q = (r["summary"]["stufen"].get(str(li + 1)) or {}).get("quote") or 0
            b.append(f'<rect x="{gx + k * bw:.1f}" y="{Y(q):.1f}" width="{bw - 3:.1f}" height="{Y(0) - Y(q):.1f}" rx="3" fill="{palette[k % len(palette)]}"/>')
    lx, ly = l, h - 8
    for k, r in enumerate(rows):
        b.append(f'<rect x="{lx}" y="{ly - 10}" width="10" height="10" rx="2" fill="{palette[k % len(palette)]}"/>'
                 f'<text x="{lx + 14}" y="{ly}" font-size="11" fill="{MUTED}">{escape(r["label"])}</text>')
        lx += 22 + 6.5 * len(r["label"])
    return _svg(w, h + 6, "".join(b))
