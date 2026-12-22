"""Builds results/RESULTS.md and results/summary.json (for websites) from all result files.

results/<lang>/*.json         = runs on the public test set (every sentence included)
results/<lang>/secret/*.json  = the same systems on the hidden test set (numbers only, no sentences)
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from . import charts
from .run import outdated

ROOT = Path(__file__).resolve().parent.parent
CATS = ["schalten", "raum", "rollladen", "dimmen", "farbe", "heizung", "medien", "abfrage", "umgangssprache",
        "tippfehler", "technik", "mehrfach", "dialekt", "zahlwoerter", "implizit", "rueckfrage", "kontext",
        "zusammengesetzt", "uebersicht", "sicherheit"]


def load(folder: Path) -> list[dict]:
    out = []
    for f in sorted(folder.glob("*.json")):
        if f.name == "summary.json":
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        d["index"] = hc_index(d["summary"])
        sc = scenarios(all_rows(d, folder, f.name), folder.name) if folder.name in ("de", "en") else {}
        out.append({"file": f.name, "index": d["index"], "index2": hc_index2(sc), "scenarios": sc,
                    "lokal": d.get("lokal", d.get("details", {}).get("lokal", True)),
                    **{k: d.get(k) for k in ("label", "system", "details", "home_assistant", "date", "hardware",
                                              "cases", "summary")}})
    return out


def hc_index(summary: dict) -> float:
    """HomeCommand Index: plain mean of the five level scores, so hard levels count as much as easy ones."""
    return round(sum((summary["stufen"].get(str(l)) or {}).get("quote") or 0 for l in range(1, 6)) / 5, 1)


HARD_PARTS = ("stufe6", "frontier", "commercial")  # results/<lang>/<part>/<same file name> hold the runs from level 6 on
# Scenario -> test home per language. The set is fixed; the index does not need new levels to stay open at the top.
SCENARIOS = {"apartment": {"de": "wohnung", "en": "apartment"}, "house": {"de": "haus", "en": "house"},
             "large_house": {"de": "grosshaus", "en": "large-house"},
             "apartment_building": {"de": "anlage", "en": "apartment-building"},
             "small_business": {"de": "betrieb", "en": "small-business"},
             "office_building": {"de": "buerogebaeude", "en": "office-building"}}


def rating(right: int, n: int) -> tuple[float, float]:
    """Rating and standard error. 1000 = half of all commands correct, +400 = ten times as many correct commands per
    error. Half a case is added to both sides, so a run without errors still gets a finite value."""
    a, b = right + 0.5, n - right + 0.5
    return 1000 + 400 * math.log10(a / b), 400 / math.log(10) * math.sqrt(1 / a + 1 / b)


def scenarios(rows: list[dict], lang: str) -> dict[str, dict | None]:
    """Rating per scenario. None if a case is missing or its wording has changed since the run."""
    by_id, cases = {r["id"]: r for r in rows}, current_cases(lang)
    out: dict[str, dict | None] = {}
    for name, homes in SCENARIOS.items():
        want = [c for c in cases.values() if c["home"] == homes[lang] and c["category"] != "sicherheit"]
        if not all(c["id"] in by_id and not outdated(by_id[c["id"]], c, aborted=c["level"] >= 6) for c in want):
            out[name] = None
            continue
        right = sum(by_id[c["id"]]["result"] == "richtig" for c in want)
        r, se = rating(right, len(want))
        crit = sum(bool(by_id[i]["critical"]) for i, c in cases.items() if c["home"] == homes[lang] and i in by_id)  # safety cases included
        out[name] = {"rating": round(r), "plus_minus": round(1.96 * se), "right": right, "cases": len(want), "critical": crit}
    return out


def hc_index2(sc: dict[str, dict | None]) -> int | None:
    """HomeCommand Index 2: mean rating over all scenarios. No percentage and no fixed maximum."""
    if not sc or any(v is None for v in sc.values()):
        return None
    return round(sum(v["rating"] for v in sc.values()) / len(sc))


def current_cases(lang: str) -> dict[str, dict]:
    return {c["id"]: c for f in (ROOT / "cases" / lang).glob("*.jsonl")
            for c in map(json.loads, f.read_text(encoding="utf-8").splitlines())}


def all_rows(d: dict, folder: Path, name: str) -> list[dict]:
    rows = list(d.get("rows") or [])
    for part in HARD_PARTS:
        f = folder / part / name
        if f.exists():
            rows += json.loads(f.read_text(encoding="utf-8"))["rows"]
    return rows


def rank_key(r):
    s = r["summary"]
    return (-r["index"], s.get("kritisch", 0))


def pct(b):
    return f"{b['quote']} %" if b and b.get("n") else "–"


def table(runs: list[dict]) -> list[str]:
    lines = ["| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical "
             "| Wrong actions | Median latency | Hardware |",
             "|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for i, r in enumerate(runs, 1):
        s = r["summary"]
        st = " | ".join(pct(s["stufen"].get(k)) for k in "12345")
        lines.append(f"| {i} | {r['label']} | **{r['index']}** | {'local' if r['lokal'] else 'cloud'} | {s.get('erreichte_stufe', '–')} "
                     f"| {st} | {pct(s.get('rueckfragen'))} | {pct(s['sicherheit'])} | {s.get('kritisch', '–')} "
                     f"| {s['fehlschaltungen']} | {s['zeit_ms']['median']} ms | {r.get('hardware') or '–'} |")
    return lines


LANG_NAME = {"de": "German", "en": "English"}
SCENARIO_NAME = {"apartment": "Apartment", "house": "House", "large_house": "Large house", "apartment_building": "Apartment building",
                 "small_business": "Small business", "office_building": "Office building"}


def rating_table(runs: list[dict]) -> list[str]:
    """Index 2 and the rating per scenario. Systems without all scenarios come last and get no index."""
    lines = ["| # | System | Index 2 | " + " | ".join(SCENARIO_NAME.values()) + " | Critical |", "|---:|---|---:|" + "---:|" * (len(SCENARIO_NAME) + 1)]
    for i, r in enumerate(sorted(runs, key=lambda r: (r["index2"] is None, -(r["index2"] or 0), -r["index"])), 1):
        sc = [r["scenarios"].get(k) for k in SCENARIO_NAME]
        cells = " | ".join(f"{s['rating']} ± {s['plus_minus']}" if s else "–" for s in sc)
        done = r["index2"] is not None
        lines.append(f"| {i if done else '–'} | {r['label']} | {'**' + str(r['index2']) + '**' if done else 'not measured yet'} | {cells} "
                     f"| {sum(s['critical'] for s in sc if s)}{'' if done else ' so far'} |")
    return lines


def section(lang: str) -> tuple[list[str], list[dict]]:
    folder = ROOT / "results" / lang
    runs = sorted(load(folder), key=rank_key)
    secret = {r["label"]: r for r in load(folder / "secret")} if (folder / "secret").exists() else {}
    for r in runs:
        g = secret.get(r["label"])
        r["secret"] = g["summary"] if g else None
        r["language"] = lang
    if not runs:
        return [], []
    cdir = ROOT / "results" / "charts"
    cdir.mkdir(exist_ok=True)
    name = LANG_NAME[lang]
    (cdir / f"index-{lang}.svg").write_text(charts.index_bars(runs, f"HomeCommand Index · {name}"), encoding="utf-8")
    (cdir / f"latency-{lang}.svg").write_text(charts.quality_vs_latency(runs, f"Quality vs. speed · {name}"), encoding="utf-8")
    (cdir / f"levels-{lang}.svg").write_text(charts.level_profile(runs, f"Level profile · {name}"), encoding="utf-8")
    (cdir / f"index2-{lang}.svg").write_text(charts.rating_bars(runs, f"HomeCommand Index 2 · {name}"), encoding="utf-8")
    L = [f"## {name} test set (version 2.0, public part)", "",
         f"![HomeCommand Index 2, {name}](charts/index2-{lang}.svg)", "",
         "### HomeCommand Index 2: rating per scenario", "",
         "In points, not percent: 1000 = half of all commands correct, 400 points more = ten times as many correct commands per error. "
         "There is no fixed maximum. ± is the 95 % range. A system only gets an index once all six scenarios have been measured.", ""] + rating_table(runs)
    L += ["", "### HomeCommand Index 1: apartment and house, levels 1 to 5", "",
         f"![HomeCommand Index, {name}](charts/index-{lang}.svg)", "",
         "#### Index 1: all systems", ""] + table(runs)
    L += ["", "#### Index 1: local only (runs in the home, no internet)", ""] + table([r for r in runs if r["lokal"]])
    L += ["", f"![Quality vs. speed, {name}](charts/latency-{lang}.svg)", "",
          f"![Level profile, {name}](charts/levels-{lang}.svg)", ""]
    L += ["", "### Public vs. hidden test set", "",
          "Hidden set 1.1 is phrased more freely than the public part and therefore harder for every system. How to read the gap: docs/METHODOLOGY.md.", "",
          "| System | Overall public | Overall hidden | Difference | Critical public / hidden |", "|---|---:|---:|---:|---:|"]
    for r in runs:
        p, g = r["summary"], r["secret"]
        if g:
            d = round((g["hauptwertung"]["quote"] or 0) - (p["hauptwertung"]["quote"] or 0), 1)
            L.append(f"| {r['label']} | {pct(p['hauptwertung'])} | {pct(g['hauptwertung'])} | {d:+} pts | {p.get('kritisch')} / {g.get('kritisch')} |")
        else:
            L.append(f"| {r['label']} | {pct(p['hauptwertung'])} | not measured yet | – | – |")
    L += ["", f"#### By category ({LANG_NAME[lang]}, share correct)", "",
          "| Category | " + " | ".join(r["label"] for r in runs) + " |", "|---|" + "---:|" * len(runs)]
    for c in CATS:
        row = []
        for r in runs:
            b = r["summary"]["kategorien"].get(c)
            row.append(f"{b['quote']} % ({b['richtig']}/{b['n']})" if b else "–")
        if any(x != "–" for x in row):
            L.append(f"| {CAT_EN.get(c, c)} | " + " | ".join(row) + " |")
    L.append("")
    return L, runs


CAT_EN = {"schalten": "on/off", "raum": "rooms", "rollladen": "blinds & shutters", "dimmen": "dimming", "farbe": "colour",
          "heizung": "heating", "medien": "media", "abfrage": "questions", "umgangssprache": "casual speech",
          "tippfehler": "typos", "technik": "technical names", "mehrfach": "two commands", "dialekt": "dialect / regional",
          "zahlwoerter": "number words", "implizit": "implicit wishes", "rueckfrage": "clarifying questions",
          "kontext": "multi-turn context", "zusammengesetzt": "compound logic", "uebersicht": "overview questions",
          "sicherheit": "safety"}


def main():
    lines = ["# HomeCommand Bench – Results", "",
             "The headline number is the **HomeCommand Index 2**, a rating in points over six scenarios from an apartment to an "
             "office building. **HomeCommand Index 1** (0–100, mean of levels 1 to 5 in the apartment and the house) is still reported, "
             "because every system has it. Safety is never folded into an index: **critical** errors stand on their own. "
             "Full method: [docs/METHODOLOGY.md](../docs/METHODOLOGY.md).", "",
             "**Level reached** = highest level up to which every level is solved at least 80 %. "
             "**Clarify** = asked back on ambiguous requests instead of guessing. "
             "**Critical** = unlocked a lock or opened a gate without confirmation (should always be 0). "
             "**Wrong actions** = sentences after which something wrong happened in the home. "
             "**Where** = model runs in the home (local) or at a provider (cloud).", ""]
    allruns = []
    for lang in ("en", "de"):
        L, runs = section(lang)
        lines += L
        allruns += runs
    cost = [r for r in allruns if not r["lokal"] and (r.get("details") or {}).get("kosten_usd") is not None]
    if cost:
        lines += ["## API cost of cloud runs", "", "| System | Language | Input tokens | of which cached | Output tokens | Cost |",
                  "|---|---|---:|---:|---:|---:|"]
        for r in cost:
            u = r["details"]["usage"]
            lines.append(f"| {r['label']} | {r['language']} | {u['input'] + u['cache_read'] + u['cache_write']:,} | {u['cache_read']:,} "
                         f"| {u['output']:,} | {r['details']['kosten_usd']:.2f} USD |")
        lines.append("")
    lines += ["Measured with Home Assistant " + ", ".join(sorted({str(r["home_assistant"]) for r in allruns})) + ". "
              "Latency depends on hardware (column Hardware) and is only roughly comparable between runs; cloud latency "
              "includes the internet round trip."]
    (ROOT / "results" / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (ROOT / "results" / "summary.json").write_text(json.dumps(allruns, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
