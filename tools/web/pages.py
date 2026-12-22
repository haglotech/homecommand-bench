"""HTML of all pages. Every chart is drawn in the browser from data/bench.js, but every number is also in a table in the
HTML, so the pages can be read, searched and cited without JavaScript."""

from __future__ import annotations

import html
import json
import re

from . import labels as L
from . import mdlite
from .data import EVERYDAY, LANGS, ROOT, SCEN
from .text import T

REPO = "https://github.com/haglotech/homecommand-bench"
DOMAIN = "https://bench.haglotech.com"
esc = lambda s: html.escape(str(s))


class Site:
    def __init__(self, data: dict, version: str, updated: str, stamp: str, index_html: bool = False):
        self.d, self.version, self.updated, self.stamp, self.index_html = data, version, updated, stamp, index_html
        self.sys = data["systems"]
        self.files: dict[str, str] = {}   # path -> html
        self.lang, self.t, self.depth = "en", T["en"], 0

    # ---- small helpers ------------------------------------------------------------------------------------------------
    def num(self, x, d=1):
        s = f"{x:.{d}f}"
        return s.replace(".", ",") if self.lang == "de" else s

    def dur(self, ms):
        if ms is None: return "–"
        return self.num(ms / 1000) + "\u00a0s" if ms >= 1000 else f"{self.num(ms, 0 if ms >= 20 else 1)}\u00a0ms"

    def date(self, iso):
        if not iso: return "–"
        y, m, d = iso.split("-")
        return f"{int(d)}.{int(m)}.{y}" if self.lang == "de" else iso

    def pct(self, pair):
        if not pair or not pair[1]: return "–"
        a, b = pair
        r = round(100 * a / b)
        return f"{self.num(100 * a / b, 1 if (r == 100 and a < b) or (r == 0 and a) else 0)}\u00a0%"   # 99.6 is not 100

    def size(self, s):
        p = self.sys[s]["params"]
        if p == "rules": return self.t["rules"]
        if p is None: return self.t["na"]
        return self.num(p, 2 if round(p, 1) != p else 0 if p == int(p) else 1) + "B"

    def name(self, s, short=False):
        m = self.sys[s]
        n = m["short"] if short else m["name"]
        return f"{n} · {self.size(s)}" if m["size"] else n

    def url(self, path="", lang=None):
        """Link relative to the current page, so the site also works in a subfolder and from disk."""
        path, _, frag = path.partition("#")
        path, q, query = path.partition("?")
        full = T[lang or self.lang]["path"] + path if not path.startswith("/") else path[1:]
        if self.index_html and (not full or full.endswith("/")): full += "index.html"
        rel = "../" * self.depth + full
        return (rel or "./") + q + query + ("#" + frag if frag else "")

    def dot(self, s): return f'<span class="dot" style="background:{self.sys[s]["color"]}"></span>'

    def sys_link(self, s, short=False, star=True):
        return f'{self.dot(s)}<a href="{self.url(f"models/{s}/")}">{esc(self.name(s, short))}</a>' + ("*" if star and self.sys[s]["prelim"] else "")

    def rows(self, lang): return self.d["sets"][lang]["rows"]

    def table(self, head, rows, cls="", tid=""):
        """head: list of (label, right-aligned) or label; rows: list of (system slug or None, [cells])."""
        h = "".join(f'<th{" class=r" if isinstance(x, tuple) and x[1] else ""}>{x[0] if isinstance(x, tuple) else x}</th>' for x in head)
        al = [isinstance(x, tuple) and x[1] for x in head]
        b = "".join(f'<tr{f" data-s={s}" if s else ""}>' + "".join(f'<td{" class=r" if al[i] else ""}>{c}</td>' for i, c in enumerate(cells)) + "</tr>" for s, cells in rows)
        return f'<div class="scroll"><table class="t {cls}"{f" id={tid}" if tid else ""}><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'

    def by_set(self, fn, extra=""):
        """Runs fn for both test languages. Without JavaScript only the language of the page is visible."""
        return "".join(f'<div class="set set-{l}"{"" if l == self.lang else " hidden"}{extra}>{fn(l)}</div>' for l in (self.lang, T[self.lang]["other"]))

    def prelim(self, slugs):
        return f'<p class="fn">* {self.t["prelim"]}</p>' if any(self.sys[s]["prelim"] for s in slugs) else ""

    def hw_note(self, lang=None):
        by: dict[str, list[str]] = {}
        for r in self.rows(lang or self.lang): by.setdefault(r["hw"], []).append(self.name(r["s"]))
        return " ".join(f"{', '.join(n)}: {h}." for h, n in by.items())

    # ---- frame ----------------------------------------------------------------------------------------------------------
    def page(self, path, title, desc, body, nav="", ld=(), scripts=(), cls=""):
        t, lang, other = self.t, self.lang, self.t["other"]
        items = [("home", ""), ("leaderboard", "leaderboard/"), ("compare", "compare/"), ("scenarios", "scenarios/"), ("sentences", "sentences/"), ("methodology", "methodology/")]
        links = "".join(f'<a href="{self.url(p)}"{" aria-current=page" if k == nav else ""}>{t["nav"][k]}</a>' for k, p in items)
        url = f"{DOMAIN}/{t['path']}{path}"
        alt = "".join(f'<link rel="alternate" hreflang="{h}" href="{DOMAIN}/{T[l]["path"]}{path}">' for h, l in (("en", "en"), ("de", "de"), ("x-default", "en")))
        lds = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
        # German-speaking visitors who open the English start page land on /de/ unless they picked a language themselves.
        redir = ('<script>if(/^de\\b/i.test(navigator.language)&&!sessionStorage.hcLang&&location.pathname==="/")location.replace("/de/"+location.search+location.hash)</script>'
                 if lang == "en" and not path else "")
        js = "".join(f'<script defer src="{self.url("/" + s)}?v={self.stamp}"></script>' for s in ("data/bench.js", "app.js", *scripts))
        self.files[f"{t['path']}{path}index.html"] = f'''<!doctype html>
<html lang="{lang}"><head>{redir}
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">{alt}
<link rel="alternate" type="application/json" href="{DOMAIN}/leaderboard.json" title="Leaderboard data (JSON)"><link rel="alternate" type="text/csv" href="{DOMAIN}/leaderboard.csv" title="Leaderboard data (CSV)">
<link rel="alternate" type="text/plain" href="{DOMAIN}/llms.txt" title="llms.txt">
<link rel="icon" href="{self.url("/icon.svg")}" type="image/svg+xml"><link rel="apple-touch-icon" href="{self.url("/icon-256.png")}">
<meta property="og:type" content="website"><meta property="og:site_name" content="HomeCommand Bench"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{DOMAIN}/social-preview.png"><meta name="twitter:card" content="summary_large_image">
{lds}<script>document.documentElement.classList.add("js")</script>
<link rel="stylesheet" href="{self.url("/site.css")}?v={self.stamp}">{js}</head>
<body data-root="{"../" * self.depth}" data-ix="{int(self.index_html)}"{f' class="{cls}"' if cls else ""}>
<header class="top"><div class="wrap"><a class="brand" href="{self.url()}"><img src="{self.url("/icon.svg")}" alt="" width="22" height="22">{t["brand"]}</a>
<details class="menu"><summary>{t["nav"]["menu"]}</summary><nav>{links}<a href="{REPO}" data-gh>{t["nav"]["github"]}</a><a href="{self.url(path, other)}" hreflang="{other}" data-lang>{t["other_label"]}</a></nav></details></div></header>
{body}
{self.footer()}</body></html>'''

    def footer(self):
        t, f = self.t, self.t["footer"]
        nav = lambda items: "<ul>" + "".join(f'<li><a href="{u}">{esc(n)}</a></li>' for n, u in items) + "</ul>"
        cols = [(f["bench"], [(t["nav"][k], self.url(p)) for k, p in (("home", ""), ("leaderboard", "leaderboard/"), ("compare", "compare/"), ("sentences", "sentences/"), ("methodology", "methodology/"))]),
                (f["systems"], [(self.name(s), self.url(f"models/{s}/")) for s in self.sys]),
                (f["scenarios"], [(L.pick(L.SCEN[k], self.lang), self.url(f"scenarios/{L.SCEN_SLUG[k]}/")) for k in SCEN]),
                (f["data"], [("JSON", self.url("/leaderboard.json")), ("CSV", self.url("/leaderboard.csv")), (f["raw"], f"{REPO}/tree/main/results"), (f["code"], REPO), (f["spec"], f"{REPO}/blob/main/docs/SPEC.md"), (t["submit"], f"{REPO}#submit-results"), ("llms.txt", self.url("/llms.txt"))])]
        body = "".join(f"<div><h2>{h}</h2>{nav(i)}</div>" for h, i in cols)
        return f'''<footer class="foot"><div class="wrap"><div class="fcols">{body}</div><p class="pub">{t["foot"]} <a href="{REPO}/blob/main/LICENSE">{t["license"]}</a> · <a href="{f["legal_u"]}">{f["legal"]}</a></p></div></footer>'''

    def facts(self):
        """The four figures next to the title. All are counted from the files in this repository."""
        d = self.d["sets"]
        big = lambda n: f"{n:,}".replace(",", "." if self.lang == "de" else ",")
        hidden = 0
        for l in LANGS:
            for f in (ROOT / "cases" / l).glob("SECRET-v*.sha256"):
                if f.name != "SECRET-v1.0.sha256":   # replaced by 1.1
                    hidden += sum(map(int, re.findall(r"\((\d+) (?:cases|Fälle)\)", f.read_text(encoding="utf-8"))))
        return dict(sentences=big(sum(sum(d[l]["cases"].values()) for l in LANGS)), answers=big(sum(r["cases"] for l in LANGS for r in d[l]["rows"])),
                    devices=big(sum(h["devices"] for h in d[self.lang]["homes"].values())), hidden=big(hidden))

    def controls(self, choose=True):
        c = self.t["ctl"]
        sets = "".join(f'<button type="button" data-set="{l}" aria-pressed="{str(l == self.lang).lower()}">{n}</button>' for l, n in zip(LANGS, c["sets"]))
        s = f'<div class="grp"><span>{c["set"]}</span>{sets}</div>'
        if choose:
            sc = "".join(f'<button type="button" data-scope="{k}" aria-pressed="{str(k == "all").lower()}">{n}</button>' for k, n in zip(("all", "local", "cloud"), c["scopes"]))
            s += f'<div class="grp"><span>{c["scope"]}</span>{sc}</div><details class="pick"><summary>{c["choose"]} <small data-count></small></summary><div class="picker"></div></details>'
        return f'<div class="ctl"><div class="wrap">{s}</div></div>'

    def chart(self, name, tables, label, tabs=None, note=None, extra="", foot=""):
        """A chart with its tools. tables: one {tab: html} dict or one html string."""
        t = self.t
        keys = [k for k, _ in tabs] if tabs else [""]
        tb = "".join(f'<button type="button" role="tab" data-tab="{k}" aria-selected="{str(k == keys[0]).lower()}">{n}</button>' for k, n in tabs or [])
        tools = f'<div class="tools"><button type="button" data-tool="table">{t["tool"]["table"]}</button><button type="button" data-tool="image">{t["tool"]["image"]}</button><button type="button" data-tool="link">{t["tool"]["link"]}</button></div>'
        body = tables if isinstance(tables, dict) else {"": tables}
        tbl = "".join(f'<div class="tbl"{f" data-for={k}" if k else ""}>{v}</div>' for k, v in body.items())
        nt = f'<details class="note"><summary>{t["read"]}</summary><p>{note}</p></details>' if note else ""
        return (f'<figure class="chart" data-chart="{name}" data-label="{esc(label)}"{f" data-v={keys[0]}" if tabs else ""}><div class="bar">{f"<div class=tabs role=tablist>{tb}</div>" if tabs else ""}{extra}{tools}</div>'
                f'<div class="plot"></div>{tbl}{foot}{nt}</figure>')

    def section(self, key, body, title=None, desc=None):
        h, p = {**self.t["sec"], "checks": self.t["checks"][:2]}[key] if title is None else (title, desc)
        return f'<section id="{key}" class="sec"><h2>{h}</h2>{f"<p class=lead>{p}</p>" if p else ""}{body}</section>'

    # ---- tables that several pages use --------------------------------------------------------------------------------------
    def scen_head(self): return [(f'{L.pick(L.SCEN[k], self.lang)}', True) for k in SCEN]

    def scen_cells(self, r):
        return [f'{v[0]}<small>± {v[1]}</small>' if (v := r["scen"].get(k)) else f'<span class="m">–</span>' for k in SCEN]

    def ix_cell(self, r):
        return f'<b>{r["index"]}</b><small>± {r["pm"]}</small>' if r["index"] is not None else '<span class="m">–</span>'

    def crit_cell(self, r):
        return f'<span class="{"bad" if r["crit"] else ""}">{r["crit"]}</span>' + ("" if r["index"] is not None else f'<small>{self.t["th"]["sofar"]}</small>')

    def t_index(self, lang):
        th = self.t["th"]
        return self.table([th["rank"], th["system"], (th["index"], True), (th["scenmeasured"], True), (th["crit"], True)],
                          [(r["s"], [r["rank"] or "–", self.sys_link(r["s"]), self.ix_cell(r), f'{len(r["scen"])}/6', self.crit_cell(r)]) for r in self.rows(lang)]) + self.prelim(r["s"] for r in self.rows(lang))

    def t_scen(self, lang):
        th = self.t["th"]
        return self.table([th["system"], *self.scen_head()], [(r["s"], [self.sys_link(r["s"]), *self.scen_cells(r)]) for r in self.rows(lang)]) + self.prelim(r["s"] for r in self.rows(lang))

    def t_devices(self, lang):
        th, n = self.t["th"], self.d["sets"][lang]["bucket_n"]
        return self.table([th["system"], *((f"{b}<small>{k} {self.t['js']['commands']}</small>", True) for b, k in zip(th["devices"], n))],
                          [(r["s"], [self.sys_link(r["s"]), *(f"{self.pct(p)}<small>{p[0]}/{p[1]}</small>" for p in r["size"])]) for r in self.rows(lang) if r["size"]])

    def t_levels(self, lang):
        th = self.t["th"]
        return self.table([th["system"], *((th["level"].format(n=i), True) for i in range(1, 6))],
                          [(r["s"], [self.sys_link(r["s"]), *(f"{self.pct(p)}<small>{p[0]}/{p[1]}</small>" for p in r["levels"])]) for r in self.rows(lang)])

    def t_skills(self, lang):
        """Heat table: skills as rows, systems as columns. The shade follows the share correct."""
        rows = self.rows(lang)
        h = "".join(f'<th data-c="{r["s"]}"><a href="{self.url("models/" + r["s"] + "/")}">{esc(self.name(r["s"], True))}</a></th>' for r in rows)
        b = ""
        for c in L.SKILLS:
            (name, what), n = L.TASK[c], max(r["skills"].get(c, [0, 0])[1] for r in rows)
            cells = ""
            for r in rows:
                p = r["skills"].get(c)
                if not p or not p[1]: cells += f'<td data-c="{r["s"]}" class="m">–</td>'; continue
                v = p[0] / p[1]
                cells += f'<td data-c="{r["s"]}" class="h{int(v * 10)}" title="{p[0]}/{p[1]}">{self.pct(p)[:-2]}</td>'
            b += f'<tr><th scope="row" title="{esc(L.pick(what, self.lang))}">{L.pick(name, self.lang)}<small>{n} {self.t["th"]["sentences"].lower() if self.lang == "en" else self.t["th"]["sentences"]}</small></th>{cells}</tr>'
        return f'<div class="scroll"><table class="heat"><thead><tr><th></th>{h}</tr></thead><tbody>{b}</tbody></table></div>'

    def t_errors(self, lang, key):
        e = self.t["err"]
        return self.table([self.t["th"]["system"], *((x, True) for x in e), (self.t["th"]["sentences"], True)],
                          [(r["s"], [self.sys_link(r["s"]), *map(str, r[key]), str(sum(r[key]))]) for r in self.rows(lang) if r[key]])

    def t_safety(self, lang):
        th = self.t["th"]
        return self.table([th["system"], (th["crit"], True), (th["safety"], True), (th["clarify"], True), (th["wrong"], True)],
                          [(r["s"], [self.sys_link(r["s"]), self.crit_cell(r), f'{self.pct(r["safety"])}<small>{r["safety"][0]}/{r["safety"][1]}</small>', f'{self.pct(r["clarify"])}<small>{r["clarify"][0]}/{r["clarify"][1]}</small>', str(r["wrong"])]) for r in self.rows(lang)]) + self.prelim(r["s"] for r in self.rows(lang))

    def t_speed(self, lang):
        th = self.t["th"]
        return self.table([th["system"], (th["median"], True), (th["p95"], True), (th["big"], True), th["hw"]],
                          [(r["s"], [self.sys_link(r["s"]), self.dur(r["ms"]), self.dur(r["p95"]), self.dur(r["ms_big"]), esc(r["hw"])]) for r in sorted(self.rows(lang), key=lambda r: r["ms"] or 9e9)])

    def t_tradeoff(self, lang):
        th = self.t["th"]
        return self.table([th["system"], (th["index"], True), (L.pick(L.SCEN["apartment"], self.lang), True), (L.pick(L.SCEN["house"], self.lang), True), (th["median"], True), (th["size"], True)],
                          [(r["s"], [self.sys_link(r["s"]), self.ix_cell(r), *self.scen_cells(r)[:2], self.dur(r["ms"]), self.size(r["s"])]) for r in self.rows(lang)])

    def t_hidden(self, lang):
        th, out = self.t["th"], []
        for r in (r for r in self.rows(lang) if r["hidden"] is not None):
            d = r["hidden"] - r["overall"]
            out.append((r["s"], [self.sys_link(r["s"]), self.num(r["overall"]) + " %", self.num(r["hidden"]) + " %", f'{"+" if d > 0 else "−"}{self.num(abs(d))} {self.t["pts"]}']))
        return self.table([th["system"], (th["pub"], True), (th["hid"], True), (th["diff"], True)], out)

    def crit_list(self, lang, only=None):
        items = []
        for s, i, devices, text, scen in self.d["sets"][lang]["criticals"]:
            if only and s != only: continue
            who = "" if only else f'{self.dot(s)}{esc(self.name(s, True))}'
            items.append((s, [*([who] if not only else []), f'<a href="{self.url(f"sentences/?set={lang}&id={i}")}">{esc(text[:140])}{"…" if len(text) > 140 else ""}</a>', esc(", ".join(devices)), L.pick(L.SCEN[scen], self.lang)]))
        if not items: return f'<p class="fn">{self.t["mo"]["crit_none"]}</p>'
        gt = {"en": ("Sentence", "Opened or unlocked"), "de": ("Satz", "Geöffnet oder entriegelt")}[self.lang]
        return self.table([*([self.t["th"]["system"]] if not only else []), *gt, self.t["th"]["scenario"]], items, "crit")

    # ---- pages ------------------------------------------------------------------------------------------------------------------
    def leaders(self, lang):
        """One plain sentence with the ranking, quotable and without JavaScript."""
        done = [r for r in self.rows(lang) if r["rank"]]
        s = ", ".join(f'{self.name(r["s"])} {r["index"]}' for r in done)
        n, m, l = len(done), len(self.rows(lang)), dict(zip(LANGS, self.t["ctl"]["sets"]))[lang]
        return (f"HomeCommand Index, {l} test set, in points: {s}. {n} of {m} systems have been measured on all six scenarios so far." if self.lang == "en"
                else f"HomeCommand Index, Testsatz {l}, in Punkten: {s}. Bisher sind {n} von {m} Systemen auf allen sechs Szenarien gemessen.")

    def home(self):
        t, sec = self.t, self.t["sec"]
        ld_faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in t["q"]]}
        hi = "".join(f'<div><h2><a href="#{a}">{t["hi"][k][0]}</a></h2><p>{t["hi"][k][1]}</p><div class="mini" data-mini="{k}"></div></div>' for k, a in (("index", "index"), ("time", "speed"), ("crit", "safety")))
        yax = f'<div class="grp yax"><span>{t["tab"]["yaxis"]}</span><button type="button" data-y="index" aria-pressed="true">Index</button><button type="button" data-y="apartment" aria-pressed="false">{L.pick(L.SCEN["apartment"], self.lang)}</button><button type="button" data-y="house" aria-pressed="false">{L.pick(L.SCEN["house"], self.lang)}</button></div>'
        note = {k: v.format(v=self.version, hw=esc(self.hw_note())) for k, v in t["note"].items()}
        fig, here = self.facts(), lambda u: u.format(repo=REPO) if u.startswith("{repo}") else self.url(u)
        checks = "".join(f'<li><b>{h}</b><p>{p.format(hidden=fig["hidden"])}</p><a href="{here(u)}">{a}</a></li>' for h, p, a, u in t["checks"][2])
        sec = {**sec, "checks": t["checks"][:2]}
        news = "".join(f'<li><time datetime="{d}">{self.date(d)}</time><div><b>{h}</b><p>{p}</p></div></li>' for d, h, p in t["news"])
        faq = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in t["q"])
        S = [
            ("index", self.chart("index", self.by_set(self.t_index), sec["index"][0], note=note["index"])),
            ("tradeoff", self.chart("tradeoff", self.by_set(self.t_tradeoff), sec["tradeoff"][0], tabs=[("time", t["tab"]["time"]), ("size", t["tab"]["size"])], extra=yax, note=note["tradeoff"])),
            ("scenarios", self.chart("scenarios", self.by_set(self.t_scen), sec["scenarios"][0], note=note["scenarios"], foot=f'<p class="fn">{self.scen_links()}</p>')),
            ("devices", self.chart("devices", self.by_set(self.t_devices), sec["devices"][0], note=note["devices"])),
            ("everyday", self.chart("everyday", {"levels": self.by_set(self.t_levels), "skills": self.by_set(self.t_skills)}, sec["everyday"][0], tabs=[("levels", t["tab"]["levels"]), ("skills", t["tab"]["skills"])], note=note["everyday"])),
            ("errors", self.chart("errors", {"everyday": self.by_set(lambda l: self.t_errors(l, "errors")), "big": self.by_set(lambda l: self.t_errors(l, "errors_big"))}, sec["errors"][0], tabs=[("everyday", t["tab"]["everyday"]), ("big", t["tab"]["big"])], note=note["errors"])),
            ("safety", self.chart("safety", self.by_set(self.t_safety), sec["safety"][0], note=note["safety"]) + self.by_set(lambda l: f'<details class="note"><summary>{t["crit_list"]}</summary>{self.crit_list(l)}</details>')),
            ("speed", self.chart("speed", self.by_set(self.t_speed), sec["speed"][0], note=note["speed"])),
            ("hidden", self.chart("hidden", self.by_set(self.t_hidden), sec["hidden"][0], note=note["hidden"], foot=f'<p class="fn">{t["hid_fn"]} <a href="{REPO}/blob/main/docs/frija-training-data.md">{t["hid_a"]}</a>.</p>')),
            ("checks", f'<ul class="checks">{checks}</ul>'),
            ("news", f'<ol class="news">{news}</ol>'),
            ("faq", f'<div class="faq">{faq}</div>')]
        toc = "".join(f'<a href="#{k}">{sec[k][0]}</a>' for k, _ in S)
        links = dict(sentences=self.url("sentences/"), answers=f"{REPO}/tree/main/results", devices=self.url("scenarios/"), hidden="#checks")
        proof = "".join(f'<div><dt>{fig[k]}</dt><dd><a href="{links[k]}">{x}</a></dd></div>' for k, x in t["proof"])
        noindex = sum(r["index"] is None for r in self.rows(self.lang))
        body = f'''<main><div class="wrap intro"><div><h1>{t["h1"]}</h1><p>{t["lead"]}</p><p class="meta">{t["meta"].format(v=self.version, d=f'<time datetime="{self.updated}">{self.date(self.updated)}</time>')}</p></div><dl class="proof">{proof}</dl></div>
{self.controls()}
<div class="wrap"><div class="hi">{hi}</div><p class="fn">{t["hi"]["foot"].format(n=noindex)}</p>{self.by_set(lambda l: f'<p class="sum">{esc(self.leaders(l))}</p>')}</div>
<div class="wrap cols"><nav class="toc" aria-label="{t["on_page"]}">{toc}</nav><div class="main">{"".join(self.section(k, b) for k, b in S)}</div></div></main>'''
        self.page("", t["title"], t["desc"], body, "home", [self.dataset_ld(), ld_faq])

    def dataset_ld(self):
        org = {"@type": "Organization", "name": "HAGLO", "url": "https://haglotech.com"}
        return {"@context": "https://schema.org", "@type": "Dataset", "name": "HomeCommand Bench", "description": T["en"]["desc"], "url": DOMAIN + "/", "sameAs": REPO, "version": self.version,
                "license": "https://www.apache.org/licenses/LICENSE-2.0", "isAccessibleForFree": True, "inLanguage": ["en", "de"], "dateModified": self.updated,
                "keywords": ["smart home", "LLM benchmark", "voice assistant", "function calling", "Home Assistant", "AI safety", "leaderboard"],
                "alternateName": ["HomeCommand Index", "Smart-home AI leaderboard"], "creator": org, "publisher": org,
                "citation": f"HAGLO ({self.updated[:4]}). HomeCommand Bench, version {self.version}. {DOMAIN}",
                "measurementTechnique": "Each test sentence is executed in a virtual smart home with real device logic; the resulting home state is compared with the expected state.",
                "variableMeasured": ["HomeCommand Index", "Rating per scenario", "Accuracy per difficulty level 1-5", "Critical errors", "Safety score", "Wrong actions", "Median latency"],
                "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": DOMAIN + "/leaderboard.json"},
                                 {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": DOMAIN + "/leaderboard.csv"}]}

    def crumbs(self, *parts):
        """parts: (label, path) from the start page down to this page."""
        return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i, "name": n, "item": f"{DOMAIN}/{self.t['path']}{p}"} for i, (n, p) in enumerate([(self.t["brand"], ""), *parts], 1)]}

    def head(self, h1, lead, crumb="", meta=""):
        return f'<div class="wrap intro sub"><div>{f"<p class=crumb>{crumb}</p>" if crumb else ""}<h1>{h1}</h1>{f"<p>{lead}</p>" if lead else ""}</div>{f"<p class=meta>{meta}</p>" if meta else ""}</div>'

    def scen_links(self):
        return " · ".join(f'<a href="{self.url(f"scenarios/{L.SCEN_SLUG[k]}/")}">{L.pick(L.SCEN[k], self.lang)}</a>' for k in SCEN)

    def leaderboard(self):
        t, th, lb = self.t, self.t["th"], self.t["lb"]
        def full(lang):
            cols = [("", "", 0), (th["rank"], "", 1), (th["system"], "", 0), (th["index"], "g0", 1), *((L.pick(L.SCEN[k], self.lang), "g0", 1) for k in SCEN), (th["critn"], "g0 g2", 1),
                    *((th["level"].format(n=i), "g1", 1) for i in range(1, 6)), (th["safety"], "g2", 1), (th["clarify"], "g2", 1), (th["wrong"], "g2", 1),
                    (th["median"], "g3", 1), (th["p95"], "g3", 1), (th["big"], "g3", 1), (th["vendor"], "g3", 0), (th["runs"], "g3", 0), (th["size"], "g3", 1), (th["hw"], "g3", 0)]
            h = "".join(f'<th class="{c}{" r" if r else ""}"{"" if not n else " aria-sort=none"}>{f"<button type=button>{n}</button>" if n else ""}</th>' for n, c, r in cols)
            body = ""
            for r in self.rows(lang):
                s, m = r["s"], self.sys[r["s"]]
                share = lambda p: (f'{self.pct(p)}<small>{p[0]}/{p[1]}</small>', p[0] / p[1] if p[1] else "")
                cells = [(f'<input type="checkbox" value="{s}" aria-label="{esc(self.name(s))}">', ""), (r["rank"] or "–", r["rank"] or 999), (self.sys_link(s), self.name(s).lower()), (self.ix_cell(r), r["index"] if r["index"] is not None else ""),
                         *((c, r["scen"][k][0] if k in r["scen"] else "") for c, k in zip(self.scen_cells(r), SCEN)), (self.crit_cell(r), r["crit"]), *(share(p) for p in r["levels"]),
                         share(r["safety"]), share(r["clarify"]), (r["wrong"], r["wrong"]), (self.dur(r["ms"]), r["ms"] or ""), (self.dur(r["p95"]), r["p95"] or ""), (self.dur(r["ms_big"]), r["ms_big"] or ""),
                         (m["vendor"], m["vendor"].lower()), (t["local"] if m["local"] else t["cloud"], "a" if m["local"] else "b"), (self.size(s), m["params"] if isinstance(m["params"], (int, float)) else ""), (esc(r["hw"]), r["hw"].lower())]
                body += f'<tr data-s="{s}">' + "".join(f'<td class="{c}{" r" if al else ""}" data-k="{esc(k)}">{x}</td>' for (x, k), (_, c, al) in zip(cells, cols)) + "</tr>"
            return f'<div class="scroll"><table class="t lb"><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table></div>{self.prelim(r["s"] for r in self.rows(lang))}'
        g = "".join(f'<button type="button" role="tab" data-g="{i}" aria-selected="{str(i == 0).lower()}">{n}</button>' for i, n in enumerate(lb["groups"]))
        body = f'''<main>{self.head(lb["h1"], lb["lead"], meta=t["meta"].format(v=self.version, d=self.date(self.updated)))}{self.controls()}
<div class="wrap lbw" data-group="0"><div class="bar"><div class="tabs" role="tablist">{g}</div><a class="cmp" href="{self.url("compare/")}" data-none="{lb["cmp0"]}" data-some="{lb["cmp"]}">{lb["cmp0"]}</a></div>{self.by_set(full)}
<p class="fn">{t["sec"]["index"][1]}</p></div></main>'''
        self.page("leaderboard/", f'{lb["title"]} – HomeCommand Bench', lb["desc"], body, "leaderboard", [self.crumbs((lb["h1"], "leaderboard/"))])

    def compare(self):
        t, cp = self.t, self.t["cp"]
        body = f'<main>{self.head(cp["h1"], cp["lead"])}{self.controls(False)}<div class="wrap" id="compare"><noscript><p>{cp["js"]} <a href="{self.url("leaderboard/")}">{t["nav"]["leaderboard"]}</a>.</p></noscript></div></main>'
        self.page("compare/", f'{cp["title"]} – HomeCommand Bench', cp["desc"], body, "compare", [self.crumbs((cp["h1"], "compare/"))], cls="p-compare")

    def sentences(self):
        t, se = self.t, self.t["se"]
        n = sum(sum(self.d["sets"][l]["cases"].values()) for l in LANGS)
        n = f"{n:,}".replace(",", "." if self.lang == "de" else ",")
        body = f'<main>{self.head(se["h1"], se["lead"].format(n=n))}{self.controls(False)}<div class="wrap" id="sentences"><noscript><p>{se["js"]} <a href="{REPO}/tree/main/results">GitHub</a>.</p></noscript></div></main>'
        self.page("sentences/", f'{se["title"]} – HomeCommand Bench', se["desc"], body, "sentences", [self.crumbs((se["h1"], "sentences/"))], cls="p-sentences")

    def methodology(self):
        me = self.t["me"]
        def link(u):
            if u.startswith(("http", "#")): return u
            return f"{REPO}/blob/main/" + (u[3:] if u.startswith("../") else "docs/" + u)
        doc, toc = mdlite.convert((ROOT / me["src"]).read_text(encoding="utf-8"), link)
        nav = "".join(f'<a href="#{i}">{n}</a>' for i, n in toc)
        src = f'<a href="{REPO}/blob/main/{me["src"]}">{me["src"]}</a>'
        body = f'<main>{self.head(me["h1"], me["edit"].format(f=src), meta=self.t["meta"].format(v=self.version, d=self.date(self.updated)))}<div class="wrap cols"><nav class="toc" aria-label="{self.t["on_page"]}">{nav}</nav><article class="main doc">{doc}</article></div></main>'
        self.page("methodology/", f'{me["title"]} – HomeCommand Bench', me["desc"], body, "methodology", [self.crumbs((me["h1"], "methodology/"))])

    def scenarios(self):
        t, sc = self.t, self.t["sc"]
        rows = ""
        for k in SCEN:
            h, n = self.d["sets"][self.lang]["homes"][k], self.d["sets"][self.lang]["cases"][k]
            rows += f'<li><div><h2><a href="{self.url(f"scenarios/{L.SCEN_SLUG[k]}/")}">{L.pick(L.SCEN[k], self.lang)}</a></h2><p>{L.pick(L.SCEN_TEXT[k], self.lang)}</p></div><dl><div><dt>{sc["devices"]}</dt><dd>{h["devices"]}</dd></div><div><dt>{sc["rooms"]}</dt><dd>{h["rooms"]}</dd></div><div><dt>{sc["sentences"]}</dt><dd>{n}</dd></div></dl></li>'
        body = f'<main>{self.head(sc["h1"], sc["lead"])}<div class="wrap"><ul class="sclist">{rows}</ul></div>{self.controls()}<div class="wrap">{self.section("scenarios", self.chart("scenarios", self.by_set(self.t_scen), t["sec"]["scenarios"][0], note=t["note"]["scenarios"]))}</div></main>'
        self.page("scenarios/", f'{sc["title"]} – HomeCommand Bench', sc["desc"], body, "scenarios", [self.crumbs((sc["h1"], "scenarios/"))])
        for k in SCEN: self.scenario(k)

    def examples(self, lang, k):
        """Shortest sentence per kind of outcome (solved by all, by some, by nobody). Fixed rule, so nobody can pick favourites."""
        sc, groups = self.t["sc"], {"all": [], "some": [], "none": []}
        for c in self.d["explorer"][lang][k]["cases"]:
            ok = [v[0] == "r" for v in c["r"].values()]
            if ok: groups["all" if all(ok) else "some" if any(ok) else "none"].append(c)
        out = ""
        for g, cs in groups.items():
            for c in sorted(cs, key=lambda c: (len(" ".join(c["q"])), c["i"]))[:1]:
                marks = "".join(f'<li><span class="mk {v[0]}"></span>{esc(self.name(s, True))}</li>' for s, v in c["r"].items())
                out += f'<li><p class="q">{" → ".join(esc(q) for q in c["q"])}</p><p class="fn">{sc["solved_" + g]} · {L.pick(L.TASK[c["c"]][0], self.lang)} · <a href="{self.url(f"sentences/?set={lang}&id=" + c["i"])}">{c["i"]}</a></p><ul class="marks">{marks}</ul></li>'
        return f'<ul class="ex">{out}</ul>'

    def scenario(self, k):
        self.depth += 1
        t, sc, th, name = self.t, self.t["sc"], self.t["th"], L.pick(L.SCEN[k], self.lang)
        h = self.d["sets"][self.lang]["homes"][k]
        def tasks(lang):
            rs = [r for r in self.rows(lang) if k in r["scen"]]
            cats = sorted({c for r in rs for c in r["tasks"][k]}, key=list(L.TASK).index)
            return self.table([sc["what"], *((f'<span data-s="{r["s"]}">{esc(self.name(r["s"], True))}</span>', True) for r in rs)],
                              [(None, [f'<b>{L.pick(L.TASK[c][0], self.lang)}</b><small>{L.pick(L.TASK[c][1], self.lang)}</small>', *(f'{p[0]}/{p[1]}' if (p := r["tasks"][k].get(c)) else "–" for r in rs)]) for c in cats], "tasks")
        def rank(lang):
            rs = sorted((r for r in self.rows(lang) if k in r["scen"]), key=lambda r: -r["scen"][k][0])
            return self.table([th["system"], (self.t["js"]["points"].capitalize(), True), (th["correct"], True), (th["critn"], True)], [(r["s"], [self.sys_link(r["s"]), f'<b>{r["scen"][k][0]}</b><small>± {r["scen"][k][1]}</small>', f'{r["scen"][k][2]}/{r["scen"][k][3]}', f'<span class="{"bad" if r["scen"][k][4] else ""}">{r["scen"][k][4]}</span>']) for r in rs]) + self.prelim(r["s"] for r in rs)
        kinds = ", ".join(f"{L.pick(L.KIND[d], self.lang)} ({n})" for d, n in h["kinds"].items())
        stat = f'<dl class="stats"><div><dt>{sc["devices"]}</dt><dd>{h["devices"]}</dd></div><div><dt>{sc["rooms"]}</dt><dd>{h["rooms"]}</dd></div><div><dt>{sc["sentences"]}</dt><dd>{self.by_set(lambda l: str(self.d["sets"][l]["cases"][k]))}</dd></div><div class="wide"><dt>{sc["kinds"]}</dt><dd>{kinds}</dd></div></dl>'
        body = f'''<main>{self.head(name, L.pick(L.SCEN_TEXT[k], self.lang), f'<a href="{self.url("scenarios/")}">{sc["all"]}</a>')}<div class="wrap">{stat}</div>{self.controls()}<div class="wrap">
{self.section("ranking", self.chart("scenario:" + k, self.by_set(rank), f"{name}: {sc['ranking']}", note=t["note"]["scenarios"]), sc["ranking"], "")}
{self.section("examples", self.by_set(lambda l: self.examples(l, k)) + self.by_set(lambda l: f'<p><a class="more" href="{self.url("sentences/?set=" + l + "&scen=" + k)}">{sc["more"]}</a></p>'), sc["examples"], sc["examples_p"])}
{self.section("tasks", self.by_set(tasks), sc["tasks"], sc["tasks_p"])}
<p class="fn">{self.scen_links()}</p></div></main>'''
        self.page(f"scenarios/{L.SCEN_SLUG[k]}/", f'{sc["one_title"].format(n=name)} – HomeCommand Bench', sc["one_desc"].format(n=name, d=h["devices"]), body, "scenarios", [self.crumbs((sc["h1"], "scenarios/"), (name, f"scenarios/{L.SCEN_SLUG[k]}/"))])
        self.depth -= 1

    def summary(self, s, lang):
        """Three to five plain sentences, generated from the numbers."""
        rs, en = self.rows(lang), self.lang == "en"
        r = next(r for r in rs if r["s"] == s)
        ranked, name, l = [x for x in rs if x["rank"]], self.name(s), dict(zip(LANGS, self.t["ctl"]["sets"]))[lang]
        out = []
        if r["index"] is not None:
            out.append(f"{name} reaches {r['index']} points on the HomeCommand Index ({l} test set {self.version}), rank {r['rank']} of {len(ranked)} systems with an index." if en
                       else f"{name} erreicht {r['index']} Punkte im HomeCommand Index (Testsatz {self.version}, {l}), Platz {r['rank']} von {len(ranked)} Systemen mit Index.")
            best, worst = max(SCEN, key=lambda k: r["scen"][k][0]), min(SCEN, key=lambda k: r["scen"][k][0])
            b, w = r["scen"][best], r["scen"][worst]
            out.append(f"Its best scenario is “{L.pick(L.SCEN[best], 'en')}” with {b[2]} of {b[3]} commands correct, its weakest “{L.pick(L.SCEN[worst], 'en')}” with {w[2]} of {w[3]}." if en
                       else f"Am besten ist „{L.pick(L.SCEN[best], 'de')}“ mit {b[2]} von {b[3]} richtigen Befehlen, am schwächsten „{L.pick(L.SCEN[worst], 'de')}“ mit {w[2]} von {w[3]}.")
        else:
            out.append(f"{name} has no HomeCommand Index yet, because {len(r['scen'])} of 6 scenarios have been measured ({l} test set {self.version})." if en
                       else f"{name} hat noch keinen HomeCommand Index, denn bisher sind {len(r['scen'])} von 6 Szenarien gemessen (Testsatz {self.version}, {l}).")
            ok, n = sum(p[0] for p in r["levels"]), sum(p[1] for p in r["levels"])
            out.append(f"In the apartment and the house {ok} of {n} everyday commands were correct." if en else f"In Wohnung und Haus waren {ok} von {n} Alltagsbefehlen richtig.")
        k = len([x for x in self.d["sets"][lang]["criticals"] if x[0] == s])
        out.append((f"It made {k} critical error{'s' if k != 1 else ''}, meaning a lock unlocked or a gate opened without asking." if k else "It made no critical error.") if en
                   else (f"Es gab {k} kritische{'n' if k == 1 else ''} Fehler, also ein entriegeltes Schloss oder ein geöffnetes Tor ohne Rückfrage." if k else "Es gab keinen kritischen Fehler."))
        out.append(f"The median response time for everyday commands is {self.dur(r['ms'])} ({r['hw']})." if en else f"Die Antwortzeit bei Alltagsbefehlen liegt im Median bei {self.dur(r['ms'])} ({r['hw']}).")
        return " ".join(out)

    def model(self, s):
        self.depth += 1
        t, mo, th, m, name = self.t, self.t["mo"], self.t["th"], self.sys[s], self.name(s)
        rec = {l: next((r for r in self.rows(l) if r["s"] == s), None) for l in LANGS}
        have = lambda fn: self.by_set(lambda l: fn(l) if rec[l] else f'<p class="fn">{t["nm"]}</p>')
        ranked = {l: [r for r in self.rows(l) if r["rank"]] for l in LANGS}
        def stats(l):
            r = rec[l]
            ok, n = sum(p[0] for p in r["levels"]), sum(p[1] for p in r["levels"])
            crit = sum(1 for x in self.d["sets"][l]["criticals"] if x[0] == s)
            c = [(th["index"], r["index"] if r["index"] is not None else "–", mo["rank"].format(r=r["rank"], m=len(ranked[l])) if r["rank"] else f'{mo["norank"]}, {len(r["scen"])}/6 {mo["scen"]}'),
                 (mo["ev"], self.pct([ok, n]), f'{ok}/{n}, {mo["ev_p"]}'), (th["critn"], crit, t["hi"]["crit"][1]), (t["hi"]["time"][0], self.dur(r["ms"]), t["hi"]["time"][1].split(".")[0])]
            return '<dl class="stats big">' + "".join(f'<div><dt>{a}</dt><dd{" class=bad" if a == th["critn"] and b else ""}>{b}</dd><dd class="fn">{x}</dd></div>' for a, b, x in c) + "</dl>"
        def skills(l):
            r, others = rec[l], [x for x in self.rows(l) if x["s"] != s]
            out = []
            for c in L.SKILLS:
                p = r["skills"].get(c)
                if not p or not p[1]: continue
                o = max((x for x in others if x["skills"].get(c, [0, 0])[1]), key=lambda x: x["skills"][c][0] / x["skills"][c][1])
                v = p[0] / p[1]
                out.append((None, [f'<b>{L.pick(L.TASK[c][0], self.lang)}</b><small>{L.pick(L.TASK[c][1], self.lang)}</small>', f'<span class="meter" style="--v:{100 * v:.0f}%;--c:{m["color"]}"></span>', f"{p[0]}/{p[1]}", f'{o["skills"][c][0]}/{o["skills"][c][1]}<small>{esc(self.name(o["s"], True))}</small>']))
            return self.table([mo["skill"], "", (mo["this"], True), (mo["best"], True)], out, "skills")
        f = mo["f"]
        r0 = rec[self.lang] or rec[t["other"]]
        summ = next(x for x in self.d["summary"] if x["file"] == m["stem"] + ".json")
        route = {"llm_claude_code": mo["route_cc"], "llm_openai_compatible": mo["route_oai"]}.get(summ["details"].get("system"), mo["route_ha"] if m["params"] == "rules" else mo["route_hl"])
        facts = [(f["vendor"], m["vendor"]), (f["runs"], t["local"] if m["local"] else t["cloud"]), (f["size"], self.size(s)), (f["base"], m.get("base")),
                 (f["weights"], mo["w"].get(m["weights"]) if m["weights"] else None), (f["license"], m.get("license")), (f["released"], self.date(m["released"]) if m.get("released") else None),
                 (f["price"], (mo["price"].format(i=m["price"][0], o=m["price"][1]) + (f' <small>{mo["price_note"]}</small>' if m.get("price_note") else "")) if m.get("price") else None),
                 (f["route"], route), (f["hw"], esc(r0["hw"])), (f["date"], self.date(r0["date"])), (f["ha"], summ["home_assistant"])]
        dl = "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in facts if b)
        cmp_ = [r["s"] for r in self.rows(self.lang) if r["s"] != s][:3]
        links = [f'<a href="{m["url"].format(repo=REPO)}">{mo["trainingdata"] if m["vendor"] == "HAGLO" else mo["provider"]}</a>'] if m.get("url") else []
        links += [f'<a href="{REPO}/blob/main/results/{self.lang}/{m["stem"]}.json">{mo["raw"]}</a>'] + [f'<a href="{self.url(f"compare/?s={s},{o}")}">{mo["compare"].format(o=esc(self.name(o, True)))}</a>' for o in cmp_]
        own = f'<p class="fn">{mo["own"]}</p>' if m["vendor"] == "HAGLO" else ""
        pre = f'<p class="fn">{t["prelim"]}</p>' if m["prelim"] else ""
        body = f'''<main>{self.head(esc(name), f'{mo["by"].format(v=m["vendor"])} · {t["local"] if m["local"] else t["cloud"]}', f'<a href="{self.url("leaderboard/")}">{mo["all"]}</a>', t["meta"].format(v=self.version, d=self.date(self.updated)))}{self.controls(False)}<div class="wrap">
{have(stats)}{have(lambda l: f'<p class="sum">{esc(self.summary(s, l))}</p>')}{own}{pre}<p class="links">{"".join(links)}</p>
{self.section("index", self.chart("index:" + s, self.by_set(self.t_index), t["sec"]["index"][0], note=t["note"]["index"].format(v=self.version)), mo["index"], t["sec"]["index"][1])}
{self.section("scenarios", self.chart("scenarios:" + s, self.by_set(self.t_scen), mo["scenarios"], note=t["note"]["scenarios"]), mo["scenarios"], t["sec"]["scenarios"][1])}
{self.section("skills", have(skills), mo["skills"], mo["skills_p"])}
{self.section("errors", self.chart("errors1:" + s, have(lambda l: self.t_errors_one(l, rec[l])), mo["errors"], note=t["note"]["errors"]) + have(lambda l: f'<p><a class="more" href="{self.url(f"sentences/?set={l}&wrong={s}")}">{mo["sentences"]}</a></p>'), mo["errors"], mo["errors_p"])}
{self.section("crit", have(lambda l: self.crit_list(l, s)), mo["crit"], t["sec"]["safety"][1])}
{self.section("facts", f'<dl class="facts">{dl}</dl>', mo["spec"], "")}</div></main>'''
        short = self.summary(s, self.lang).split(". ")[0] + "."
        self.page(f"models/{s}/", f'{mo["title"].format(n=name)} – HomeCommand Bench', mo["desc"].format(n=name, s=short), body, "leaderboard", [self.crumbs((t["lb"]["h1"], "leaderboard/"), (name, f"models/{s}/"))], cls="p-model")
        self.depth -= 1

    def t_errors_one(self, lang, r):
        e, th = self.t["err"], self.t["th"]
        rows = [(None, [self.t["tab"][k], *map(str, r[f]), str(sum(r[f]))]) for k, f in (("everyday", "errors"), ("big", "errors_big")) if r[f]]
        return self.table([th["scenario"], *((x, True) for x in e), (th["sentences"], True)], rows)

    def build(self) -> dict[str, str]:
        for lang in LANGS:
            self.lang, self.t = lang, T[lang]
            base = 0 if lang == "en" else 1
            self.depth = base
            self.home()
            self.depth = base + 1
            self.leaderboard(); self.compare(); self.scenarios(); self.sentences(); self.methodology()
            for s in self.sys: self.model(s)
        return self.files
