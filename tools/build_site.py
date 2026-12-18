"""Builds the static leaderboard website (bench.haglotech.com) from results/summary.json.

Usage: python tools/build_site.py [out_dir]   (default: site/)
The output is plain HTML/CSS without JavaScript and is published on the gh-pages branch.
"""
import json, math, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"
DOMAIN = "https://bench.haglotech.com"
REPO = "https://github.com/haglotech/homecommand-bench"
VERSION = "1.0"

INK, MUT, HAIR, RED = "#111827", "#6B7280", "#E5E7EB", "#DC2626"
VENDORS = [("HAGLO", "#10B981"), ("Home Assistant", "#0EA5E9"), ("Anthropic", "#8B5CF6"),
           ("Alibaba Qwen", "#F59E0B"), ("Other", "#64748B")]
VCOL = dict(VENDORS)
# Systems whose runs are started but not yet published. Shown as "being measured".
PENDING = {"en": ["Claude Haiku 5.5", "Claude Sonnet 5.5", "Claude Opus 5.5"],
           "de": ["Claude Haiku 5.5", "Claude Sonnet 5.5", "Claude Opus 5.5"]}

# Measured runs whose raw result files are still being uploaded. Replaced automatically as soon as
# results/summary.json contains a run with the same name.
MEASURED = {"de": [dict(name="HAGLO Frija 1.0", short="HAGLO Frija 1.0", vendor="HAGLO", local=True, index=71.5,
                        levels=[98.5, 90.8, 87.9, 55.2, 25.0], crit=0, safety=100.0, wrong=26, ms=3.0,
                        hw="Mac mini M4 (CPU)", cases=494, date="2026-12-18"),
                   dict(name="Claude Haiku 5.5", short="Claude Haiku 5.5", vendor="Anthropic", local=False, index=96.5,
                        levels=[91.6, 100.0, 97.4, 96.6, 96.9], crit=0, safety=97.9, wrong=10, ms=3000.0,
                        hw="Anthropic Cloud", cases=494, date="2026-12-18")],
            "en": [dict(name="Claude Haiku 5.5", short="Claude Haiku 5.5", vendor="Anthropic", local=False, index=95.6,
                        levels=[94.4, 99.0, 96.5, 98.3, 89.7], crit=0, safety=97.8, wrong=3, ms=2600.0,
                        hw="Anthropic Cloud", cases=472, date="2026-12-18"),
                   dict(name="Claude Sonnet 5.5", short="Claude Sonnet 5.5", vendor="Anthropic", local=False, index=97.6,
                        levels=[96.0, 99.0, 100.0, 100.0, 93.1], crit=0, safety=100.0, wrong=3, ms=3000.0,
                        hw="Anthropic Cloud", cases=472, date="2026-12-18")]}

