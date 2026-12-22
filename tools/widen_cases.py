"""Accepts more than one right reading where a command leaves it open. Run after generate_cases.py and generate_cases_en.py:
    python3 tools/widen_cases.py

"Turn the light on in the bedroom" can mean every lamp in the room or just the ceiling light. Until test set 2.0 only every
lamp was right, so systems that turned on the ceiling light lost these cases, although nobody in the room would complain.
From 2.1 on, the ceiling light has to be on and the other lamps of the room are up to the system. If the ceiling light
is on already, asking which lamp is meant is right as well. "All lights", "the lights" and switching off stay as they were.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

LIGHT = {  # case -> the ceiling light that has to be on
    "wohnung-0069": "light.schlafzimmer_decke", "wohnung-0070": "light.wohnzimmer_deckenlampe", "wohnung-0071": "light.wohnzimmer_deckenlampe", "wohnung-0178": "light.kueche_decke",
    "wohnung-0179": "light.schlafzimmer_decke", "wohnung-0198": "light.schlafzimmer_decke", "wohnung-0199": "light.kueche_decke",
    "haus-0068": "light.buero_decke", "haus-0081": "light.kueche_decke", "haus-0085": "light.schlafzimmer_decke", "haus-0086": "light.schlafzimmer_decke", "haus-0087": "light.wohnzimmer_decke",
    "haus-0088": "light.wohnzimmer_decke", "haus-0231": "light.bad_decke", "haus-0237": "light.schlafzimmer_decke", "haus-0259": "light.schlafzimmer_decke",
    "apartment-0072": "light.kitchen_ceiling", "apartment-0074": "light.living_room_ceiling_lamp", "apartment-0183": "light.kitchen_ceiling",
    "house-0071": "light.bathroom_ceiling", "house-0084": "light.kitchen_ceiling", "house-0092": "light.office_ceiling", "house-0316": "light.bedroom_ceiling",
}
VERSION = "2.1"  # version in which these expectations changed
CHANGED = {*LIGHT, "haus-0092", "haus-0325", "house-0209"}


def widened(case: dict, home: dict) -> dict:
    """The case with its new expectation and version, unchanged if it is not one of the listed cases."""
    if case["id"] in CHANGED:
        return {**expectation(case, home), "version": VERSION}
    return case


def expectation(case: dict, home: dict) -> dict:
    e = case["expect"]
    if case["id"] in LIGHT and e["type"] == "action":
        main = LIGHT[case["id"]]
        others = [i for i in e["end"] if i != main]
        action = {"type": "action", "end": {main: e["end"][main]}, "allow": others + (e.get("allow") or [])}
        lit = home[main].get("state") in (True, "on")
        return {**case, "expect": {"type": "any_of", "options": [action, {"type": "rueckfrage"}]} if lit else action}
    if case["id"] == "haus-0325" and e["type"] == "action":  # turn on the light in the bathroom, then dim it
        main, other = "light.bad_decke", "light.bad_spiegel"
        return {**case, "expect": {"type": "any_of", "options": [e, {"type": "action", "end": {main: e["end"][main], other: {"state": "off"}}}]}}
    if case["id"] == "haus-0092" and e["type"] == "action":  # shutters in the garden, where there is only an awning
        return {**case, "expect": {"type": "any_of", "options": [e, {"type": "none"}]}}
    if case["id"] == "house-0209":  # "Yes, it is on. The desk lamp is off." is a right answer
        return {**case, "expect": {**e, "not": ["No,"]}}
    return case


def main() -> None:
    from bench.run import rescore, start_states  # noqa: PLC0415
    ids: set[str] = set()
    for lang, homes in (("de", ("wohnung", "haus")), ("en", ("apartment", "house"))):
        for h in homes:
            f = ROOT / "cases" / lang / f"{h}.jsonl"
            home = {e["id"]: e for e in yaml.safe_load((ROOT / "homes" / lang / f"{h}.yaml").read_text(encoding="utf-8"))["entities"]}
            old = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
            new = [widened(c, home) for c in old]
            ids |= {c["id"] for c in new if c["id"] in CHANGED}
            f.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in new), encoding="utf-8")
            print(f"{lang} {h}: {len(new)} cases, {sum(a != b for a, b in zip(old, new))} widened")
        for f in sorted((ROOT / "results" / lang).glob("*.json")):  # no new requests: the stored changes are scored again
            done = rescore(f, lang, ids)
            if done:
                print(f"{f.relative_to(ROOT)}: {len(done)} stored results scored again")


if __name__ == "__main__":
    main()
