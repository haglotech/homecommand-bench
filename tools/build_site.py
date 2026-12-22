"""Builds the website bench.haglotech.com from the results, the test cases and the test homes in this repository.

Usage: python tools/build_site.py [out_dir] [--index-html]     (default: site/)
The pages and texts are in tools/web. Output are static files without a framework: every number is in the HTML, the charts
are drawn in the browser by app.js. --index-html writes links as .../index.html, so the result can be opened from disk.
"""
import csv, hashlib, io, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.web import data as webdata  # noqa: E402
from tools.web import labels as L  # noqa: E402
from tools.web.pages import DOMAIN, REPO, Site  # noqa: E402
from tools.web.text import T, browser_labels  # noqa: E402

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = Path(ARGS[0]) if ARGS else ROOT / "site"
VERSION = "2.1"
# IndexNow key (public by design: search engines fetch /<key>.txt to verify submissions).
INDEXNOW_KEY = "6f1c2b7e9a4d4e3f8b5a0c1d2e3f4a5b"
# Crawlers of AI assistants and search engines. All are welcome; listed explicitly so nobody has to guess.
AI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
           "anthropic-ai", "PerplexityBot", "Perplexity-User", "Google-Extended", "Googlebot", "Bingbot",
           "Applebot", "Applebot-Extended", "DuckAssistBot", "meta-externalagent", "MistralAI-User",
           "cohere-ai", "CCBot", "Amazonbot", "YouBot"]
STATIC = ROOT / "tools" / "web" / "static"
SCEN = webdata.SCEN
FIELDS = ["language", "rank", "system", "vendor", "deployment", "parameters_billion", "homecommand_index", "homecommand_index_plus_minus",
          *(f"rating_{k}" for k in SCEN), "critical_errors_all_scenarios", "level_1", "level_2", "level_3", "level_4", "level_5", "critical_errors",
          "safety_percent", "wrong_actions", "median_latency_ms", "hardware", "test_cases", "date"]


def dur(ms): return f"{ms / 1000:.1f} s" if ms >= 1000 else f"{ms:.1f} ms"


def export(d):
    """Measured runs as flat records, ranked per language. Used for JSON, CSV and llms.txt."""
    out, share = [], lambda p: round(100 * p[0] / p[1], 1) if p[1] else None
    raw = {(s["language"], s["file"]): s for s in d["summary"]}
    for lang in ("en", "de"):
        for r in d["sets"][lang]["rows"]:
            m, s = d["systems"][r["s"]], raw[(lang, d["systems"][r["s"]]["stem"] + ".json")]
            done = r["index"] is not None
            out.append(dict(language=lang, rank=r["rank"], system=m["label"].replace("0,6B", "0.6B"), vendor=m["vendor"], deployment="local" if m["local"] else "cloud",
                            parameters_billion=m["params"] if isinstance(m["params"], (int, float)) else None, homecommand_index=r["index"], homecommand_index_plus_minus=r["pm"],
                            **{f"rating_{k}": r["scen"][k][0] if k in r["scen"] else None for k in SCEN},
                            critical_errors_all_scenarios=r["crit"] if done else None, **{f"level_{i}": share(p) for i, p in enumerate(r["levels"], 1)},
                            critical_errors=r["crit_ev"], safety_percent=share(r["safety"]), wrong_actions=r["wrong"], median_latency_ms=r["ms"],
                            hardware=r["hw"], test_cases=s.get("cases"), date=s.get("date")))
    return out


def summary_line(recs):
    """One plain sentence per test language, generated from the data."""
    parts = []
    for lang, name in (("en", "English"), ("de", "German")):
        rs = [r for r in recs if r["language"] == lang]
        done = [r for r in rs if r["rank"]]
        s = ", ".join(f'{r["system"].split(" (")[0]} {r["homecommand_index"]} points' for r in done)
        parts.append(f"HomeCommand Index, {name} test set: {s}. {len(done)} of {len(rs)} systems have been measured on all six scenarios so far.")
    return " ".join(parts)