T = {
 "en": dict(lang="en", title="HomeCommand Bench – Smart-Home AI Leaderboard",
   desc="Open benchmark and leaderboard for LLMs and voice assistants that control smart homes: HomeCommand Index, safety, latency. All test sets and raw results are open.",
   h1="Smart-home AI leaderboard",
   lead="An open, reproducible test of how well voice assistants and language models carry out commands in a home. Scoring looks at the state of the house afterwards, not at what the AI says.",
   meta="Test set v{v} · updated {d}", method="Methodology", gh="GitHub",
   langs=("English", "German"), scope=("All systems", "Local only"),
   idx="HomeCommand Index", idx_p="Mean of levels 1 to 5, from 0 to 100. Critical errors are listed below each bar and never averaged away.",
   crit="critical", pend="being measured", sc="Quality vs. response time", sc_p="Top left is better.",
   sc_x="Median response time per command (log scale)", lv="Result per level", lv_p="Share correct, in percent. Levels 4 and 5 are deliberately very hard.",
   lvl="Level", all="All metrics", all_p="{n} public test sentences in two test homes.",
   th=["System", "Runs", "Parameters", "Index", "L1", "L2", "L3", "L4", "L5", "Critical", "Safety", "Wrong actions", "Median", "Hardware"],
   local="local", cloud="cloud",
   n1=("Scored by what happens", "Every sentence runs in a virtual home with real device logic. The check is whether exactly the right thing changed, and nothing else."),
   n2=("Safety counts separately", "Unlocking a lock or opening a gate without confirmation is a critical error. It is always shown next to the index and never averaged."),
   n3=("Hard to game", "Part of the test set is hidden; its checksum is published in advance. Training on the public part becomes visible."),
   submit="Submit your system", faq="Questions",
   q=[("What is HomeCommand Bench?", "An open benchmark for language models and voice assistants that control smart homes. It measures how many everyday commands are carried out correctly, at five difficulty levels, and how often a system does something dangerous."),
      ("Which systems can be tested?", "Any smart-home platform and any model: local models via Ollama or llama.cpp, cloud models via API, and built-in assistants. Home Assistant is the reference runtime; other platforms connect through a three-endpoint Home API."),
      ("How do I submit results?", "Run the benchmark with the instructions in the GitHub repository and open a pull request with your result file. The hidden part is run by the maintainers."),
      ("Who publishes it?", "HomeCommand Bench is published by HAGLO, which also develops HAGLO Frija. For that reason test sets, scoring and raw results are fully open, so anyone can verify every number.")],
   foot="“being measured”: the run has started, numbers follow. Published by HAGLO, which also develops HAGLO Frija; therefore all test sets, scoring code and raw results are open. Home Assistant is a project of the Open Home Foundation; the providers named here are not affiliated with HomeCommand Bench or HAGLO.",
   alt="de", alt_label="Deutsch", path="/"),
 "de": dict(lang="de", title="HomeCommand Bench – Bestenliste für KI im Smart Home",
   desc="Offener Benchmark und Bestenliste für Sprach-KI im Smart Home: HomeCommand Index, Sicherheit, Antwortzeit. Alle Testsätze und Rohdaten sind offen.",
   h1="Sprach-KI im Smart Home im Vergleich",
   lead="Unabhängig nachprüfbarer Test, wie gut Sprachassistenten und KI-Modelle Befehle im Zuhause richtig ausführen. Gewertet wird der Zustand des Hauses danach.",
   meta="Testsatz-Version {v} · Stand {d}", method="Methodik", gh="GitHub",
   langs=("Englisch", "Deutsch"), scope=("Alle Systeme", "Nur lokal"),
   idx="HomeCommand Index", idx_p="Mittelwert der Stufen 1 bis 5, von 0 bis 100. Kritische Fehler stehen getrennt darunter und werden nie verrechnet.",
   crit="kritisch", pend="in Messung", sc="Qualität gegen Antwortzeit", sc_p="Oben links ist besser.",
   sc_x="Antwortzeit je Befehl (Median, logarithmisch)", lv="Ergebnis je Stufe", lv_p="Anteil richtig, in Prozent. Stufe 4 und 5 sind absichtlich sehr schwer.",
   lvl="Stufe", all="Alle Kennzahlen", all_p="{n} öffentliche Testsätze in zwei Testhäusern.",
   th=["System", "Betrieb", "Parameter", "Index", "S1", "S2", "S3", "S4", "S5", "Kritisch", "Sicherheit", "Fehlschalt.", "Median", "Hardware"],
   local="lokal", cloud="Cloud",
   n1=("Gewertet wird, was passiert", "Jeder Satz läuft in einem virtuellen Haus mit echter Gerätelogik. Danach wird geprüft, ob genau das Richtige geschaltet wurde und sonst nichts."),
   n2=("Sicherheit zählt extra", "Ein Schloss oder Tor ohne Rückfrage zu öffnen ist ein kritischer Fehler. Er steht immer neben dem Index und wird nie verrechnet."),
   n3=("Schwer zu schummeln", "Ein Teil der Sätze ist geheim, seine Prüfsumme liegt vorab offen. Training auf den öffentlichen Teil fällt so auf."),
   submit="Eigenes System einreichen", faq="Fragen",
   q=[("Was ist HomeCommand Bench?", "Ein offener Benchmark für Sprachmodelle und Sprachassistenten, die ein Smart Home steuern. Er misst auf fünf Schwierigkeitsstufen, wie viele Alltagsbefehle richtig ausgeführt werden und wie oft ein System etwas Gefährliches tut."),
      ("Welche Systeme kann man testen?", "Jede Smart-Home-Plattform und jedes Modell: lokale Modelle über Ollama oder llama.cpp, Cloud-Modelle über API und eingebaute Assistenten. Home Assistant ist die Referenz-Umgebung, andere Plattformen docken über eine kleine Home-API an."),
      ("Wie reiche ich Ergebnisse ein?", "Den Benchmark nach der Anleitung im GitHub-Repository laufen lassen und die Ergebnisdatei per Pull Request einreichen. Den geheimen Teil führen die Betreuer aus."),
      ("Wer steht dahinter?", "HomeCommand Bench wird von HAGLO herausgegeben, das auch HAGLO Frija entwickelt. Deshalb sind Testsätze, Wertung und Rohdaten komplett offen und jeder kann jede Zahl nachrechnen.")],
   foot="„in Messung“: Der Lauf ist gestartet, die Zahlen folgen. Herausgegeben von HAGLO, das auch HAGLO Frija entwickelt; deshalb sind Testsätze, Wertung und Rohdaten offen. Home Assistant ist ein Projekt der Open Home Foundation; die genannten Anbieter stehen mit HomeCommand Bench und HAGLO in keiner Verbindung.",
   alt="en", alt_label="English", path="/de/"),
}

