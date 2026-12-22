"""Generates the extreme tasks of HomeCommand Bench 2.1 for the four large scenarios, in German and English.

Everyday goals that cannot be reached by following rules one after the other: use the available power as well as
possible, take exactly enough load off the grid, give everybody a room that fits, get by with as few meeting rooms as
possible. A system has to weigh the options against each other, as a good caretaker would with pen and paper.

Every task has exactly one right solution, found here by checking all combinations. A task is only kept if
  - the obvious shortcuts (largest first, smallest first, swapping one item) lead to a different, wrong result, and
  - every condition in the text matters: leaving one out changes the result or makes it ambiguous.
Details: docs/METHODOLOGY.md.

Uses the test homes of the other generators without changing them and adds its cases to their files, so run it last:
    python3 tools/make_extreme.py
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
from pathlib import Path

import make_commercial as com
import make_frontier as fro
import make_level6 as l6

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261224
VERSION = "2.1"
PREFIX = "extrem_"  # category names of this file
ON, OFF = com.ON, com.OFF
heat, t2, hm, join = com.heat, com.t2, com.hm, com.join
PEOPLE = ["Tom", "Lea", "Ben", "Mia", "Jan", "Eva", "Max", "Ida"]


# ---------------------------------------------------------------------------------------------- searching

def subsets(items: list, most: int | None = None):
    for n in range(len(items) + 1 if most is None else min(most, len(items)) + 1):
        yield from itertools.combinations(items, n)


def only_best(options, value) -> tuple | None:
    """The option with the smallest value, or None if two options share it."""
    best, tie = None, False
    for o in options:
        v = value(o)
        if best is None or v < best[0]:
            best, tie = (v, o), False
        elif v == best[0]:
            tie = True
    return None if best is None or tie else best[1]


def one_swap(start: frozenset, items: list, allowed, value) -> frozenset:
    """Improves a selection by adding, removing or exchanging single items until nothing gets better."""
    now = start
    while True:
        near = [now | {b} for b in items] + [now - {a} for a in now] + [now - {a} | {b} for a in now for b in items]
        better = min((x for x in near if allowed(x)), key=value, default=now)
        if not allowed(now) and allowed(better) or allowed(better) and value(better) < value(now):
            now = better
        else:
            return now


def assignments(people: list, rooms: list, fits: dict, pairs: list, limit: int = 2) -> list[dict]:
    """Up to limit ways to give everybody a room of their own. pairs: (a, b, test(room of a, room of b))"""
    found: list[dict] = []
    order = sorted(people, key=lambda p: len(fits[p]))

    def place(i: int, got: dict) -> None:
        if len(found) >= limit:
            return
        if i == len(order):
            found.append(dict(got))
            return
        p = order[i]
        for r in fits[p]:
            if r in got.values():
                continue
            got[p] = r
            if all(test(got[a], got[b]) for a, b, test in pairs if p in (a, b) and a in got and b in got):
                place(i + 1, got)
            del got[p]

    place(0, {})
    return found


def puzzle(rnd: random.Random, people: list, rooms: list, single, double, count: tuple[int, int]) -> tuple[dict, list, dict] | None:
    """Random wishes with exactly one solution, none of them superfluous, and nobody has only one possible room.
    single(rnd, person, room), double(rnd, a, b, room a, room b) -> wish that is true for the hidden solution, or None.
    A wish is (kind, value, ...); its test comes from TESTS."""
    truth = dict(zip(people, rnd.sample(rooms, len(people))))
    wishes = []
    for p in people:
        for _ in range(3):
            w = single(rnd, truth[p])
            if w and not any(x[0] == p and x[2][0] == w[0] for x in wishes):
                wishes.append((p, None, w))
    for a, b in rnd.sample(list(itertools.permutations(people, 2)), 14):
        w = double(rnd, truth[a], truth[b])
        if w and not any({x[0], x[1]} == {a, b} for x in wishes):
            wishes.append((a, b, w))

    def ways(ws, limit=2):
        fits = {p: [r for r in rooms if all(TESTS[w[0]](r, w[1]) for q, b, w in ws if q == p and b is None)] for p in people}
        pairs = [(a, b, TESTS[w[0]]) for a, b, w in ws if b is not None]
        return assignments(people, rooms, fits, pairs, limit), fits

    if len(ways(wishes)[0]) != 1:
        return None
    rnd.shuffle(wishes)
    for w in list(wishes):
        rest = [x for x in wishes if x is not w]
        if len(ways(rest)[0]) == 1:
            wishes = rest
    got, fits = ways(wishes)
    if not count[0] <= len(wishes) <= count[1] or min(map(len, fits.values())) < 2 or any(p not in {x for a, b, _ in wishes for x in (a, b)} for p in people):
        return None
    wishes.sort(key=lambda x: (people.index(x[0]), x[1] is not None))
    return got[0], wishes, fits


# Rooms are dicts; which keys exist depends on the home.
TESTS = {
    "warm": lambda r, x: r["temp"] >= x, "cool": lambda r, x: r["temp"] < x, "closed": lambda r, x: not r["window"],
    "kind": lambda r, x: r["kind"] == x, "notkind": lambda r, x: r["kind"] != x, "dry": lambda r, x: r["hum"] < x, "damp": lambda r, x: r["hum"] > x,
    "unit": lambda r, x: r["unit"] in x, "warmer": lambda a, b: a["temp"] > b["temp"], "drier": lambda a, b: a["hum"] < b["hum"],
    "sameunit": lambda a, b: a["unit"] == b["unit"], "otherunit": lambda a, b: a["unit"] != b["unit"],
    "maxseats": lambda r, x: r["seats"] <= x, "floors": lambda r, x: r["floor"] in x, "free": lambda r, x: r["seats"] >= x[2] and com.free(r, x[0], x[1]),
    "samefloor": lambda a, b: a["floor"] == b["floor"], "otherfloor": lambda a, b: a["floor"] != b["floor"], "bigger": lambda a, b: a["seats"] > b["seats"],
}


# ---------------------------------------------------------------------------------------------- charging points: use the power as well as possible

def cars_split(M, p):
    cars = [c for c in M["chargers"].values() if c["car"]]
    fixed = [c for c in cars if c["car"] == "customer" or (p["low"] and c["car"] == "pool" and c["soc"] < p["low"])]
    return fixed, [c for c in cars if c not in fixed]


def kw10(cs) -> int:
    return sum(round(c["kw"] * 10) for c in cs)


def charge(M, rnd):
    p = dict(kw=(rnd.randint(100, 250) if com.big(M) else rnd.randint(28, 84)) / 2, low=rnd.choice([20, 30, 40, 50, 65, 70]))
    key = (M["size"], p["kw"], p["low"])
    if key not in CHARGE:  # there are only a few hundred combinations
        CHARGE[key] = charge_task(M, p)
    return CHARGE[key]


CHARGE: dict = {}


def charge_task(M, p):
    if len(cars_split(M, p)[1]) < (8 if com.big(M) else 6):
        return None

    def best(p):
        fixed, rest = cars_split(M, p)
        room = p["kw"] * 10 - kw10(fixed)
        return None if room < 0 else only_best((s for s in subsets(rest) if kw10(s) <= room), lambda s: -kw10(s))

    keep = best(p)
    if not keep:
        return None
    fixed, rest = cars_split(M, p)
    nos = lambda cs: frozenset(c["no"] for c in cs)  # noqa: E731
    by, room = {c["no"]: c for c in rest}, p["kw"] * 10 - kw10(fixed)
    ok, val = (lambda s: kw10(by[i] for i in s) <= room), (lambda s: -kw10(by[i] for i in s))

    def greedy(key):
        got: frozenset = frozenset()
        for c in sorted(rest, key=key):
            if ok(got | {c["no"]}):
                got |= {c["no"]}
        return got

    quick = [greedy(k) for k in (lambda c: -c["kw"], lambda c: c["kw"], lambda c: c["soc"])]
    quick += [one_swap(q, list(by), ok, val) for q in quick[:2]] if com.big(M) else []
    without = best({**p, "low": None})
    if len(rest) - len(keep) < (3 if com.big(M) else 2) or nos(keep) in quick or without is None or nos(without) == nos(fixed) - nos(cars_split(M, {**p, "low": None})[0]) | nos(keep):
        return None
    end = {f"switch.ladepunkt{c['no']}": OFF for c in rest if c["no"] not in nos(keep)}
    return dict(end=end, key=sorted(nos(keep)), p=p, size=2 ** len(rest))


def charge_text(M, lang, p, v):
    kw, low = com.num(lang, p["kw"]), p["low"]
    if lang == "de":
        return (f"Die Ladepunkte dürfen ab jetzt zusammen höchstens {kw} Kilowatt ziehen, und davon will ich so wenig wie möglich verschenken. Alle Kundenfahrzeuge laden auf jeden "
                f"Fall weiter, genauso alle Poolwagen, deren Akku unter {low} Prozent steht. Beides zählt mit. Von den übrigen Autos laden genau die weiter, mit denen die Summe aller Ladeleistungen so nah wie möglich an {kw} Kilowatt "
                f"kommt, ohne darüber zu gehen. Bei allen anderen Autos schaltest du den Ladepunkt ab. Ein Auto lädt entweder mit seiner jetzigen Leistung oder gar nicht.",
                f"Stromlimit für die Autos: {kw} Kilowatt für alle Ladepunkte zusammen. Such die Kombination, die dieses Limit am besten ausnutzt, also die höchste Gesamtleistung, die nicht über "
                f"{kw} Kilowatt liegt. Fest dabei sind alle Kundenfahrzeuge und alle Poolwagen, deren Akku unter {low} Prozent steht. Die Ladeleistung der einzelnen Autos lässt sich nicht "
                f"ändern. Wer nicht zur besten Kombination gehört, dessen Ladepunkt geht aus.")[v]
    return (f"From now on the charging points may draw {kw} kilowatts in total at most, and I want to waste as little of that as possible. All customer cars keep charging in any "
            f"case, and so do all pool cars whose battery is below {low} percent. Both count towards it. Of the remaining cars, exactly those keep charging that bring the sum of all charging loads as close as possible to {kw} "
            f"kilowatts without going over. Switch off the charging point of every other car. A car charges either with its current load or not at all.",
            f"Power limit for the cars: {kw} kilowatts for all charging points together. Find the combination that makes the best use of it, meaning the highest total load that is not above "
            f"{kw} kilowatts. All customer cars and all pool cars whose battery is below {low} percent are definitely part of it. The load of a single car cannot be changed. If a car is not in "
            f"the best combination, its charging point goes off.")[v]


# ---------------------------------------------------------------------------------------------- shedding load: enough, but as little as possible

def shed(items: dict[str, int], need: int, most: int, group: dict | None = None):
    """items: id -> watts. Smallest sum of at least need with at most most items (per group, if groups are given).
    None if it is not unique or a shortcut finds it too."""
    ids = list(items)
    w = lambda s: sum(items[i] for i in s)  # noqa: E731
    few = (lambda s: len(s) <= most) if group is None else (lambda s: all(sum(group[i] == g for i in s) <= most for g in set(group.values())))
    ok = lambda s: few(s) and w(s) >= need  # noqa: E731
    pool = subsets(ids, most if group is None else None)
    options = [s for s in pool if ok(s)]
    best = only_best(options, w)
    if best is None:
        return None
    if only_best((s for s in subsets(ids, None if len(ids) < 13 else most + 1) if w(s) >= need), w) == best:  # the limit on the number must matter
        return None

    def greedy(key):
        got: frozenset = frozenset()
        for i in sorted(ids, key=key):
            if w(got) < need and few(got | {i}):
                got |= {i}
        return got

    quick = [greedy(lambda i: -items[i]), greedy(lambda i: items[i])]
    quick += [one_swap(q, ids, ok, w) for q in quick if ok(q)]
    return None if frozenset(best) in quick else (best, len(options))


def strips(M, rnd):
    L = com.big(M)
    p = dict(team=rnd.choice(M["teams"]), floors=com.pick_floors(M, rnd, 4) if L else M["floors"], most=rnd.choice([3, 4, 5] if L else [3, 4]))
    cand = {o["no"]: o["load"] for o in com.offices(M, p["floors"]) if o["strip"] and o["team"] != p["team"] and (not o["people"] or not L)}
    if not (10 if L else 8) <= len(cand) <= 18:
        return None
    p["watt"] = 50 * rnd.randint(12, sum(sorted(cand.values())[-p["most"]:]) // 50 - 1)
    got = shed(cand, p["watt"], p["most"])
    if not got or len(got[0]) < 3:
        return None
    others = {o["no"]: o["load"] for o in com.offices(M, p["floors"]) if o["strip"] and (not o["people"] or not L)}
    again = shed(others, p["watt"], p["most"])
    if again and again[0] == got[0]:  # the spared team must matter
        return None
    end = {k: OFF for no in got[0] for k in (com.o_id("strip", no), com.o_id("light", no))}
    return dict(end=end, key=sorted(got[0]), p=p, size=got[1])


def strips_text(M, lang, p, v):
    w, n, team, L = p["watt"], com.WORDS[lang][p["most"]], t2(lang, com.TN[p["team"]]), com.big(M)
    if lang == "de":
        where = f"in leeren Büros auf {com.floors_text(lang, p['floors'])}" if L else "in den Büros"
        also = "" if L else " Es darf auch besetzte Büros treffen."
        return (f"Der Netzbetreiber will, dass wir sofort mindestens {w} Watt weniger ziehen. Schalte dafür Steckdosenleisten {where} aus, höchstens {n} Stück, und nicht beim Team {team}."
                f"{also} Es sollen mindestens {w} Watt wegfallen, aber so wenig wie möglich mehr. Such also die Kombination, die am knappsten darüber liegt. In den betroffenen Büros "
                f"geht auch das Deckenlicht aus, sonst bleibt alles, wie es ist.",
                f"Ich brauche {w} Watt Entlastung, und zwar so genau wie möglich: nicht weniger, aber auch nicht unnötig mehr. Dafür kannst du bis zu {n} Steckdosenleisten {where} "
                f"abschalten, nur das Team {team} bleibt verschont.{also} Nimm genau die Leisten, deren Leistung zusammen am knappsten bei {w} Watt oder darüber liegt, und mach in diesen "
                f"Büros auch das Deckenlicht aus.")[v]
    where = f"in empty offices on {com.floors_text(lang, p['floors'])}" if L else "in the offices"
    also = "" if L else " Occupied offices may be affected too."
    return (f"The grid operator wants us to draw at least {w} watts less right away. Switch off power strips {where} for that, {n} at most, and none of the {team} team.{also} At least {w} watts "
            f"have to go, but as little as possible more than that. So find the combination that is just barely above it. In the offices concerned the ceiling light goes off too, everything "
            f"else stays as it is.",
            f"I need {w} watts of relief, as exactly as possible: not less, but not more than necessary either. You can switch off up to {n} power strips {where} for that, only the {team} team "
            f"is spared.{also} Take exactly those strips whose loads together are {w} watts or just above, and turn off the ceiling light in those offices too.")[v]


# ---------------------------------------------------------------------------------------------- home office: whole teams, as few people as possible

def remote(M, rnd):
    p = dict(watt=50 * rnd.randint(12, 60 if com.big(M) else 40), stay=rnd.choice(M["teams"]), low=rnd.choice([15, 16, 17]))
    sums = {t: (sum(o["load"] for o in com.offices(M) if o["team"] == t), sum(o["people"] for o in com.offices(M) if o["team"] == t)) for t in M["teams"]}
    w, n = (lambda s: sum(sums[t][0] for t in s)), (lambda s: sum(sums[t][1] for t in s))

    def best(stay):
        return only_best((s for s in subsets([t for t in M["teams"] if t != stay]) if w(s) >= p["watt"]), n)

    got = best(p["stay"])
    if not got or len(got) < 2 or best(None) == got or min(abs(w(s) - p["watt"]) for s in subsets(M["teams"])) < 5:
        return None
    rest = [t for t in M["teams"] if t != p["stay"]]

    def greedy(key):
        s: list = []
        for t in sorted(rest, key=key):
            if w(s) < p["watt"]:
                s.append(t)
        return set(s)

    if com.big(M) and set(got) in (greedy(lambda t: -sums[t][0]), greedy(lambda t: sums[t][1]), greedy(lambda t: sums[t][1] / max(sums[t][0], 1))):
        return None
    if not com.big(M) and set(got) == greedy(lambda t: sums[t][1]):
        return None
    end = {}
    for o in com.offices(M):
        if o["team"] in got:
            end.update({com.o_id("heat", o["no"]): heat(p["low"]), com.o_id("light", o["no"]): OFF})
            if o["strip"] is not None:
                end[com.o_id("strip", o["no"])] = OFF
    return dict(end=end, key=sorted(got), p=p, size=2 ** len(rest))


def remote_text(M, lang, p, v):
    w, team = p["watt"], t2(lang, com.TN[p["stay"]])
    if lang == "de":
        return (f"Wir müssen Strom sparen und schicken dafür ganze Teams ins Homeoffice. Die Steckdosenleisten in ihren Büros ziehen gerade zusammen eine bestimmte Leistung, und davon müssen "
                f"insgesamt mindestens {w} Watt wegfallen. Wähl die Teams so aus, dass das klappt und dabei so wenige Leute wie möglich gehen müssen, gezählt nach den Personen, die gerade in den "
                f"Büros sind. Das Team {team} muss bleiben. In allen Büros der gewählten Teams schaltest du dann Steckdosenleiste und Deckenlicht aus und stellst die Heizung auf {p['low']} Grad.",
                f"Welche Teams gehen heim? Die Regel: Ein Team geht ganz oder gar nicht, Team {team} bleibt auf jeden Fall, die Steckdosenleisten der gehenden Teams ziehen zusammen mindestens "
                f"{w} Watt, und es sollen möglichst wenige der Leute betroffen sein, die gerade in den Büros sitzen. Rechne aus, welche Teams das sind, und mach ihre Büros auf allen Etagen "
                f"fertig: Steckdosenleiste aus, Deckenlicht aus, Heizung {p['low']} Grad.")[v]
    return (f"We have to save power and are sending whole teams to work from home. The power strips in their offices currently draw a certain load, and at least {w} watts of that have to go in "
            f"total. Choose the teams so that this works out and as few people as possible have to leave, counting the people who are in the offices right now. The {team} team has to stay. Then "
            f"switch off the power strip and the ceiling light in all offices of the chosen teams and set the heating to {p['low']} degrees.",
            f"Which teams go home? The rule: a team goes completely or not at all, the {team} team stays in any case, the power strips of the teams that leave draw at least {w} watts together, and "
            f"as few as possible of the people sitting in the offices right now should be affected. Work out which teams those are and get their offices on all floors ready: power strip off, "
            f"ceiling light off, heating {p['low']} degrees.")[v]


# ---------------------------------------------------------------------------------------------- meeting rooms: get by with as few as possible

def fits_in(bookings: list, rooms: list, seats: bool = True) -> bool:
    """Can all bookings take place in these rooms? Same times, but any room that is large enough."""
    todo = sorted((a, b, n if seats else 0) for a, b, _, n in bookings)
    sizes = [r["seats"] for r in rooms]
    for a, _, _ in todo:  # at no time more large groups than large rooms
        now = [n for x, y, n in todo if x <= a < y]
        if any(sum(m >= n for m in now) > sum(s >= n for s in sizes) for n in now):
            return False
    dead = set()

    def place(i: int, free_from: tuple) -> bool:  # free_from: (seats, minute) per room
        if i == len(todo):
            return True
        a, b, n = todo[i]
        state = (i, tuple(sorted((s, max(f, a)) for s, f in free_from)))
        if state in dead:
            return False
        for k, (s, f) in enumerate(free_from):
            if f <= a and s >= n and place(i + 1, free_from[:k] + ((s, b),) + free_from[k + 1:]):
                return True
        dead.add(state)
        return False

    return place(0, tuple((s, 0) for s in sizes))


def fewest(M, p, seats=True):
    """Smallest set of rooms for all bookings from p["since"] on; with the same number, the one with the fewest seats."""
    key = (M["size"], p["since"], p["out"], seats)
    if key not in FEWEST:
        rooms = [m for m in M["meeting"].values() if m["key"] != p["out"]]
        todo = [b for m in M["meeting"].values() for b in m["bookings"] if b[0] >= p["since"]]
        sizes = ([s for s in itertools.combinations(rooms, n) if fits_in(todo, list(s), seats)] for n in range(1, len(rooms) + 1))
        FEWEST[key] = only_best(next((ok for ok in sizes if ok), []), lambda s: sum(m["seats"] for m in s))
    return FEWEST[key]


FEWEST: dict = {}


def merge(M, rnd):
    p = dict(since=30 * rnd.randint(16, 30 if com.big(M) else 27), out=rnd.choice(list(M["meeting"])), low=rnd.choice([15, 16, 17]))
    got = fewest(M, p)
    if not got or len(got) < (3 if com.big(M) else 2) or len(got) > len(M["meeting"]) - 2:
        return None
    keys = {m["key"] for m in got}
    rooms = sorted((m for m in M["meeting"].values() if m["key"] != p["out"]), key=lambda m: -m["seats"])
    if keys == {m["key"] for m in rooms[:len(got)]} or fewest(M, p, seats=False) == got or fewest(M, {**p, "out": None}) == got or fewest(M, {**p, "since": 0}) == got:
        return None
    end = {}
    for k in M["meeting"]:
        if k not in keys:
            end.update({com.m_id("light", k): OFF, com.m_id("heat", k): heat(p["low"]), com.m_id("fan", k): OFF, com.m_id("screen", k): OFF})
    return dict(end=end, key=sorted(keys), p=p, size=2 ** len(rooms))


def merge_text(M, lang, p, v):
    at, out, low = hm(p["since"]), p["out"].capitalize(), p["low"]
    if lang == "de":
        return (f"Wir wollen heute mit so wenigen Besprechungsräumen wie möglich auskommen. Alle Buchungen, die um {at} Uhr oder später anfangen, behalten ihre Uhrzeit, dürfen aber in jeden Raum "
                f"umziehen, der genug Plätze hat und in dem dann nichts anderes stattfindet. Direkt hintereinander ist in Ordnung. Was früher angefangen hat, beachtest du nicht, auch wenn es dann noch läuft. {out} fällt aus, der Raum steht nicht zur Verfügung. Finde die "
                f"kleinste Zahl an Räumen, mit der alles unterkommt. Geht das mit verschiedenen Räumen, nimm die mit zusammen den wenigsten Plätzen. In allen Besprechungsräumen, die du dann "
                f"nicht brauchst, auch in {out}, gehen Deckenlicht, Lüftung und Bildschirm aus und die Heizung auf {low} Grad. Die gebrauchten Räume lässt du, wie sie sind.",
                f"Leg die Besprechungen zusammen, damit möglichst viele Räume leer bleiben. Es geht um alle Buchungen mit Beginn ab {at} Uhr, die Zeiten bleiben gleich, nur der Raum darf wechseln. "
                f"Jede Buchung braucht genug Plätze, und in einem Raum darf sich nichts überschneiden, nahtlos hintereinander geht. Frühere Buchungen lässt du außer Acht, auch wenn sie um {at} Uhr noch laufen. {out} ist kaputt und fällt weg. Gibt es mehrere Lösungen mit "
                f"gleich wenigen Räumen, gilt die mit der kleinsten Summe an Plätzen. Alle übrigen Besprechungsräume samt {out} machst du aus: Licht, Lüftung und Bildschirm aus, Heizung "
                f"{low} Grad. In den genutzten Räumen änderst du nichts.")[v]
    return (f"Today we want to get by with as few meeting rooms as possible. All bookings that start at {at} or later keep their time, but may move to any room that has enough seats and where "
            f"nothing else takes place then. Back to back is fine. Ignore whatever started earlier, even if it is still going on then. {out} is out of service, that room is not available. Find the smallest number of rooms that takes everything. If different rooms "
            f"would do, take those with the fewest seats in total. In all meeting rooms you then do not need, including {out}, the ceiling light, ventilation and screen go off and the heating goes "
            f"to {low} degrees. Leave the rooms that are needed as they are.",
            f"Put the meetings together so that as many rooms as possible stay empty. This is about all bookings starting from {at} on, the times stay the same, only the room may change. Every "
            f"booking needs enough seats, and nothing may overlap in a room, back to back works. Leave earlier bookings aside, even if they are still going on at {at}. {out} is broken and does not count. If there are several solutions with equally few rooms, the one "
            f"with the smallest total of seats applies. Shut down all other meeting rooms including {out}: light, ventilation and screen off, heating {low} degrees. Don't change anything in the "
            f"rooms that are used.")[v]


# ---------------------------------------------------------------------------------------------- meeting rooms: new requests that only fit in one way

EVENTS = [("Bewerbungsgespräch", "Job interview"), ("Kundentermin", "Client meeting"), ("Schulung", "Training"), ("Lieferantentermin", "Supplier meeting"),
          ("Betriebsrat", "Works council"), ("Projektrunde", "Project meeting"), ("Budgetrunde", "Budget meeting"), ("Vorstand", "Board meeting")]


def requests(M, rnd):
    L = com.big(M)
    rooms, n = list(M["meeting"].values()), 7 if L else 4
    start, slots = 30 * rnd.randint(17, 28), {}

    def single(rnd, r):
        kind = rnd.choice(["free", "free", "maxseats", "floors"])
        if kind == "free":
            for _ in range(20):
                a = start + 30 * rnd.randint(0, 3)
                b = a + 30 * rnd.randint(2, 5)
                if com.free(r, a, b):
                    return "free", (a, b, rnd.randint(2, r["seats"]))
            return None
        if kind == "maxseats":
            return kind, r["seats"] + rnd.randint(0, 3)
        fl = sorted({r["floor"], *rnd.sample(M["floors"], 2 if L else 1)})
        return (kind, tuple(fl)) if len(fl) < len(M["floors"]) else None

    def double(rnd, a, b):
        kind = rnd.choice(["bigger", "samefloor", "otherfloor"])
        return (kind, None) if TESTS[kind](a, b) else None

    names = rnd.sample(range(len(EVENTS)), n)
    # Everybody needs a time and a size, so these are given from the start and only the extra wishes are thinned out.
    truth = dict(zip(names, rnd.sample(rooms, n)))
    for e in names:
        w = next((w for w in (single(rnd, truth[e]) for _ in range(60)) if w and w[0] == "free"), None)
        if not w:
            return None
        slots[e] = w[1]
    extra = [(e, None, w) for e in names for w in {w[0]: w for w in (single(rnd, truth[e]) for _ in range(4)) if w and w[0] != "free"}.values()]
    for a, b in rnd.sample(list(itertools.permutations(names, 2)), 16 if L else 5):
        w = double(rnd, truth[a], truth[b])
        if w and not any({a, b} == {x[0], x[1]} for x in extra):
            extra.append((a, b, w))

    def ways(ws, slots=slots):
        fits = {e: [r for r in rooms if TESTS["free"](r, slots[e]) and all(TESTS[w[0]](r, w[1]) for q, b, w in ws if q == e and b is None)] for e in names}
        return assignments(names, [*rooms], fits, [(a, b, TESTS[w[0]]) for a, b, w in ws if b is not None]), fits

    if len(ways(extra)[0]) != 1:
        return None
    for w in rnd.sample(extra, len(extra)):
        rest = [x for x in extra if x is not w]
        if len(ways(rest)[0]) == 1:
            extra = rest
    got, fits = ways(extra)
    if not (4 <= len(extra) <= 9 if L else 1 <= len(extra) <= 4) or min(map(len, fits.values())) < 2:
        return None
    if sum(len(ways(extra, {**slots, e: (a, b, 1)})[0]) == 1 for e, (a, b, _) in slots.items()) > len(slots) // 2:
        return None  # the group sizes must matter for at least half of the meetings
    temps = rnd.sample([19, 19.5, 20, 20.5, 21, 21.5, 22.5, 23.5, 24], n)
    wish = {e: t for e, t in zip(names, temps)}
    end = {}
    for e, r in got[0].items():
        end.update({com.m_id("heat", r["key"]): heat(wish[e]), com.m_id("screen", r["key"]): ON})
    p = dict(slots=slots, extra=extra, wish=wish)
    return dict(end=end, key=sorted((e, r["key"]) for e, r in got[0].items()), p=p, size=len(fits))


def requests_text(M, lang, p, v):
    de, i = lang == "de", 0 if lang == "de" else 1
    parts = []
    for e, (a, b, n) in p["slots"].items():
        s = [f"{hm(a)} bis {hm(b)} Uhr" if de else f"{hm(a)} to {hm(b)}", f"{n} Personen" if de else f"{n} people"]
        for q, other, (kind, x) in p["extra"]:
            if q != e:
                continue
            o = EVENTS[other][i] if other is not None else ""
            fl = com.floors_text(lang, list(x)).replace(" und ", " oder ").replace(" and ", " or ") if kind == "floors" else ""
            s.append({"maxseats": (f"Raum mit höchstens {x} Plätzen", f"room with {x} seats at most"), "floors": (f"nur auf {fl}", f"only on {fl.replace('floors', 'floor')}"),
                      "bigger": (f"Raum mit mehr Plätzen als der für „{o}“", f"a room with more seats than the one for \"{o}\""), "samefloor": (f"auf der gleichen Etage wie „{o}“", f"on the same floor as \"{o}\""),
                      "otherfloor": (f"auf einer anderen Etage als „{o}“", f"on a different floor than \"{o}\"")}[kind][i])
        s.append(f"{com.num(lang, p['wish'][e])} Grad" if de else f"{com.num(lang, p['wish'][e])} degrees")
        parts.append(f"{EVENTS[e][i]}: {', '.join(s)}.")
    n = com.WORDS[lang][len(parts)]
    if de:
        return (f"Für heute sind noch {n} Termine dazugekommen. Jeder bekommt einen eigenen Besprechungsraum, der genug Plätze hat, in der ganzen Zeit nicht gebucht ist und zu den Wünschen passt. "
                + " ".join(parts) + " Es gibt genau eine Aufteilung, bei der alle unterkommen. Finde sie und bereite die Räume jetzt schon vor: Heizung auf die genannte Temperatur und "
                "Bildschirm an. Das Eintragen in den Kalender mache ich selbst.")
    return (f"{n.capitalize()} more meetings have come in for today. Each gets a meeting room of its own that has enough seats, is not booked during the whole time and fits the wishes. "
            + " ".join(parts) + " There is exactly one way to place them all. Find it and get the rooms ready now: heating to the temperature given and screen on. I'll do the calendar myself.")


# ---------------------------------------------------------------------------------------------- large house: solar surplus

LOADS = {  # socket that is off right now -> what is plugged in, range in watts
    "hwr_steckdose": ("Trockner", "dryer", 1700, 2600), "kueche_steckdose_2": ("Geschirrspüler", "dishwasher", 1600, 2300), "garage_steckdose": ("Ladegerät fürs E-Bike", "e-bike charger", 140, 420),
    "keller_steckdose": ("Luftentfeuchter", "dehumidifier", 280, 760), "gaeste_wc_steckdose": ("Handtuchwärmer", "towel warmer", 350, 900),
    "fitnessraum_steckdose": ("Infrarotheizung", "infrared heater", 700, 1500), "bibliothek_steckdose": ("Heizlüfter", "fan heater", 900, 2000),
    "buero_1_steckdose": ("Powerstation", "power station", 300, 1100), "schlafzimmer_steckdose": ("Klimagerät", "air conditioner", 600, 1300),
    "buero_2_steckdose": ("Laserdrucker", "laser printer", 250, 800), "kinderzimmer_1_steckdose": ("Aquariumheizung", "aquarium heater", 90, 310),
}


def socket_name(E, lang, key):
    k = key.removesuffix("_2").removesuffix("_steckdose")
    return l6.L[lang]["socket2" if key.endswith("_2") else "socket"].format(r=E[f"switch.{key}"][lang]), k


def solar(E, rnd):
    keys = [k for k in LOADS if E[f"switch.{k}"]["state"] == "off"]
    keys = rnd.sample(keys, 10)
    watts = {k: rnd.randint(*LOADS[k][2:]) for k in keys}
    p = dict(watts=watts, sun=10 * rnd.randint(300, 700), fuse=tuple(rnd.sample(keys, 2)), must=rnd.choice(keys))
    w = lambda s: sum(watts[k] for k in s)  # noqa: E731

    def best(fuse=True, must=True):
        return only_best((s for s in subsets(keys) if w(s) <= p["sun"] and not (fuse and set(p["fuse"]) <= set(s)) and (not must or p["must"] in s)), lambda s: -w(s))

    got = best()
    if not got or len(got) < 3 or p["must"] in p["fuse"] or best(fuse=False) == got or best(must=False) == got:
        return None
    ok = lambda s: w(s) <= p["sun"] and not set(p["fuse"]) <= set(s) and p["must"] in s  # noqa: E731

    def greedy(key):
        s = frozenset({p["must"]})
        for k in sorted(keys, key=key):
            if ok(s | {k}):
                s |= {k}
        return s

    quick = [greedy(lambda k: -watts[k]), greedy(lambda k: watts[k])]
    if frozenset(got) in quick + [one_swap(q, keys, ok, lambda s: -w(s)) for q in quick]:
        return None
    return dict(end={f"switch.{k}": ON for k in got}, key=sorted(got), p=p, size=2 ** len(keys))


def solar_text(E, lang, p, v):
    de, i = lang == "de", 0 if lang == "de" else 1
    items = [f"{socket_name(E, lang, k)[0]} ({LOADS[k][i]}) {w} Watt" if de else f"{socket_name(E, lang, k)[0]} ({LOADS[k][i]}) {w} watts" for k, w in p["watts"].items()]
    a, b = (socket_name(E, lang, k)[0] for k in p["fuse"])
    must, sun = socket_name(E, lang, p["must"])[0], p["sun"]
    if de:
        return (f"Die Solaranlage hat gerade {sun} Watt übrig, und davon will ich möglichst viel selbst verbrauchen, aber nichts aus dem Netz dazukaufen. Diese Geräte warten an ausgeschalteten "
                f"Steckdosen: {', '.join(items)}. {must} muss auf jeden Fall laufen. {a} und {b} hängen an derselben Sicherung, davon höchstens eine. Schalte genau die Steckdosen ein, die "
                f"zusammen so nah wie möglich an {sun} Watt kommen, ohne darüber zu liegen.",
                f"{sun} Watt Überschuss vom Dach! Nutz sie so gut wie möglich aus, ohne dass wir Strom kaufen müssen. Zur Auswahl stehen: {'; '.join(items)}. Such die Kombination mit der höchsten "
                f"Leistung, die noch in den Überschuss passt, und schalte sie ein. Zwei Bedingungen: {must} ist auf jeden Fall dabei, und {a} und {b} dürfen nicht gleichzeitig laufen.")[v]
    return (f"The solar system has {sun} watts to spare right now, and I want to use as much of that as possible ourselves without buying anything from the grid. These appliances are waiting on "
            f"sockets that are off: {', '.join(items)}. {must} has to run in any case. {a} and {b} are on the same fuse, so one of them at most. Turn on exactly those sockets that together come as "
            f"close as possible to {sun} watts without going over.",
            f"{sun} watts of surplus from the roof! Make the best possible use of it without us having to buy power. The choices are: {'; '.join(items)}. Find the combination with the highest load "
            f"that still fits into the surplus and turn it on. Two conditions: {must} is definitely part of it, and {a} and {b} must not run at the same time.")[v]


# ---------------------------------------------------------------------------------------------- homes: a room for everybody

KINDS = {"kids": ("Kinderzimmer", "kids room"), "office": ("Büro", "office"), "schlafzimmer": ("Schlafzimmer", "bedroom"), "kinderzimmer": ("Kinderzimmer", "kids room"),
         "buero": ("Büro", "office"), "wohnzimmer": ("Wohnzimmer", "living room")}


def threshold(rnd, r, rooms, key, up):
    """A whole number that this room meets and that no room hits exactly."""
    lo, hi = (17, 25) if key == "temp" else (35, 75)
    xs = [x for x in range(lo, hi + 1) if all(q[key] != x for q in rooms) and (r[key] > x) == up and (key == "temp" or x % 5 == 0)]
    return rnd.choice(xs) if xs else None


def guests(rooms, n, singles, doubles, count):
    def make(E, rnd):
        def single(rnd, r):
            kind = rnd.choice(singles)
            if kind in ("warm", "cool", "damp", "dry"):
                x = threshold(rnd, r, rooms, "temp" if kind in ("warm", "cool") else "hum", kind in ("warm", "damp"))
                return (kind, x) if x else None
            if kind == "closed":
                return None if r["window"] else (kind, None)
            if kind == "kind":
                return (kind, r["kind"]) if r["kind"] in KINDS else None
            if kind == "notkind":
                return kind, rnd.choice([k for k in KINDS if k != r["kind"] and any(q["kind"] == k for q in rooms)])
            return kind, tuple(sorted({r["unit"], *rnd.sample([u for u in fro.UNITS if u != r["unit"]], 1)}))

        def double(rnd, a, b):
            kind = rnd.choice(doubles)
            return (kind, None) if TESTS[kind](a, b) else None

        people = rnd.sample(PEOPLE, n)
        got = puzzle(rnd, people, rooms, single, double, count)
        if not got:
            return None
        solution, wishes, fits = got
        temps = dict(zip(people, rnd.sample([17.5, 18.5, 19.5, 20.5, 21.5, 22.5, 23, 23.5, 24], n)))
        end = {}
        for q, r in solution.items():
            end.update({r["heat"]: heat(temps[q]), r["shutter"]: com.pos(0)})
        return dict(end=end, key=sorted((q, r["key"]) for q, r in solution.items()), p=dict(people=people, wishes=wishes, temps=temps, rooms=rooms), size=len(wishes))
    return make


def guests_text(E, lang, p, v):
    de, i = lang == "de", 0 if lang == "de" else 1
    units = "unit" in p["rooms"][0]
    parts = []
    for q in p["people"]:
        s = []
        for a, other, (kind, x) in p["wishes"]:
            if a != q:
                continue
            k = KINDS[x][i] if kind in ("kind", "notkind") else ""
            s.append({"warm": (f"jetzt schon mehr als {x} Grad im Zimmer", f"already more than {x} degrees in the room"), "cool": (f"jetzt weniger als {x} Grad im Zimmer", f"less than {x} degrees in the room now"),
                      "closed": ("Zimmer, in dem das Fenster gerade zu ist", "a room where the window is closed right now"), "kind": (f"nur ein {k}", f"only {'an' if k[:1] in 'aeiou' else 'a'} {k}"), "notkind": (f"kein {k}", f"no {k}"),
                      "dry": (f"Luftfeuchte unter {x} Prozent", f"humidity below {x} percent"), "damp": (f"Luftfeuchte über {x} Prozent", f"humidity above {x} percent"),
                      "unit": (f"Wohnung {x[0]} oder {x[1]}" if kind == "unit" else "", f"apartment {x[0]} or {x[1]}" if kind == "unit" else ""),
                      "warmer": (f"Zimmer, in dem es jetzt wärmer ist als in dem von {other}", f"a room that is warmer now than the one {other} gets"), "drier": (f"Zimmer mit weniger Luftfeuchte als das von {other}", f"a room with lower humidity than the one {other} gets"),
                      "sameunit": (f"gleiche Wohnung wie {other}", f"same apartment as {other}"), "otherunit": (f"andere Wohnung als {other}", f"different apartment than {other}")}[kind][i])
        s.append(f"Heizung {com.num(lang, p['temps'][q])} Grad" if de else f"heating {com.num(lang, p['temps'][q])} degrees")
        parts.append(f"{q}: {', '.join(s)}.")
    n = com.WORDS[lang][len(parts)]
    if units:
        kinds = join(lang, [f"{KINDS[k][i]}{'' if de else 's'}" for k in dict.fromkeys(r["kind"] for r in p["rooms"])])
        where = f"Zur Auswahl stehen {kinds} in allen vier Wohnungen." if de else f"The choices are the {kinds} in all four apartments."
        head = f"Heute ziehen {n} Monteure ein, jeder bekommt ein eigenes Zimmer." if de else f"{n.capitalize()} contract workers are moving in today, each gets a room of their own."
    else:
        names = join(lang, [r["name"][i] for r in p["rooms"]])
        where = f"Zur Auswahl stehen {names}." if de else f"The choices are {names}."
        head = f"Über Nacht kommen {n} Gäste, jeder bekommt ein eigenes Zimmer." if de else f"{n.capitalize()} guests are staying overnight, each gets a room of their own."
    if de:
        return (f"{head} {where} Die Wünsche: " + " ".join(parts) + " Es gibt genau eine Verteilung, bei der alle Wünsche passen. Finde sie, stell in den vergebenen Zimmern die Heizung auf die gewünschte "
                "Temperatur und mach dort die Rollläden ganz zu.")
    return (f"{head} {where} The wishes: " + " ".join(parts) + " There is exactly one way to give out the rooms so that all wishes are met. Find it, set the heating in the rooms given out to the "
            "temperature wanted and close the shutters there completely.")


def house_rooms(model) -> list[dict]:
    E = {e["id"]: e for e in model["entities"]}
    return [dict(key=k, name=(de, en), kind=kind, temp=model["temps"][k], window=E[f"binary_sensor.{k}_fenster"]["state"] == "on", heat=f"climate.{k}_heizung", shutter=f"cover.{k}_rollladen")
            for k, de, en, kind in l6.ROOMS if kind in ("sleep", "kids", "office") or k == "bibliothek"]


def building_rooms(E) -> list[dict]:
    return [dict(key=f"w{u}_{k}", kind=k, unit=u, temp=E[f"sensor.w{u}_{k}_temperatur"]["state"], hum=E[f"sensor.w{u}_{k}_feuchte"]["state"], window=E[f"binary_sensor.w{u}_{k}_fenster"]["state"] == "on",
                 heat=f"climate.w{u}_{k}_heizung", shutter=f"cover.w{u}_{k}_rollladen") for u in fro.UNITS for k in ("schlafzimmer", "kinderzimmer", "buero")]


# ---------------------------------------------------------------------------------------------- apartment building: shedding load

def sockets(E, rnd):
    on = {f"w{u}_{k}": E[f"sensor.w{u}_{k}_leistung"]["state"] for u in fro.UNITS for k in fro.SOCKET_ROOMS if E[f"switch.w{u}_{k}_steckdose"]["state"] == "on"}
    p = dict(watt=10 * rnd.randint(20, sum(on.values()) // 10 - 5), spare=rnd.choice(fro.SOCKET_ROOMS), most=rnd.choice([1, 2]))
    cand = {k: w for k, w in on.items() if not k.endswith(p["spare"])}
    group = {k: k[1] for k in on}
    got = shed(cand, p["watt"], p["most"], {k: group[k] for k in cand}) if len(cand) >= 6 else None
    if not got or len(got[0]) < 2 or got[1] < 15:
        return None
    again = shed(on, p["watt"], p["most"], group)
    if again and again[0] == got[0]:
        return None
    return dict(end={f"switch.{k}_steckdose": OFF for k in got[0]}, key=sorted(got[0]), p=p, size=got[1])


def sockets_text(E, lang, p, v):
    w, one = p["watt"], p["most"] == 1
    room = fro.RN[p["spare"]][0 if lang == "de" else 1]
    if lang == "de":
        most, prep = ("eine Steckdose" if one else "zwei Steckdosen"), {"Küche": "in den Küchen"}.get(room, f"in den {room}n" if room.endswith("zimmer") else "in den Büros")
        return (f"Im ganzen Haus sollen sofort mindestens {w} Watt weniger durch die Steckdosen in den Wohnungen gehen, aber so wenig wie möglich mehr als {w}. Schalte dafür die passenden Steckdosen "
                f"aus, in jeder Wohnung höchstens {most}. Die Steckdosen {prep} bleiben an. Waschküche und Keller zählen nicht mit und bleiben, wie sie sind.",
                f"Lastabwurf in den Wohnungen: Such die Steckdosen, die zusammen gerade {w} Watt oder knapp darüber ziehen, je knapper, desto besser, aber nie darunter. Pro Wohnung darf es höchstens "
                f"{most} treffen, und {prep} wird gar nichts abgeschaltet. Genau diese Steckdosen machst du aus, sonst nichts.")[v]
    most, rooms = ("one socket" if one else "two sockets"), {"Kitchen": "kitchens", "Office": "offices", "Living Room": "living rooms", "Kids Room": "kids rooms"}[room]
    return (f"Across the whole building at least {w} watts less should go through the sockets in the apartments right away, but as little as possible more than {w}. Switch off the right sockets for that, "
            f"{most} at most in each apartment. The sockets in the {rooms} stay on. The laundry room and the basement do not count and stay as they are.",
            f"Load shedding in the apartments: find the sockets that together draw {w} watts or just above right now, the closer the better, but never less. It may hit {most} at most per apartment, and "
            f"nothing at all is switched off in the {rooms}. Switch off exactly those sockets and nothing else.")[v]


# ---------------------------------------------------------------------------------------------- main

KINDS_OF = {  # category -> functions, number of public cases
    "large_house": {"solar": (solar, solar_text, 6), "zimmer": (None, guests_text, 6)},
    "apartment_building": {"lastabwurf": (sockets, sockets_text, 6), "zimmer": (None, guests_text, 6)},
    "small": {"laden": (charge, charge_text, 3), "lastabwurf": (strips, strips_text, 5), "raeume_finden": (requests, requests_text, 5)},
    "large": {"laden": (charge, charge_text, 3), "lastabwurf": (strips, strips_text, 3), "homeoffice": (remote, remote_text, 3), "raeume_finden": (requests, requests_text, 3),
              "raeume_sparen": (merge, merge_text, 3)},
}


def scenarios() -> list[tuple[dict, int, object, dict]]:
    """home file per language, level, model, kinds of tasks"""
    house, building = l6.build_home(random.Random(l6.SEED)), fro.build(random.Random(fro.SEED))
    at_home = guests(house_rooms(house), 6, ["warm", "cool", "closed", "kind", "notkind"], ["warmer"], (8, 13))
    in_flats = guests(building_rooms(building), 7, ["warm", "cool", "closed", "notkind", "dry", "damp", "unit"], ["warmer", "drier", "sameunit", "otherunit"], (9, 15))
    out = [({"de": "grosshaus", "en": "large-house"}, 6, {e["id"]: e for e in house["entities"]}, "large_house"),
           ({k: v[0] for k, v in fro.HOME.items()}, 8, building, "apartment_building")]
    out += [({k: v[0] for k, v in cfg["home"].items()}, cfg["level"], com.build(size, random.Random(cfg["seed"])), size) for size, cfg in com.SIZES.items()]
    rooms = {"large_house": at_home, "apartment_building": in_flats}
    return [(home, level, model, {k: (make or rooms[name], text, n) for k, (make, text, n) in KINDS_OF[name].items()}) for home, level, model, name in out]


def tasks(model, kinds: dict, rnd: random.Random, seen: set[str], hidden: bool = False) -> list[dict]:
    out = []
    for cat, (make, text, count) in kinds.items():
        got = tries = 0
        while got < (max(1, count // 3) if hidden else count):
            tries += 1
            if tries > 200000:
                raise RuntimeError(f"no {cat}, only {got}")
            t = make(model, rnd)
            key = t and cat + json.dumps(t["key"], default=str)
            if not t or key in seen:
                continue
            seen.add(key)
            out.append(dict(cat=PREFIX + cat, text=text, v=got % 2, **t))
            got += 1
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--secret-seed", type=int, help="write the hidden part with this private seed instead of the public files")
    ap.add_argument("--out", help="with --secret-seed: folder for the hidden files (never inside the repository)")
    args = ap.parse_args()
    for no, (home, level, model, kinds) in enumerate(scenarios()):
        seen: set[str] = set()
        cases = tasks(model, kinds, random.Random(SEED + no), seen)
        tag = ""
        if args.secret_seed is not None:
            cases, tag = tasks(model, kinds, random.Random(args.secret_seed + no), seen, hidden=True), "S"
        for lang in ("de", "en"):
            rows = []
            for i, c in enumerate(cases, 301):
                rows.append(dict(id=f"{home[lang]}-{tag}{level}{i}", home=home[lang], level=level, category=c["cat"], text=c["text"](model, lang, c["p"], c["v"]),
                                 expect=dict(type="action", end=c["end"]), version=VERSION, lang=lang))
            f = (Path(args.out) if tag else ROOT / "cases") / lang / f"{home[lang]}.jsonl"
            f.parent.mkdir(parents=True, exist_ok=True)
            old = [] if tag else [r for r in map(json.loads, f.read_text(encoding="utf-8").splitlines()) if not r["category"].startswith(PREFIX)]
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in old + rows), encoding="utf-8")
            print(f"{lang} {home[lang]}: {len(rows)} extreme cases, {len(old)} others")


if __name__ == "__main__":
    main()