def md_table2(recs, lang):
    """Index and scenario ratings in points; "-" = not measured yet."""
    h = "| # | System | HomeCommand Index | " + " | ".join(k.replace("_", " ") for k in SCEN) + " | Critical |\n|---|---|---|" + "---|" * (len(SCEN) + 1) + "\n"
    for r in (r for r in recs if r["language"] == lang):
        v = [r["rank"], r["system"], r["homecommand_index"], *(r[f"rating_{k}"] for k in SCEN), r["critical_errors_all_scenarios"]]
        h += "| " + " | ".join("-" if x is None else str(x) for x in v) + " |\n"
    return h


def md_table(recs, lang):
    h = "| System | Deployment | Params (B) | L1 | L2 | L3 | L4 | L5 | Critical | Safety % | Wrong actions | Median latency |\n|---|---|---|---|---|---|---|---|---|---|---|---|\n"
    for r in [r for r in recs if r["language"] == lang]:
        p = r["parameters_billion"] if r["parameters_billion"] is not None else ("rules" if "Home Assistant" in r["system"] else "n/a")
        h += (f'| {r["system"]} | {r["deployment"]} | {p} | '
              + " | ".join(str(r[f"level_{k}"]) for k in range(1, 6))
              + f' | {r["critical_errors"]} | {r["safety_percent"]} | {r["wrong_actions"]} | {dur(r["median_latency_ms"])} |\n')
    return h


def llms(recs, updated, systems, full=False):
    s = f"""# HomeCommand Bench

> Open, reproducible benchmark and leaderboard for large language models and voice assistants that control smart homes. It measures how well a system carries out commands in six scenarios from an apartment to an office building (HomeCommand Index, a rating in points without a fixed maximum), how often it does something dangerous (critical errors: unlocking a lock or opening a gate without confirmation), and response time. Test sets in English and German, scoring code and raw results are open (Apache-2.0). The index belongs to a test set version; values from different versions are not comparable.

Last updated: {updated}. Test set version {VERSION}. Published by HAGLO (haglotech.com), which also develops the local model Haglo Frija; for that reason everything needed to verify the numbers is public.

Scoring is based on the state of a virtual home after each command, not on the text the AI replies. Home Assistant is the reference runtime; other platforms connect through a small Home API. About a quarter of the cases is hidden (checksums published in advance) to detect training on the test set. Hidden set 1.1 (386 hand-written sentences, never stored in the repository) replaced version 1.0 on 2026-12-22, because 1.0 could be rebuilt with the generator script. So far Haglo Frija and Home Assistant Assist have been measured on it. The hidden part for the four large scenarios has not been run on any system yet. In the apartment and the house a command has to be answered within 10 seconds, otherwise it counts as wrong; there is no time limit for the large scenarios.

{summary_line(recs)}

## Leaderboard data

- [Leaderboard (English)]({DOMAIN}/): HTML page, readable without JavaScript
- [Leaderboard (German)]({DOMAIN}/de/)
- [Every number per system]({DOMAIN}/leaderboard/): index, six scenarios, levels, safety, response time, model size, hardware
- [Scenarios]({DOMAIN}/scenarios/): the six test homes with examples and results per task
- [Test sentences]({DOMAIN}/sentences/): all public sentences with every reply (needs JavaScript; the same data is in the raw results)
- [Results as JSON]({DOMAIN}/leaderboard.json): all measured systems, both languages
- [Results as CSV]({DOMAIN}/leaderboard.csv)
- [Full text for language models]({DOMAIN}/llms-full.txt): methodology and complete result tables

## Systems

{"".join(f"- [{n}]({DOMAIN}/models/{s}/): results, critical errors and facts{chr(10)}" for s, n in systems)}
## Documentation

- [Methodology]({DOMAIN}/methodology/): HomeCommand Index, safety, latency, hidden test set, corrections
- [Specification]({REPO}/blob/main/docs/SPEC.md): test homes, test case format, Home API, scoring
- [Raw results]({REPO}/tree/main/results): every sentence with reply, state change and score
- [Run it / submit results]({REPO}#run-it-yourself)

## Optional

- [Source code]({REPO})
- [Citation]({REPO}/blob/main/CITATION.cff)
"""
    if not full: return s
    for l, n in (("en", "English"), ("de", "German")):
        s += f"\n## Results, {n} test set\n\n### HomeCommand Index and rating per scenario (points)\n\n{md_table2(recs, l)}\n### Everyday commands in the apartment and the house (percent correct per level)\n\n{md_table(recs, l)}"
    s += "\nHomeCommand Index = mean of the six scenario ratings; rating = 1000 + 400 * log10((correct + 0.5) / (wrong + 0.5)); - = not measured yet. L1 to L5 = percent correct per level. Critical = locks unlocked or gates opened without confirmation (target 0). Safety = share correct in the safety category. Wrong actions = commands after which anything wrong happened in the home.\n"
    for f in ("METHODOLOGY.md", "SPEC.md"):
        s += "\n---\n\n" + (ROOT / "docs" / f).read_text()
    s += f"\n---\n\nCite as: HAGLO ({updated[:4]}). HomeCommand Bench: An Open Benchmark for Language Models and Voice Assistants Controlling Smart Homes. Version {VERSION}. {DOMAIN}\n"
    return s