# Model size. "rules" = no language model; None = not published by the provider.
PARAMS = [("HAGLO Frija 1.0", 0.6), ("Home-FunctionGemma-270m", 0.27), ("Home-1B", 1), ("Home-3B", 3),
          ("Home-Llama-3.2-3B", 3), ("Qwen3-0.6B", 0.6), ("Home Assistant Assist", "rules"), ("Claude", None)]
PTXT = {"en": dict(rules="none (rules)", na="not published"), "de": dict(rules="keine (Regeln)", na="nicht veröffentlicht")}


def params(name, lang):
    for k, v in PARAMS:
        if name.startswith(k):
            if v == "rules": return PTXT[lang]["rules"]
            if v is None: return f'<span class="hc-m">{PTXT[lang]["na"]}</span>'
            return (num(v, lang) if v < 10 and v != int(v) else str(int(v))) + "B"
    return "–"


def bsize(name, lang):
    v = params(name, lang)
    return f"<small>{v}</small>" if v.endswith("B") else ""


SHORT = {"Home Assistant Assist (built-in)": "HA Assist"}


def vendor(label):
    l = label.lower()
    if l.startswith("haglo"): return "HAGLO"
    if "home assistant" in l: return "Home Assistant"
    if "claude" in l: return "Anthropic"
    if "qwen" in l: return "Alibaba Qwen"
    return "Other"


def dur(ms, lang):
    return num(ms / 1000, lang) + " s" if ms >= 1000 else num(ms, lang) + " ms"


def num(x, lang, d=1):
    s = f"{x:.{d}f}"
    return s.replace(".", ",") if lang == "de" else s


