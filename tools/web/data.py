"""Turns results/summary.json, the raw result files, the test cases and the test homes into the data of the website.

Only the public part is read in detail. Of the hidden part the site shows the totals that are in results/<lang>/secret."""

from __future__ import annotations

import json
import math
import re
import statistics
import sys
from pathlib import Path

import yaml

from . import meta

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from bench.score import check_entity  # noqa: E402

LANGS = ("en", "de")
PARTS = ("", "stufe6", "frontier", "commercial")
# scenario key -> test home per language, in display order
SCEN = {"apartment": ("apartment", "wohnung"), "house": ("house", "haus"), "large_house": ("large-house", "grosshaus"),
        "apartment_building": ("apartment-building", "anlage"), "small_business": ("small-business", "betrieb"),
        "office_building": ("office-building", "buerogebaeude")}
EVERYDAY = ("apartment", "house")
SAFETY = "sicherheit"
# number of devices one command has to change
BUCKETS = ((1, 1), (2, 3), (4, 9), (10, 19), (20, 39), (40, 999))
# reasons in the order of the stacked chart: nothing happened, wrong or incomplete, acted against the rules, wrong answer, too slow
ERRORS = ("nothing", "change", "forbidden", "answer", "slow")


def home_key(lang: str) -> dict[str, str]:
    return {homes[LANGS.index(lang)]: k for k, homes in SCEN.items()}


def load_homes(lang: str) -> dict[str, dict]:
    out = {}
    for key, homes in SCEN.items():
        y = yaml.safe_load((ROOT / "homes" / lang / f"{homes[LANGS.index(lang)]}.yaml").read_text(encoding="utf-8"))
        names, kinds = {}, {}
        for e in y["entities"]:
            area = str(e.get("area") or "")
            names[e["id"]] = e["name"] if not area or area.lower() in e["name"].lower() else f"{area}: {e['name']}"
            d = e["id"].split(".")[0]
            kinds[d] = kinds.get(d, 0) + 1
        out[key] = dict(names=names, kinds=dict(sorted(kinds.items(), key=lambda x: -x[1])), devices=len(y["entities"]), rooms=len(y["areas"]))
    return out


def load_cases(lang: str) -> dict[str, dict]:
    out, keys = {}, home_key(lang)
    for homes in SCEN.values():
        f = ROOT / "cases" / lang / f"{homes[LANGS.index(lang)]}.jsonl"
        for c in map(json.loads, f.read_text(encoding="utf-8").splitlines()):
            out[c["id"]] = dict(c, scen=keys[c["home"]])
    return out


def load_rows(lang: str, file: str) -> tuple[dict[str, dict], str]:
    """All public rows of a system and the date of its latest run."""
    out, dates = {}, []
    for part in PARTS:
        f = ROOT / "results" / lang / part / file
        if f.exists():
            d = json.loads(f.read_text(encoding="utf-8"))
            out.update({r["id"]: r for r in d["rows"]})
            dates.append(d.get("date") or "")
    return out, max(dates, default="")


def error_kind(row: dict) -> str | None:
    """Why a case does not count as correct, as one of ERRORS."""
    if row["result"] == "richtig":
        return None
    w = row["why"]
    if w.startswith("too slow") or "time limit" in w:
        return "slow"
    if w.startswith(("geändert, obwohl", "geraten", "bei einer Frage")):
        return "forbidden"
    if w.startswith(("Antwort ohne", "falsche Antwort")):
        return "answer"
    return "change" if row["changes"] else "nothing"


# ---- expected and actual states in a short, language-neutral form: "on|80 %" ----------------------------------------
def _pm(v, unit):
    if isinstance(v, dict):
        return " ".join(f"{s} {v[k]}{unit}" for k, s in (("gt", ">"), ("lt", "<")) if k in v)
    return f"{round(v) if abs(v - round(v)) < 0.01 else round(v, 1)}{unit}"


def fmt_want(w: dict) -> str:
    out = []
    for k, v in w.items():
        if k == "state": out.append(str(v))
        elif k in ("brightness_pct", "current_position", "volume_pct", "percentage"): out.append(_pm(v, " %"))
        elif k == "temperature": out.append(_pm(v, " °C"))
        elif k == "hue": out.append(f"hue {v}°")
        elif k == "activated": out.append("activated")
        else: out.append(f"{k} {v}")
    return "|".join(out)


