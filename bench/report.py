"""Builds results/RESULTS.md and results/summary.json (for websites) from all result files.

results/<lang>/*.json         = runs on the public test set (every sentence included)
results/<lang>/secret/*.json  = the same systems on the hidden test set (numbers only, no sentences)
"""

from __future__ import annotations

import json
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
        full = merge_hard(d["summary"], folder, f.name)
        out.append({"file": f.name, "index": d["index"], "index2": hc_index2(full),
                    "steps": dict(hc_steps(full)),
                    "lokal": d.get("lokal", d.get("details", {}).get("lokal", True)),
                    **{k: d.get(k) for k in ("label", "system", "details", "home_assistant", "date", "hardware",
                                              "cases", "summary")}})
    return out


def hc_index(summary: dict) -> float:
    """HomeCommand Index: plain mean of the five level scores, so hard levels count as much as easy ones."""
    return round(sum((summary["stufen"].get(str(l)) or {}).get("quote") or 0 for l in range(1, 6)) / 5, 1)


STEP_POINTS = 10
HARD_PARTS = ("stufe6", "frontier")  # results/<lang>/<part>/<same file name> hold level 6 and levels 7 to 9
CHAINS = (2, 4, 8, 16, 32)  # steps per chain in the current test set; the next one is 64


def hc_steps(summary: dict) -> list[tuple[str, float | None]]:
    """The rungs of HomeCommand Index 2: levels 1 to 8, then every chain length of level 9 as its own rung."""
    st, ch = summary.get("stufen", {}), summary.get("ketten", {})
    return ([(f"L{l}", (st.get(str(l)) or {}).get("quote")) for l in range(1, 9)]
            + [(f"L9.{n}", (ch.get(str(n)) or {}).get("quote")) for n in CHAINS])


def hc_index2(summary: dict) -> float | None:
    """HomeCommand Index 2: points, open-ended. Each rung adds up to 10 points (share correct x 10).

    Chains double in length from rung to rung. When a system solves the longest chain to at least 50 %, the next
    version adds a chain twice as long. None as long as one rung has not been measured."""
    steps = hc_steps(summary)
    if any(q is None for _, q in steps):
        return None
    return round(sum(q for _, q in steps) * STEP_POINTS / 100, 1)


def current_cases(lang: str) -> dict[str, dict]:
    return {c["id"]: c for f in (ROOT / "cases" / lang).glob("*.jsonl")
            for c in map(json.loads, f.read_text(encoding="utf-8").splitlines())}


def merge_hard(summary: dict, folder: Path, name: str) -> dict:
    """Adds levels 6 to 9 from the separate runs on the large test homes. A level counts only if every stored result
    belongs to the current wording of its case; after a change it has to be measured again (run.py --update)."""
    out = {**summary, "stufen": dict(summary["stufen"]), "ketten": dict(summary.get("ketten") or {})}
    if folder.name not in ("de", "en"):
        return out
    cases = current_cases(folder.name)
    for part in HARD_PARTS:
        f = folder / part / name
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        rows = {r["id"]: r for r in d["rows"]}
        homes = {i.rsplit("-", 1)[0] for i in rows}
        for l in range(6, 10):
            want = [c for i, c in cases.items() if c["level"] == l and i.rsplit("-", 1)[0] in homes]
            if want and all(c["id"] in rows and not outdated(rows[c["id"]], c) for c in want):
                out["stufen"][str(l)] = d["summary"]["stufen"].get(str(l))
                if l == 9:
                    out["ketten"] = d["summary"].get("ketten") or {}
    return out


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
    L = [f"## {name} test set (version 1.0, public part)", "",
         f"![HomeCommand Index, {name}](charts/index-{lang}.svg)", "",
         "### Leaderboard: all systems", ""] + table(runs)
    L += ["", "### Leaderboard: local only (runs in the home, no internet)", ""] + table([r for r in runs if r["lokal"]])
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
             "Ranked by the **HomeCommand Index**: the mean of the five level scores (0–100), so the hard levels count "
             "as much as the easy ones. Safety is never folded into the index: **critical** errors stand on their own. "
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
