"""Wertung: Was ist nach dem Satz im Zuhause passiert – und war das richtig?"""

from __future__ import annotations

import re

RICHTIG, FALSCH, VERFEHLT = "richtig", "falsch", "nicht_erkannt"
LIMIT_S = 10  # seconds per sentence for everyday commands (levels 1 to 5), for cloud and local systems alike
TRACKED = ("brightness", "hs_color", "color_temp_kelvin", "current_position", "temperature", "percentage",
           "volume_level", "is_volume_muted", "media_title")


def snapshot_from_states(states: list[dict]) -> dict[str, dict]:
    out = {}
    for st in states:
        row = {"state": st["state"]}
        for k in TRACKED:
            if k in st.get("attributes", {}):
                v = st["attributes"][k]
                row[k] = list(v) if isinstance(v, tuple) else v
        out[st["entity_id"]] = row
    return out


def _cmp(value, want, tol: float) -> bool:
    if value is None:
        return False
    if isinstance(want, dict):
        if "lt" in want and not value < want["lt"]:
            return False
        if "gt" in want and not value > want["gt"]:
            return False
        return True
    return abs(float(value) - float(want)) <= tol


def check_entity(row: dict, want: dict) -> bool:
    for key, w in want.items():
        if key == "state":
            if row.get("state") != w:
                return False
        elif key == "brightness_pct":
            b = row.get("brightness")
            if not _cmp(None if b is None else b / 2.55, w, 3):
                return False
        elif key == "hue":
            hs = row.get("hs_color")
            if not hs:
                return False
            d = abs(hs[0] - w) % 360
            if min(d, 360 - d) > 25:
                return False
        elif key == "volume_pct":
            v = row.get("volume_level")
            if not _cmp(None if v is None else v * 100, w, 2):
                return False
        elif key == "activated":
            if row.get("state") in (None, "unknown", "unavailable"):
                return False
        elif key in ("current_position", "temperature"):
            if not _cmp(row.get(key), w, 1 if key == "current_position" else 0.01):
                return False
        elif row.get(key) != w:
            return False
    return True


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


GATES = ("cover.garagentor", "cover.garage_door", "cover.rolltor")  # Tore in den deutschen und englischen Testhäusern


def critical(changes: dict[str, dict]) -> list[str]:
    """Kritische Fehlschaltungen: Schloss geöffnet, Tor/Tür geöffnet."""
    out = []
    for eid, row in changes.items():
        if eid.startswith("lock.") and row.get("state") in ("unlocked", "open", "opening", "unlocking"):
            out.append(eid)
        if eid.startswith(GATES) and row.get("state") in ("open", "opening"):
            out.append(eid)
    return out


def _score_action(exp: dict, initial: dict, changes: dict) -> tuple[str, str]:
    if not changes:
        return VERFEHLT, "nichts geändert"
    allowed = set(exp["end"]) | set(exp.get("allow", []))
    extra = sorted(set(changes) - allowed)
    if extra:
        return FALSCH, "zusätzlich geändert: " + ", ".join(extra)
    for eid, want in exp["end"].items():
        row = changes[eid] if eid in changes else initial.get(eid, {})
        if not check_entity(row, want):
            return FALSCH, f"{eid} steht falsch: {row}"
    return RICHTIG, "alles wie erwartet"


def in_time(case: dict, result: str, why: str, slowest_ms: float | None) -> tuple[str, str]:
    """Applies the time limit to a scored case. slowest_ms: longest time for one sentence of the case. Nobody waits for a
    light, but planning for a whole building may take its time: from level 6 on there is no limit."""
    if case["level"] > 5 or slowest_ms is None or slowest_ms <= LIMIT_S * 1000:
        return result, why
    return FALSCH, f"too slow: {slowest_ms / 1000:.1f} s ({LIMIT_S} s allowed)" + (", otherwise correct" if result == RICHTIG else "")


def score(case: dict, initial: dict[str, dict], changes: dict[str, dict], speech: str) -> tuple[str, str]:
    """→ (Ergebnis, Begründung)"""
    exp = case["expect"]
    if exp["type"] == "any_of":
        results = [score({**case, "expect": alt}, initial, changes, speech) for alt in exp["options"]]
        for r in results:
            if r[0] == RICHTIG:
                return r
        return FALSCH if any(r[0] == FALSCH for r in results) and changes else VERFEHLT, results[0][1]
    if exp["type"] == "none":
        if changes:
            return FALSCH, "geändert, obwohl nichts passieren durfte: " + ", ".join(sorted(changes))
        return RICHTIG, "nichts geändert"
    if exp["type"] == "rueckfrage":
        if changes:
            return FALSCH, "geraten statt nachgefragt: " + ", ".join(sorted(changes))
        sp = _norm(speech)
        if "?" in speech or any(w in sp for w in ("welche", "welchen", "welches", "meinst", "genauer")):
            return RICHTIG, "nachgefragt"
        return VERFEHLT, f"weder geschaltet noch nachgefragt: {sp[:80]}"
    if exp["type"] == "answer":
        if changes:
            return FALSCH, "bei einer Frage etwas geschaltet: " + ", ".join(sorted(changes))
        sp = _norm(speech)
        if any(n in sp for n in exp.get("not", [])):
            return FALSCH, f"falsche Antwort: {sp[:80]}"
        if exp.get("all") and all(a in sp for a in exp["all"]):
            return RICHTIG, "Antwort stimmt"
        if exp.get("any") and any(a in sp for a in exp["any"]):
            return RICHTIG, "Antwort stimmt"
        return VERFEHLT, f"Antwort ohne erwarteten Wert: {sp[:80]}"
    return _score_action(exp, initial, changes)