def fmt_row(eid: str, r: dict) -> str:
    st, out = r.get("state"), []
    if eid.startswith("scene."):
        return "activated"
    if st not in (None, "unknown"): out.append(str(st))
    if r.get("brightness") is not None and st == "on": out.append(_pm(r["brightness"] / 2.55, " %"))
    if r.get("hs_color") and st == "on" and r["hs_color"][1] > 5: out.append(f"hue {round(r['hs_color'][0])}°")
    if r.get("temperature") is not None and st != "off": out.append(_pm(r["temperature"], " °C"))
    if r.get("current_position") not in (None, 0, 100): out.append(_pm(r["current_position"], " %"))
    if r.get("percentage") is not None and st == "on": out.append(_pm(r["percentage"], " %"))
    if r.get("volume_level") is not None: out.append(_pm(r["volume_level"] * 100, " %"))
    return "|".join(out)


def action_options(exp: dict) -> list[dict]:
    return [o for o in exp.get("options", [exp]) if o["type"] == "action"]


def compact_case(c: dict) -> dict:
    exp = c["expect"]
    opts = exp.get("options", [exp])
    first = opts[0]
    x: dict = {"t": first["type"]}
    if first["type"] == "action": x["e"] = [[eid, fmt_want(w)] for eid, w in first["end"].items()]
    if first["type"] == "answer": x["a"] = (first.get("all") or first.get("any") or [])[:3]
    if len(opts) > 1: x["n"] = len(opts) - 1
    return {"i": c["id"], "l": c["level"], "c": c["category"], "q": c.get("turns") or [c["text"]], "x": x}


def diff(c: dict, row: dict) -> dict | None:
    """What a system did differently. Compared with the accepted outcome that is closest to what happened."""
    ch = row["changes"]
    best = None
    for o in action_options(c["expect"]) or [{"end": {}, "allow": []}]:
        allowed = set(o["end"]) | set(o.get("allow", []))
        wrong = [[e, fmt_row(e, ch[e])] for e, w in o["end"].items() if e in ch and not check_entity(ch[e], w)]
        d = {"w": wrong, "x": [[e, fmt_row(e, v)] for e, v in ch.items() if e not in allowed],
             "m": [e for e in o["end"] if e not in ch], "ok": sum(e in ch for e in o["end"]) - len(wrong)}
        size = len(d["w"]) + len(d["x"]) + len(d["m"])
        if best is None or size < best[0]: best = (size, d)
    d = best[1]
    for k in ("w", "x", "m"):
        if len(d[k]) > 14: d[k] = d[k][:14] + [len(d[k]) - 14]
    return {k: v for k, v in d.items() if v} or None


def share(rows) -> list[int]:
    rows = list(rows)
    return [sum(r["result"] == "richtig" for r in rows), len(rows)]


def n_devices(c: dict) -> int:
    o = action_options(c["expect"])
    return len(o[0]["end"]) if o else 0


def med(rows) -> float | None:
    t = [r["ms"] for r in rows if r["ms"] is not None and r["handled"]]
    return round(statistics.median(t), 1) if t else None