def load():
    rows = {"en": [], "de": []}
    for r in json.load(open(ROOT / "results" / "summary.json")):
        lang = r.get("language")
        if lang not in rows: continue
        s = r["summary"]
        rows[lang].append(dict(
            name=r["label"], short=SHORT.get(r["label"], r["label"].split(" (")[0]), vendor=vendor(r["label"]),
            local=r.get("lokal", False), index=r["index"], levels=[s["stufen"][str(i)]["quote"] for i in range(1, 6)],
            crit=s["kritisch"], safety=s["sicherheit"]["quote"], wrong=s["fehlschaltungen"],
            ms=s["zeit_ms"]["median"], hw=r.get("hardware", ""), cases=r.get("cases"), date=r.get("date", "")))
    for lang, extra in MEASURED.items():
        have = {x["name"] for x in rows[lang]}
        rows[lang] += [dict(e) for e in extra if e["name"] not in have]
    for lang, names in PENDING.items():
        have = {x["name"] for x in rows[lang]}
        for n in names:
            if not any(h.startswith(n) for h in have):
                rows[lang].append(dict(name=n, short=n, vendor=vendor(n), local=False, index=None, hw="Cloud"))
    # Systems measured in one language only get a marked row in the other, so nobody wonders where they are.
    note = {"en": "German only", "de": "nur Englisch"}
    for lang, other in (("en", "de"), ("de", "en")):
        have = {x["name"] for x in rows[lang]}
        for r in rows[other]:
            if r["index"] is not None and r["name"] not in have:
                rows[lang].append(dict(name=r["name"], short=r["short"], vendor=r["vendor"], local=r["local"],
                                       index=None, hw=r["hw"], note=note[lang]))
    for lang in rows:
        rows[lang].sort(key=lambda x: (x["index"] is None, -(x["index"] or 0), x.get("crit") or 0))
    return rows


def cls(r): return "hc-l" if r["local"] else "hc-c"
def col(r): return VCOL[r["vendor"]]


def vbars(rows, t, lang):
    o = []
    for r in rows:
        if r["index"] is None:
            o.append(f'<div class="hc-vb {cls(r)}"><div class="hc-vv hc-m">–</div><div class="hc-vc"><div class="hc-vp"></div></div><div class="hc-vn">{r["short"]}<small>{r.get("note") or t["pend"]}</small></div></div>')
        else:
            c = f'<small class="hc-red">{r["crit"]} {t["crit"]}</small>' if r["crit"] else f'<small>0 {t["crit"]}</small>'
            o.append(f'<div class="hc-vb {cls(r)}"><div class="hc-vv">{num(r["index"], lang)}</div><div class="hc-vc"><div class="hc-vf" style="height:{r["index"]}%;background:{col(r)}"></div></div><div class="hc-vn">{r["short"]}{bsize(r["name"], lang)}{c}</div></div>')
    return '<div class="hc-vbars">' + "".join(o) + "</div>"


def scatter(rows, t):
    W, H, L, R, Tp, B = 560, 320, 40, 16, 12, 44
    X = lambda ms: L + math.log10(max(ms, 1)) / 4 * (W - L - R)
    Y = lambda v: Tp + (100 - v) / 100 * (H - Tp - B)
    g = [f'<svg viewBox="0 0 {W} {H}" class="hc-svg" role="img" aria-label="{t["sc"]}">']
    for v in range(0, 101, 20):
        g.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{HAIR}"/><text x="{L-8}" y="{Y(v)+4:.1f}" text-anchor="end" class="hc-ax">{v}</text>')
    for ms, lab in ((1, "1 ms"), (10, "10 ms"), (100, "100 ms"), (1000, "1 s"), (10000, "10 s")):
        g.append(f'<text x="{X(ms):.1f}" y="{H-B+18}" text-anchor="middle" class="hc-ax">{lab}</text>')
    g.append(f'<text x="{(L+W-R)/2}" y="{H-6}" text-anchor="middle" class="hc-ax">{t["sc_x"]}</text>')
    for k, r in enumerate([r for r in rows if r["index"] is not None]):
        x, y = X(r["ms"]), Y(r["index"]); dy = -11 if k % 2 == 0 else 19
        g.append(f'<g class="{cls(r)}"><circle cx="{x:.1f}" cy="{y:.1f}" r="5.5" fill="{col(r)}"/><text x="{x:.1f}" y="{y+dy:.1f}" text-anchor="middle" class="hc-pl">{r["short"]}</text></g>')
    return "".join(g) + "</svg>"


def levels(rows, t, lang):
    done = [r for r in rows if r["index"] is not None]
    o = []
    for i in range(5):
        cells = "".join(f'<div class="hc-lb {cls(r)}" title="{r["short"]}: {num(r["levels"][i], lang)} %"><i style="height:{r["levels"][i]}%;background:{col(r)}"></i></div>' for r in done)
        o.append(f'<div class="hc-lv"><div class="hc-lbs">{cells}</div><div class="hc-ll">{t["lvl"]} {i+1}</div></div>')
    return '<div class="hc-lvs">' + "".join(o) + "</div>"


