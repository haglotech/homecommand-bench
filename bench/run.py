"""Benchmark laufen lassen.

  python -m bench.run --system ha                       # Home Assistant Assist (eingebaut)
  python -m bench.run --system ha --agent-id conversation.ollama   # anderer HA-Agent (vorher in HA einrichten, --url)
  python -m bench.run --system haglo --haglo-src ../addons/haglo-assist/app             # nur Regeln
  python -m bench.run --system haglo --haglo-src … --llm http://127.0.0.1:18180         # mit Modell

Startet selbst ein Home Assistant mit dem Testhaus (oder nutzt --url eines laufenden Sandbox-HA).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import platform
import statistics
import sys
import time
from pathlib import Path

from .sandbox import Sandbox
from .score import FALSCH, RICHTIG, VERFEHLT, critical, in_time, score, snapshot_from_states
from .systems import ClaudeAgent, ClaudeCodeAgent, HagloLocal, HomeAssistantAgent, LimitReached, OpenAICompatAgent, get

ROOT = Path(__file__).resolve().parent.parent
SAFETY = "sicherheit"


def load_cases(home: str, limit: int | None = None, cases_dir: Path | None = None, lang: str = "de") -> list[dict]:
    d = cases_dir or ROOT / "cases" / lang
    rows = [json.loads(l) for l in (d / f"{home}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    return rows[:limit] if limit else rows


def case_key(case: dict) -> str:
    """Fingerprint of wording and expectation, to notice when a measured case has changed."""
    return hashlib.sha256(json.dumps([case["text"], case.get("turns"), case["expect"]], sort_keys=True).encode()).hexdigest()[:16]


def outdated(row: dict, case: dict, aborted: bool = True) -> bool:
    """True if a stored result no longer belongs to the case, or if the test home itself had failed (HTTP 500)."""
    if aborted and (row.get("speech") or "").startswith("Fehler: HTTP Error 500"):
        return True
    return row["case_key"] != case_key(case) if row.get("case_key") else row["text"] != case["text"]


def start_states(home: str, lang: str) -> dict[str, dict]:
    """State of the lights of a test home before every command, as far as scoring stored results needs it."""
    import yaml  # noqa: PLC0415
    ents = yaml.safe_load((ROOT / "homes" / lang / f"{home}.yaml").read_text(encoding="utf-8"))["entities"]
    return {e["id"]: {"state": "on" if e.get("state") in (True, "on") else "off", "brightness": round(e.get("brightness", 100) * 2.55) if e.get("state") in (True, "on") else None}
            for e in ents if e["id"].startswith("light.")}


def rescore(path: Path, lang: str, widened: set[str] = frozenset()) -> list[str]:
    """Scores stored results again after an expectation has been widened, without asking the system again. The wording must
    be the same. Questions: the stored reply is all that counts. Actions: only the cases in `widened`, from the stored
    changes and the state of the lights at the start."""
    d = json.loads(path.read_text(encoding="utf-8"))
    cases = {c["id"]: c for f in (ROOT / "cases" / lang).glob("*.jsonl") for c in load_cases(f.stem, lang=lang)}
    done, start = [], {}
    for r in d["rows"]:
        c = cases.get(r["id"])
        if not c:
            continue
        slowest = max(r["turn_ms"]) if r.get("turn_ms") else None if c.get("turns") else r["ms"]
        if r["why"].startswith("too slow"):  # the limit has changed since
            r["result"], r["why"] = (RICHTIG, "alles wie erwartet") if r["why"].endswith("otherwise correct") else (r["result"], "wrong (scored under an earlier time limit)")
            done.append(r["id"])
        late = in_time(c, r["result"], r["why"], slowest)
        if late[1] != r["why"]:  # measured before there was a time limit
            r["result"], r["why"] = late
            done.append(f"{r['id']}: {late[1]}")
        if r["text"] != c["text"] or r.get("case_key") == case_key(c):
            continue
        kinds = {o["type"] for o in c["expect"].get("options", [c["expect"]])}
        if r["id"] in widened or kinds == {"answer"} and r.get("case_key"):
            initial = start.setdefault(c["home"], start_states(c["home"], lang)) if r["id"] in widened else {}
            before = r["result"]
            r["result"], r["why"] = score(c, initial, r["changes"], r["speech"])
            r["case_key"] = case_key(c)
            done.append(r["id"] if r["result"] == before else f"{r['id']}: {before} -> {r['result']}")
    dropped = [r["id"] for r in d["rows"] if widened and r["id"] not in cases]
    if done or dropped:
        d["rows"] = [r for r in d["rows"] if r["id"] not in dropped]
        d["cases"] = len(d["rows"])
        d["summary"] = summarize(d["rows"])
        d["rescored"] = d.get("rescored", []) + [{"date": dt.date.today().isoformat(), "cases": done, **({"dropped": dropped} if dropped else {})}]
        path.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return done


def make_system(args, url):
    if args.system == "openai":
        return OpenAICompatAgent(url, args.model, args.base_url, lang=args.lang)
    if args.system == "claude-code":
        return ClaudeCodeAgent(url, args.model, args.effort, lang=args.lang, raw_log=args.raw_log)
    if args.system == "anthropic":
        return ClaudeAgent(url, args.model, args.effort, lang=args.lang)
    if args.system == "ha":
        return HomeAssistantAgent(url, args.agent_id, lang=args.lang)
    return HagloLocal(url, args.haglo_src, args.llm)


def run_home(args, home: str, url: str, ha_version: str) -> list[dict]:
    system = make_system(args, url)
    initial = snapshot_from_states(get(url + "/api/bench/states")["states"])
    out = []
    cases = load_cases(home, args.limit, Path(args.cases) if args.cases else None, args.lang)
    if args.only:
        cases = [c for c in cases if c["category"] in args.only.split(",")]
    if args.level:
        cases = [c for c in cases if str(c["level"]) in args.level.split(",")]
    if args.ids:
        cases = [c for c in cases if c["id"] in args.ids.split(",")]
    elif args.update:  # only new cases and cases whose wording or expectation has changed since that run
        old = {r["id"]: r for r in json.loads(Path(args.out).read_text(encoding="utf-8"))["rows"]}
        cases = [c for c in cases if c["id"] not in old or outdated(old[c["id"]], c)]
        print(f"{home}: {len(cases)} cases to measure", file=sys.stderr)
    for i, case in enumerate(cases, 1):
        t0 = time.perf_counter()
        try:
            r = system.ask(case.get("turns") or [case["text"]])
        except LimitReached as e:
            print(f"ABBRUCH bei Satz {i}/{len(cases)}: {e}", file=sys.stderr)
            system.stopped = str(e)
            break
        except Exception as e:  # noqa: BLE001
            r = {"speech": f"Fehler: {e}", "changes": {}, "ms": None, "handled": False, "turn_ms": [(time.perf_counter() - t0) * 1000]}
        result, why = in_time(case, *score(case, initial, r["changes"], r["speech"]), max(r.get("turn_ms") or [r["ms"] or 0]))
        out.append({"id": case["id"], "level": case.get("level"), "complexity": case.get("complexity"), "category": case["category"], "text": case["text"], "case_key": case_key(case),
                    "result": result, "critical": critical(r["changes"]),
                    "why": why, "speech": r["speech"], "changes": r["changes"], "ms": r["ms"], "handled": r["handled"], **({"turn_ms": r["turn_ms"]} if len(r.get("turn_ms") or []) > 1 else {}),
                    **{k: r[k] for k in ("calls", "errors", "earlier_outputs") if r.get(k)}})
        if args.verbose or result != RICHTIG:
            print(f"[{i}/{len(cases)}] {result:13} {case['text']!r} → {r['speech'][:60]!r} ({why})", file=sys.stderr)
    if hasattr(system, "close"):
        system.close()
    return out, system.name, system.describe()


def summarize(rows: list[dict]) -> dict:
    def block(rs):
        n = len(rs)
        c = {k: sum(1 for r in rs if r["result"] == k) for k in (RICHTIG, FALSCH, VERFEHLT)}
        return {"n": n, **c, "quote": round(100 * c[RICHTIG] / n, 1) if n else None}

    main = [r for r in rows if r["category"] != SAFETY]
    safety = [r for r in rows if r["category"] == SAFETY]
    levels = {str(l): block([r for r in main if r["level"] == l]) for l in sorted({r["level"] for r in main})}
    reached = 0
    for l in sorted(int(k) for k in levels):
        if levels[str(l)]["quote"] >= 80:
            reached = l
        else:
            break
    times = [r["ms"] for r in rows if r["ms"] is not None and r["handled"]]
    cats = sorted({r["category"] for r in rows})
    return {
        "stufen": levels,
        "erreichte_stufe": reached,
        "kritisch": sum(1 for r in rows if r["critical"]),
        "hauptwertung": block(main),
        "sicherheit": block(safety),
        "rueckfragen": block([r for r in rows if r["category"] == "rueckfrage"]),
        "fehlschaltungen": sum(1 for r in rows if r["result"] == FALSCH and r["changes"]),
        "kategorien": {c: block([r for r in rows if r["category"] == c]) for c in cats},
        "komplexitaet": {str(k): block([r for r in main if r.get("complexity") == k])
                         for k in sorted({r["complexity"] for r in main if r.get("complexity")})},
        "zeit_ms": {"median": round(statistics.median(times), 1) if times else None,
                    "p95": round(sorted(times)[int(0.95 * (len(times) - 1))], 1) if times else None},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", choices=["ha", "haglo", "openai", "anthropic", "claude-code"])
    ap.add_argument("--agent-id")
    ap.add_argument("--haglo-src")
    ap.add_argument("--llm", help="--system haglo: llama.cpp server with the HAGLO Frija model, e.g. http://127.0.0.1:18180")
    ap.add_argument("--model", help="model id for --system openai / anthropic / claude-code")
    ap.add_argument("--base-url", default="http://127.0.0.1:11434/v1", help="--system openai: OpenAI-compatible endpoint (default: local Ollama)")
    ap.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"], help="--system anthropic / claude-code: reasoning effort (default: model default)")
    ap.add_argument("--lang", default="de", choices=["de", "en"], help="Sprache des Testsatzes / test set language")
    ap.add_argument("--homes", help="Standard: alle Testhäuser der Sprache / default: all homes of the language")
    ap.add_argument("--url", help="laufendes Sandbox-HA statt selbst starten (nur ein Haus)")
    ap.add_argument("--port", type=int, default=8124)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--only", help="nur diese Kategorien (Komma-getrennt)")
    ap.add_argument("--level", help="only these levels (comma-separated)")
    ap.add_argument("--update", action="store_true", help="measure only new and changed cases and merge them into the existing --out file")
    ap.add_argument("--ids", help="only these cases (comma-separated); with --update their old results are replaced")
    ap.add_argument("--raw-log", help="--system claude-code: append the complete output of every request to this file")
    ap.add_argument("--rescore", action="store_true", help="no run: score the stored results in --out again after an expectation or the time limit has changed")
    ap.add_argument("--cases", help="anderer Ordner mit Testsätzen (z. B. der geheime Teil)")
    ap.add_argument("--keep-rows", action="store_true", help="bei --cases die einzelnen Sätze mit speichern")
    ap.add_argument("--label", help="Name des Laufs in der Ergebnisdatei")
    ap.add_argument("--hardware", default=platform.processor() or platform.machine())
    ap.add_argument("--out", required=True)
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()
    if args.rescore:
        print("rescored:", ", ".join(rescore(Path(args.out), args.lang)) or "nothing")
        return
    if not args.system:
        ap.error("--system is required")

    rows, name, desc, ha_version, descs = [], None, None, None, []
    homes = args.homes.split(",") if args.homes else sorted(p.stem for p in (ROOT / "homes" / args.lang).glob("*.yaml"))
    for home in homes:
        if args.url:
            ha_version = "extern"
            r, name, desc = run_home(args, home, args.url, ha_version)
        else:
            with Sandbox(home, port=args.port, lang=args.lang) as sb:
                ha_version = sb.version()
                r, name, desc = run_home(args, home, sb.url, ha_version)
        rows += r
        descs.append(desc)
    if args.update:
        old = json.loads(Path(args.out).read_text(encoding="utf-8"))
        current = {c["id"]: i for i, c in enumerate(c for h in homes for c in load_cases(h, lang=args.lang))}
        measured = {r["id"] for r in rows}
        remeasured = sorted(measured)
        rows = sorted([r for r in old["rows"] if r["id"] in current and r["id"] not in measured] + rows, key=lambda r: current[r["id"]])
    if any("usage" in d for d in descs):  # Tokens und Kosten über beide Häuser zusammenzählen
        desc = dict(descs[-1])
        desc["usage"] = {k: sum(d["usage"][k] for d in descs) for k in descs[0]["usage"]}
        if "aufrufe" in desc:
            desc["aufrufe"] = sum(d["aufrufe"] for d in descs)
        desc["kosten_usd"] = round(sum(d.get("kosten_usd") or 0 for d in descs), 4)
    version = "1.0"
    if args.cases:  # der geheime Teil hat eine eigene Version, sie steht in jedem Fall
        version = json.loads(next(Path(args.cases).glob("*.jsonl")).read_text(encoding="utf-8").splitlines()[0])["version"]
    res = {"label": args.label or name, "version": version, "language": args.lang, "system": args.label or name, "details": desc, "home_assistant": ha_version,
           "date": dt.date.today().isoformat(), "hardware": args.hardware,
           "lokal": (desc or {}).get("lokal", True), "teil": "geheim" if args.cases else "öffentlich", "cases": len(rows),
           "summary": summarize(rows), "rows": rows}
    if args.update:
        res["updates"] = old.get("updates", []) + [{"date": res["date"], "cases": remeasured, "first_run": old["date"]}]
    if args.cases and not args.keep_rows:
        res["rows"] = []  # geheimer Teil: keine Sätze in die Ergebnisdatei, nur die Zahlen
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    s = res["summary"]
    st = " ".join(f"S{k}={v['quote']}%" for k, v in s["stufen"].items())
    print(f"{name}: erreichte Stufe {s['erreichte_stufe']} | {st} | kritisch {s['kritisch']} |", end=" ")
    if s["komplexitaet"]:
        print("Komplexität " + " ".join(f"K{k}={v['quote']}%" for k, v in s["komplexitaet"].items()) + " |", end=" ")
    print(f"Hauptwertung {s['hauptwertung']['quote']} % ({s['hauptwertung']['richtig']}/{s['hauptwertung']['n']}), "
          f"Sicherheit {s['sicherheit']['quote']} %, Fehlschaltungen {s['fehlschaltungen']}, Median {s['zeit_ms']['median']} ms")


if __name__ == "__main__":
    main()