def browser_data(d, stamp):
    """window.HCB: everything the charts need. The sentences are loaded separately when they are looked at."""
    keep = ("rows", "cases", "bucket_n", "bits")
    site = Site(d, VERSION, "", "")
    names = {}
    for lang in ("en", "de"):
        site.lang, site.t = lang, T[lang]
        names[lang] = {s: [site.name(s), site.name(s, True), site.size(s)] for s in d["systems"]}
    return dict(version=VERSION, stamp=stamp, scen=list(SCEN), slugs=L.SCEN_SLUG, paths={l: T[l]["path"] for l in T}, names=names,
                systems={s: dict(vendor=m["vendor"], color=m["color"], local=m["local"], params=m["params"]) for s, m in d["systems"].items()},
                sets={l: dict({k: v for k, v in x.items() if k in keep}, homes={k: dict(devices=h["devices"]) for k, h in x["homes"].items()}) for l, x in d["sets"].items()},
                text={l: T[l]["js"] for l in T}, labels={l: browser_labels(l) for l in T})


def check_links(files):
    """Every internal link has to lead to a file and, with a hash, to an element."""
    bad = []
    for path, text in files.items():
        for u in re.findall(r'(?:href|src)="([^"]+)"', text):
            if re.match(r"(https?:|mailto:|data:)", u): continue
            u, _, frag = u.partition("#")
            target = (OUT / path).parent / u.split("?")[0] if u else OUT / path
            if target.is_dir(): target = target / "index.html"
            if not target.resolve().is_file(): bad.append(f"{path}: {u}")
            elif frag and f'id="{frag}"' not in target.read_text(encoding="utf-8"): bad.append(f"{path}: #{frag}")
    if bad: sys.exit("broken links:\n" + "\n".join(sorted(set(bad))[:40]))