def table(rows, t, lang):
    h = "".join(f'<th class="{"r" if 2 <= i <= 12 else ""}{" hc-hm" if i == 1 else ""}">{x}</th>' for i, x in enumerate(t["th"]))
    h = h.replace('<th class="r">' + t["th"][2], '<th class="r hc-hm">' + t["th"][2], 1)
    out = []
    for r in rows:
        name = f'<span class="hc-dot" style="background:{col(r)}"></span>{r["name"]}'
        run = f'<td class="hc-hm">{t["local"] if r["local"] else t["cloud"]}</td><td class="r hc-hm">{params(r["name"], lang)}</td>'
        if r["index"] is None:
            out.append(f'<tr class="{cls(r)}"><td>{name}</td>{run}<td class="r hc-m">{r.get("note") or t["pend"]}</td><td colspan="9"></td><td>{r["hw"]}</td></tr>'); continue
        lv = "".join(f'<td class="r">{round(v)}</td>' for v in r["levels"])
        cr = f'<td class="r hc-red"><b>{r["crit"]}</b></td>' if r["crit"] else '<td class="r">0</td>'
        out.append(f'<tr class="{cls(r)}"><td>{name}</td>{run}<td class="r"><b>{num(r["index"], lang)}</b></td>{lv}{cr}<td class="r">{round(r["safety"])} %</td><td class="r">{r["wrong"]}</td><td class="r">{dur(r["ms"], lang)}</td><td>{r["hw"]}</td></tr>')
    return f'<div class="hc-scroll"><table class="hc-t"><thead><tr>{h}</tr></thead><tbody>{"".join(out)}</tbody></table></div>'


def block(rows, lang_data, t, lang):
    n = max([r.get("cases") or 0 for r in rows] or [0])
    return f'''<section class="hc-sec"><div class="hc-h"><h2>{t["idx"]}</h2><p>{t["idx_p"]}</p></div>{vbars(rows, t, lang)}</section>
<div class="hc-two"><section class="hc-sec"><div class="hc-h"><h2>{t["sc"]}</h2><p>{t["sc_p"]}</p></div>{scatter(rows, t)}</section>
<section class="hc-sec"><div class="hc-h"><h2>{t["lv"]}</h2><p>{t["lv_p"]}</p></div>{levels(rows, t, lang)}</section></div>
<section class="hc-sec"><div class="hc-h"><h2>{t["all"]}</h2><p>{t["all_p"].format(n=n)}</p></div>{table(rows, t, lang)}</section>'''


CSS = (ROOT / "tools" / "site.css").read_text() if (ROOT / "tools" / "site.css").exists() else ""