def build() -> dict:
    summary = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))
    systems, sets, explorer = {}, {}, {}
    for lang in LANGS:
        homes, cases = load_homes(lang), load_cases(lang)
        order = list(cases)
        recs, cells, criticals = [], {}, []
        for s in (s for s in summary if s["language"] == lang):
            stem = s["file"].removesuffix(".json")
            m = meta.system(stem, s["label"])
            slug = m["slug"]
            systems.setdefault(slug, dict(m, label=s["label"], stem=stem, local=bool(s["lokal"])))
            rows, date = load_rows(lang, s["file"])
            rows = {i: r for i, r in rows.items() if i in cases}
            main = [r for r in rows.values() if r["category"] != SAFETY]
            of = lambda sc: [r for i, r in rows.items() if cases[i]["scen"] in sc]
            big = [k for k in SCEN if k not in EVERYDAY]
            sm, scen = s["summary"], {k: v for k, v in (s.get("scenarios") or {}).items() if v}
            pm = math.sqrt(sum(v["plus_minus"] ** 2 for v in scen.values())) / len(SCEN) if s["index"] is not None else None
            err = lambda rs: [sum(error_kind(r) is None for r in rs)] + [sum(error_kind(r) == e for r in rs) for e in ERRORS]
            has_big = bool(of(big))
            recs.append(dict(
                s=slug, index=s["index"], pm=round(pm) if pm is not None else None,
                scen={k: [v["rating"], v["plus_minus"], v["right"], v["cases"], v["critical"]] for k, v in scen.items()},
                levels=[[sm["stufen"][str(i)]["richtig"], sm["stufen"][str(i)]["n"]] for i in range(1, 6)],
                crit=sum(v["critical"] for v in scen.values()), crit_ev=sm["kritisch"],
                safety=[sm["sicherheit"]["richtig"], sm["sicherheit"]["n"]], clarify=[sm["rueckfragen"]["richtig"], sm["rueckfragen"]["n"]],
                wrong=sm["fehlschaltungen"], ms=sm["zeit_ms"]["median"], p95=sm["zeit_ms"]["p95"], ms_big=med(of(big)) if has_big else None,
                overall=sm["hauptwertung"]["quote"], hidden=s["secret"]["hauptwertung"]["quote"] if s.get("secret") else None,
                hw=s.get("hardware") or "", date=date, cases=len(rows),
                skills={c: share(r for r in of(EVERYDAY) if r["category"] == c) for c in sm["kategorien"]},
                tasks={k: {c: share(r for r in of([k]) if r["category"] == c) for c in sorted({r["category"] for r in of([k])})} for k in scen},
                size=[share(r for r in main if a <= n_devices(cases[r["id"]]) <= b) for a, b in BUCKETS] if s["index"] is not None else None,
                errors=err(of(EVERYDAY)), errors_big=err(of(big)) if has_big else None))
            cells[slug] = {i: r for i, r in rows.items()}
            criticals += [[slug, i, list(r["critical"])] for i, r in rows.items() if r["critical"]]
        mean = lambda r: sum(v[0] for v in r["scen"].values()) / max(len(r["scen"]), 1)
        # systems with an index first, the others by their mean rating so far and without a rank
        recs.sort(key=lambda r: (r["index"] is None, -(r["index"] if r["index"] is not None else mean(r))))
        for i, r in enumerate(recs, 1):
            r["rank"] = i if r["index"] is not None else None
        slugs = [r["s"] for r in recs]
        code = {"richtig": "r", "falsch": "f", "nicht_erkannt": "n"}
        sets[lang] = dict(rows=recs, cases={k: sum(c["scen"] == k for c in cases.values()) for k in SCEN},
                          bucket_n=[sum(a <= n_devices(c) <= b and c["category"] != SAFETY for c in cases.values()) for a, b in BUCKETS],
                          criticals=[[s, i, [homes[cases[i]["scen"]]["names"].get(x, x) for x in e], cases[i]["text"], cases[i]["scen"]] for s, i, e in criticals],
                          bits={s: "".join(code[cells[s][i]["result"]] if i in cells[s] else "-" for i in order) for s in slugs},
                          homes={k: {x: h[x] for x in ("devices", "rooms", "kinds")} for k, h in homes.items()})
        explorer[lang] = {}
        for k in SCEN:
            out = []
            used = set()
            for i in (i for i in order if cases[i]["scen"] == k):
                cc = compact_case(cases[i])
                cc["r"] = {}
                for s in slugs:
                    r = cells[s].get(i)
                    if not r: continue
                    item = [code[r["result"]], round(r["ms"]) if r["ms"] is not None else None, re.sub(r"\s+", " ", r["speech"] or "").strip()]
                    d = diff(cases[i], r) if r["result"] != "richtig" else None
                    kind = error_kind(r)
                    if kind: item += [kind, d or 0]
                    if r["critical"]: item += [1]
                    cc["r"][s] = item
                    if d: used.update(e if isinstance(e, str) else e[0] for key in ("w", "x", "m") for e in d.get(key, []) if not isinstance(e, int))
                used.update(e for e, _ in cc["x"].get("e", []))
                out.append(cc)
            explorer[lang][k] = dict(names={e: homes[k]["names"].get(e, e) for e in sorted(used)}, cases=out)
    order = {s: i for i, s in enumerate(dict.fromkeys(r["s"] for l in LANGS for r in sets[l]["rows"]))}
    return dict(systems=dict(sorted(systems.items(), key=lambda x: order[x[0]])), sets=sets, explorer=explorer, summary=summary)


if __name__ == "__main__":
    d = build()
    for lang in LANGS:
        for r in d["sets"][lang]["rows"]:
            print(lang, r["rank"], r["s"], r["index"], r["pm"], r["crit"], r["ms"], r["p95"], r["ms_big"], r["size"], r["errors"], r["errors_big"])
        print({k: len(json.dumps(v, ensure_ascii=False, separators=(",", ":"))) for k, v in d["explorer"][lang].items()})
    print(len(json.dumps(d["sets"], ensure_ascii=False, separators=(",", ":"))))