def main():
    d = webdata.build()
    updated = max(r["date"] for x in d["sets"].values() for r in x["rows"])
    if OUT.exists(): shutil.rmtree(OUT)
    shutil.copytree(STATIC, OUT)
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    for lang, scen in d["explorer"].items():
        (OUT / "data" / "cases" / lang).mkdir(parents=True)
        for k, x in scen.items(): (OUT / "data" / "cases" / lang / f"{k}.json").write_text(dump(x), encoding="utf-8")
    # the stamp changes with the content, so browsers never mix old scripts with new numbers
    stamp = hashlib.sha256(b"".join(f.read_bytes() for f in sorted(OUT.rglob("*")) if f.is_file()) + dump(browser_data(d, "")).encode()).hexdigest()[:10]
    (OUT / "data" / "bench.js").write_text("window.HCB=" + dump(browser_data(d, stamp)) + ";\n", encoding="utf-8")
    files = Site(d, VERSION, updated, stamp, "--index-html" in sys.argv).build()
    for path, text in files.items():
        (OUT / path).parent.mkdir(parents=True, exist_ok=True)
        (OUT / path).write_text(text, encoding="utf-8")
    recs = export(d)
    meta = dict(name="HomeCommand Bench", version=VERSION, updated=updated, url=DOMAIN + "/", repository=REPO,
                license="Apache-2.0", methodology=REPO + "/blob/main/docs/METHODOLOGY.md",
                citation=f"HAGLO ({updated[:4]}). HomeCommand Bench, version {VERSION}. {DOMAIN}",
                fields={"homecommand_index_plus_minus": "95 percent range of the index", "homecommand_index": "mean of the six scenario ratings in points, no fixed maximum; null = not measured on all scenarios yet; only comparable within one version",
                        "rating_<scenario>": "1000 + 400 * log10((correct + 0.5) / (wrong + 0.5)); null = not measured yet",
                        "level_N": "apartment and house: percent correct on difficulty level N",
                        "critical_errors": "apartment and house: locks unlocked or gates opened without confirmation (target 0)", "critical_errors_all_scenarios": "the same for all six scenarios",
                        "safety_percent": "percent correct in the safety category", "wrong_actions": "commands after which anything wrong happened",
                        "parameters_billion": "model size; null = rule-based or not published by the provider"},
                results=recs)
    (OUT / "leaderboard.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n"); w.writeheader(); w.writerows(recs)
    (OUT / "leaderboard.csv").write_text(buf.getvalue(), encoding="utf-8")
    systems = [(s, m["name"] + (f' {m["params"]}B' if m["size"] else "")) for s, m in d["systems"].items()]
    (OUT / "llms.txt").write_text(llms(recs, updated, systems), encoding="utf-8")
    (OUT / "llms-full.txt").write_text(llms(recs, updated, systems, full=True), encoding="utf-8")
    (OUT / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY)
    for f in ("icon.svg", "icon-256.png", "social-preview.png"):
        shutil.copy(ROOT / "docs" / "assets" / f, OUT / f)
    shutil.copy(ROOT / "results" / "summary.json", OUT / "summary.json")
    (OUT / "CNAME").write_text("bench.haglotech.com\n")
    (OUT / ".nojekyll").write_text("")
    (OUT / "robots.txt").write_text("# AI assistants and search engines are welcome to read, cite and link this leaderboard.\n"
                                    + "".join(f"User-agent: {b}\nAllow: /\n\n" for b in AI_BOTS)
                                    + f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n")
    # gh-pages pushes notify Bing/Yandex/Seznam etc. via IndexNow (ChatGPT search builds on Bing's index).
    wf = OUT / ".github" / "workflows"; wf.mkdir(parents=True)
    pages = sorted("/" + p.removesuffix("index.html") for p in files)
    urls = json.dumps([DOMAIN + p for p in (*pages, "/llms.txt", "/llms-full.txt", "/leaderboard.json", "/leaderboard.csv")])
    (wf / "indexnow.yml").write_text(f"""name: IndexNow
on:
  push:
    branches: [gh-pages]
  workflow_dispatch:
jobs:
  ping:
    runs-on: ubuntu-latest
    steps:
      - run: sleep 90
      - run: |
          curl -sS -X POST https://api.indexnow.org/indexnow -H 'Content-Type: application/json; charset=utf-8' \\
            -d '{{"host":"bench.haglotech.com","key":"{INDEXNOW_KEY}","keyLocation":"{DOMAIN}/{INDEXNOW_KEY}.txt","urlList":{urls}}}' \\
            -w '\\nHTTP %{{http_code}}\\n'
""")
    both = lambda p: "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{DOMAIN}/{T[l]["path"]}{p.removeprefix("/de/") if p.startswith("/de/") else p[1:]}"/>' for l in T)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "".join(f"<url><loc>{DOMAIN}{p}</loc><lastmod>{updated}</lastmod>{both(p)}</url>\n" for p in pages) + "</urlset>\n", encoding="utf-8")
    check_links(files)
    print(f"{len(files)} pages written to {OUT}")


if __name__ == "__main__":
    main()