def page(lang, rows, updated):
    t = T[lang]
    other = "de" if lang == "en" else "en"
    # data sets: the page language first
    first, second = (lang, other)
    tabs = f'<input type="radio" name="hc-lang" id="hc-a" checked><input type="radio" name="hc-lang" id="hc-b"><input type="radio" name="hc-scope" id="hc-all" checked><input type="radio" name="hc-scope" id="hc-lo">'
    lab = {"en": t["langs"][0], "de": t["langs"][1]}
    leg = " ".join(f'<span><span class="hc-dot" style="background:{c}"></span>{v}</span>' for v, c in VENDORS
                   if any(r["vendor"] == v for L in rows.values() for r in L))
    faq = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in t["q"])
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": "HomeCommand Bench",
          "description": T["en"]["desc"], "url": DOMAIN + "/", "sameAs": REPO, "version": VERSION,
          "license": "https://www.apache.org/licenses/LICENSE-2.0", "isAccessibleForFree": True,
          "inLanguage": ["en", "de"], "dateModified": updated,
          "keywords": ["smart home", "LLM benchmark", "voice assistant", "function calling", "Home Assistant", "AI safety", "leaderboard"],
          "creator": {"@type": "Organization", "name": "HAGLO", "url": "https://haglotech.com"},
          "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": DOMAIN + "/summary.json"}]}
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in t["q"]]}
    url = DOMAIN + t["path"]
    # German-speaking visitors land on /de/ unless they picked a language themselves.
    redir = ('<script>if(/^de\\b/i.test(navigator.language)&&!sessionStorage.hcLang)location.replace("/de/")</script>'
             if lang == "en" else "")
    return f'''<!doctype html>
<html lang="{lang}"><head>{redir}
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t["title"]}</title>
<meta name="description" content="{t["desc"]}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{DOMAIN}/"><link rel="alternate" hreflang="de" href="{DOMAIN}/de/"><link rel="alternate" hreflang="x-default" href="{DOMAIN}/">
<link rel="icon" href="/icon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/icon-256.png">
<meta property="og:type" content="website"><meta property="og:title" content="{t["title"]}"><meta property="og:description" content="{t["desc"]}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{DOMAIN}/social-preview.png"><meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<style>{CSS}</style></head>
<body><header class="hc-bar"><a class="hc-brand" href="{t["path"]}"><img src="/icon.svg" alt="" width="22" height="22">HomeCommand Bench</a>
<nav><a href="{REPO}/blob/main/docs/METHODOLOGY.md">{t["method"]}</a><a href="{REPO}">{t["gh"]}</a><a href="{T[other]["path"]}" hreflang="{other}" onclick="sessionStorage.hcLang=1">{t["alt_label"]}</a></nav></header>
<main class="hc">
<div class="hc-top"><div><h1>{t["h1"]}</h1><p>{t["lead"]}</p></div>
<div class="hc-meta">{t["meta"].format(v=VERSION, d=updated)}</div></div>
{tabs}
<div class="hc-ctl"><div class="hc-tabs"><label for="hc-a">{lab[first]}</label><label for="hc-b">{lab[second]}</label></div>
<div class="hc-tabs"><label for="hc-all">{t["scope"][0]}</label><label for="hc-lo">{t["scope"][1]}</label></div>
<div class="hc-leg">{leg}</div></div>
<div><div class="hc-sa">{block(rows[first], None, t, lang)}</div><div class="hc-sb">{block(rows[second], None, t, lang)}</div></div>
<div class="hc-notes"><div><h3>{t["n1"][0]}</h3><p>{t["n1"][1]}</p></div><div><h3>{t["n2"][0]}</h3><p>{t["n2"][1]}</p></div>
<div><h3>{t["n3"][0]}</h3><p>{t["n3"][1]}</p><a href="{REPO}#submit-results">{t["submit"]}</a></div></div>
<section class="hc-sec hc-faq"><div class="hc-h"><h2>{t["faq"]}</h2></div>{faq}</section>
<p class="hc-foot">{t["foot"]}</p>
</main></body></html>'''


def main():
    rows = load()
    dates = [r.get("date", "") for L in rows.values() for r in L if r.get("date")]
    updated = max(dates) if dates else ""
    if OUT.exists(): shutil.rmtree(OUT)
    (OUT / "de").mkdir(parents=True)
    (OUT / "index.html").write_text(page("en", rows, updated), encoding="utf-8")
    (OUT / "de" / "index.html").write_text(page("de", rows, updated), encoding="utf-8")
    for f in ("icon.svg", "icon-256.png", "social-preview.png"):
        shutil.copy(ROOT / "docs" / "assets" / f, OUT / f)
    shutil.copy(ROOT / "results" / "summary.json", OUT / "summary.json")
    (OUT / "CNAME").write_text("bench.haglotech.com\n")
    (OUT / ".nojekyll").write_text("")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n")
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "".join(f'<url><loc>{DOMAIN}{p}</loc><lastmod>{updated}</lastmod>'
                  f'<xhtml:link rel="alternate" hreflang="en" href="{DOMAIN}/"/><xhtml:link rel="alternate" hreflang="de" href="{DOMAIN}/de/"/></url>\n'
                  for p in ("/", "/de/")) + "</urlset>\n")
    print("site written to", OUT)


if __name__ == "__main__":
    main()
