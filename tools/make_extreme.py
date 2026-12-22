"""Generates the extreme tasks of HomeCommand Bench 2.1 for the four large scenarios, in German and English.

Each task is a plan for a whole building: a power shortage in the office, workers moving into the apartment building,
guests in the large house. It has five steps, and every step needs the result of an earlier one. Some steps ask for the
best combination or the only distribution that works, others for a rule that has to be applied to every room. One wrong
step or one forgotten room makes the whole plan wrong, as it would in a real building.

Every plan has exactly one right result, found here by checking all combinations. A plan is only kept if
  - the shortcuts for the combinations (largest first, smallest first, swapping one item) lead to a different result,
  - every step would come out differently if an earlier step were ignored, and
  - every wish in a distribution is needed, and nobody has only one possible room.
Details: docs/METHODOLOGY.md.

Uses the test homes of the other generators without changing them and adds its cases to their files, so run it last:
    python3 tools/make_extreme.py
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import make_commercial as com
import make_frontier as fro
import make_level6 as l6

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261224
VERSION = "2.1"
PREFIX = "extrem_"  # category names of this file
PER_HOME, HIDDEN_PER_HOME = 6, 3
ON, OFF = com.ON, com.OFF
heat, t2, hm, join, num = com.heat, com.t2, com.hm, com.join, com.num
PEOPLE = ["Tom", "Lea", "Ben", "Mia", "Jan", "Eva", "Max", "Ida", "Kim", "Pia"]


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


def best_load(items: dict, limit: float, ok=lambda s, part=False: True, quick: bool = True) -> frozenset | None:
    """items: id -> load in whole numbers. The selection that comes closest to the limit without going over; None if two
    are equally good or (quick) if a shortcut finds it too."""
    load = lambda s: sum(items[i] for i in s)  # noqa: E731
    fine = lambda s: load(s) <= limit and ok(s)  # noqa: E731
    best = only_best((s for s in subsets(list(items)) if fine(s)), lambda s: -load(s))
    if best is None:
        return None
    if quick:
        for up in (False, True):
            got: frozenset = frozenset()
            for i in sorted(items, key=items.get, reverse=not up):
                if load(got | {i}) <= limit and ok(got | {i}, True):
                    got |= {i}
            if frozenset(best) in (got, one_swap(got, list(items), fine, lambda s: -load(s)) if fine(got) else None):
                return None
    return frozenset(best)


# ---------------------------------------------------------------------------------------------- office buildings: power shortage

EVENTS = [("Bewerbungsgespräch", "Job interview"), ("Kundentermin", "Client meeting"), ("Schulung", "Training"), ("Lieferantentermin", "Supplier meeting"),
          ("Betriebsrat", "Works council"), ("Projektrunde", "Project meeting"), ("Budgetrunde", "Budget meeting"), ("Vorstand", "Board meeting")]
MEMO: dict = {}


def memo(key, make):
    if key not in MEMO:
        MEMO[key] = make()
    return MEMO[key]


def who_leaves(M, p) -> frozenset | None:
    """Step 1: the teams that free enough power, as little as possible more, with a limit on the people who have to leave"""
    sums = {t: (sum(o["load"] for o in com.offices(M) if o["team"] == t), sum(o["people"] for o in com.offices(M) if o["team"] == t)) for t in M["teams"]}
    w, n = (lambda s: sum(sums[t][0] for t in s)), (lambda s: sum(sums[t][1] for t in s))

    def best(teams, most):
        return only_best((s for s in subsets(teams) if w(s) >= p["watt"] and n(s) <= most), w)

    rest = [t for t in M["teams"] if t != p["stay"]]
    got = best(rest, p["most"])
    if not got or got in (best(M["teams"], p["most"]), best(rest, 999)):
        return None
    for up in (False, True):  # largest first, smallest first
        s: tuple = ()
        for t in sorted(rest, key=lambda t: sums[t][0], reverse=not up):
            if w(s) < p["watt"] and n(s + (t,)) <= p["most"]:
                s += (t,)
        if com.big(M) and set(s) == set(got):
            return None
    return frozenset(got)


def without(M, gone) -> list[dict]:
    """Meeting rooms after the bookings of these teams have been cancelled"""
    return [{**m, "bookings": [b for b in m["bookings"] if b[2] not in gone]} for m in M["meeting"].values()]


def fewest(M, gone, out) -> list[str] | None:
    """Step 2, office building: smallest set of rooms for all bookings left; with the same number, the one with the fewest seats"""
    def search():
        rooms = [m for m in M["meeting"].values() if m["key"] != out]
        todo = [b for m in without(M, gone) for b in m["bookings"]]
        sizes = ([s for s in itertools.combinations(rooms, n) if fits_in(todo, list(s))] for n in range(1, len(rooms) + 1))
        got = only_best(next((ok for ok in sizes if ok), []), lambda s: sum(m["seats"] for m in s))
        return got and sorted(m["key"] for m in got)
    return memo((M["size"], gone, out), search)


def new_meetings(M, gone, rnd) -> dict | None:
    """Step 2, small business: new meetings that fit into the freed rooms in only one way"""
    rooms, n, start = without(M, gone), 4, 30 * rnd.randint(17, 28)
    names = rnd.sample(range(len(EVENTS)), n)
    truth, slots = dict(zip(names, rnd.sample(rooms, n))), {}
    for e in names:
        for _ in range(40):
            a = start + 30 * rnd.randint(0, 3)
            b = a + 30 * rnd.randint(2, 5)
            if com.free(truth[e], a, b):
                slots[e] = (a, b, rnd.randint(2, truth[e]["seats"]))
                break
        else:
            return None
    extra = []
    for a, b in rnd.sample(list(itertools.permutations(names, 2)), 5):
        kind = rnd.choice(["bigger", "samefloor", "otherfloor"])
        if TESTS[kind](truth[a], truth[b]) and not any({a, b} == {x[0], x[1]} for x in extra):
            extra.append((a, b, (kind, None)))

    def ways(ws, rooms=rooms):
        fits = {e: [r for r in rooms if TESTS["free"](r, slots[e])] for e in names}
        return assignments(names, rooms, fits, [(a, b, TESTS[w[0]]) for a, b, w in ws]), fits

    if len(ways(extra)[0]) != 1:
        return None
    for w in rnd.sample(extra, len(extra)):
        rest = [x for x in extra if x is not w]
        if len(ways(rest)[0]) == 1:
            extra = rest
    got, fits = ways(extra)
    if not extra or min(map(len, fits.values())) < 2 or ways(extra, list(M["meeting"].values()))[0]:  # without the cancellations it must not work
        return None
    wish = dict(zip(names, rnd.sample([19, 19.5, 20, 20.5, 21, 21.5, 22.5, 23.5, 24], n)))
    return dict(slots=slots, extra=extra, wish=wish, rooms={e: r["key"] for e, r in got[0].items()})


def floors_step(M, p, gone) -> tuple[dict, list[int]]:
    """Step 3: count who is left on each floor, quiet floors save energy"""
    end, quiet = {}, []
    for f in M["floors"]:
        left = [o for o in com.offices(M, [f]) if o["team"] not in gone]
        if sum(o["people"] for o in left) < p["few"]:
            quiet.append(f)
            end[f"light.flur{f}_licht"] = OFF
        for o in left:
            if not o["people"]:
                end[com.o_id("light", o["no"])] = OFF
                if f in quiet:
                    end[com.o_id("heat", o["no"])] = heat(p["low"])
            elif f in quiet and o["set"] > p["cap"]:
                end[com.o_id("heat", o["no"])] = heat(p["cap"])
    return end, quiet


def cars_step(M, p, saved: int) -> dict | None:
    """Step 4: best use of the power for the cars, saved watts included. Calculated in watts."""
    cars = {c["no"]: round(c["kw"] * 1000) for c in M["chargers"].values() if c["car"]}
    fixed = {i for i in cars if M["chargers"][i]["car"] == "customer"}
    limit = p["kw"] * 1000 + saved - sum(cars[i] for i in fixed)
    free = {i: w for i, w in cars.items() if i not in fixed}
    if limit < 0:
        return None
    keep = memo((M["size"], "cars", limit), lambda: best_load(free, limit))
    if keep is None or len(free) - len(keep) < 2 or abs(limit - sum(free[i] for i in keep)) < 20:
        return None
    return {f"switch.ladepunkt{i}": OFF for i in free if i not in keep}


def strips_step(M, p, gone) -> tuple[dict, int] | None:
    """Step 5: the floor with the highest load left has to get below a limit, largest consumer in empty offices first"""
    load = {f: sum(o["load"] for o in com.offices(M, [f]) if o["team"] not in gone) for f in M["floors"]}
    top = sorted(load, key=load.get)
    f, total, end = top[-1], load[top[-1]], {}
    if total - load[top[-2]] < 15:
        return None
    for o in sorted((o for o in com.offices(M, [f]) if o["team"] not in gone and o["strip"] and not o["people"]), key=lambda o: -o["load"]):
        if abs(total - p["max"]) < 8:
            return None
        if total <= p["max"]:
            break
        total -= o["load"]
        end[com.o_id("strip", o["no"])] = OFF
    return (end, f) if end and total <= p["max"] - 8 else None


def shortage(M, rnd):
    L = com.big(M)
    p = dict(watt=50 * rnd.randint(14, 70 if L else 34), stay=rnd.choice(M["teams"]), most=rnd.randint(8, 30) if L else rnd.randint(1, 14), away=rnd.choice([14, 15]), few=rnd.randint(4, 10) if L else rnd.randint(2, 9), low=rnd.choice([16, 17]),
             cap=rnd.choice([19, 20, 21]), kw=rnd.randint(50, 118) if L else rnd.randint(14, 38), max=50 * rnd.randint(6, 26), out=rnd.choice(list(M["meeting"])) if L else None)
    gone = memo((M["size"], "gone", p["watt"], p["stay"], p["most"]), lambda: who_leaves(M, p))
    if not gone:
        return None
    saved = sum(o["load"] for o in com.offices(M) if o["team"] in gone)
    cars, strips = cars_step(M, p, saved), strips_step(M, p, gone)
    if not cars or not strips or cars == cars_step(M, p, 0) or strips == strips_step(M, p, frozenset()):
        return None
    floors, quiet = floors_step(M, p, gone)
    if not (2 <= len(quiet) <= 4 if L else 1 <= len(quiet) <= 2) or quiet == floors_step(M, p, frozenset())[1] or not any(w == heat(p["cap"]) for w in floors.values()):
        return None
    end = {}
    for o in com.offices(M):
        if o["team"] in gone:
            end.update({com.o_id("light", o["no"]): OFF, com.o_id("heat", o["no"]): heat(p["away"])})
            if o["strip"] is not None:
                end[com.o_id("strip", o["no"])] = OFF
    if L:
        used = fewest(M, gone, p["out"])
        if not used or used == fewest(M, frozenset(), p["out"]):
            return None
        for k in M["meeting"]:
            if k not in used:
                end.update({com.m_id("light", k): OFF, com.m_id("screen", k): OFF, com.m_id("heat", k): heat(p["away"])})
    else:
        p["new"] = next((x for x in (new_meetings(M, gone, rnd) for _ in range(300)) if x), None)
        if not p["new"]:
            return None
        used = p["new"]["rooms"]
        for e, k in used.items():
            end.update({com.m_id("heat", k): heat(p["new"]["wish"][e]), com.m_id("screen", k): ON})
    assert not set(end) & set(floors) and not set(end) & set(strips[0])
    end = {**end, **floors, **cars, **strips[0]}
    if len(com.changed(M, end)) > 85:  # long, but every system can still write the commands in one reply
        return None
    return dict(end=end, key=[sorted(gone), sorted(used), sorted(cars), quiet, sorted(strips[0])], p=p)


def shortage_text(M, lang, p):
    de, L, i = lang == "de", com.big(M), 0 if lang == "de" else 1
    stay, out = t2(lang, com.TN[p["stay"]]), (p["out"] or "").capitalize()
    if L:
        meet = (f"Alle heutigen Buchungen der gewählten Teams fallen aus. Die übrigen Buchungen von heute behalten ihre Uhrzeit, dürfen aber in jeden Raum mit genug Plätzen umziehen, solange sich dort "
                f"nichts überschneidet, direkt hintereinander geht. {out} ist gesperrt. Bring sie in so wenigen Besprechungsräumen wie möglich unter. Geht das mit verschiedenen Räumen, nimm die mit "
                f"zusammen den wenigsten Plätzen. In allen anderen Besprechungsräumen, auch in {out}: Deckenlicht aus, Bildschirm aus, Heizung {p['away']} Grad."
                if de else
                f"All of today's bookings of the chosen teams are cancelled. The other bookings of today keep their time, but may move to any room with enough seats as long as nothing overlaps there, back "
                f"to back is fine. {out} is closed. Fit them into as few meeting rooms as possible. If different rooms would do, take those with the fewest seats in total. In all other meeting rooms, "
                f"including {out}: ceiling light off, screen off, heating {p['away']} degrees.")
    else:
        x, parts = p["new"], []
        for e, (a, b, n) in x["slots"].items():
            s = [f"{hm(a)} bis {hm(b)} Uhr" if de else f"{hm(a)} to {hm(b)}", f"{n} Personen" if de else f"{n} people"]
            for q, other, (kind, _) in x["extra"]:
                if q == e:
                    o = EVENTS[other][i]
                    s.append({"bigger": (f"Raum mit mehr Plätzen als der für „{o}“", f"a room with more seats than the one for \"{o}\""),
                              "samefloor": (f"auf der gleichen Etage wie „{o}“", f"on the same floor as \"{o}\""),
                              "otherfloor": (f"auf einer anderen Etage als „{o}“", f"on a different floor than \"{o}\"")}[kind][i])
            s.append(f"{num(lang, x['wish'][e])} Grad" if de else f"{num(lang, x['wish'][e])} degrees")
            parts.append(f"{EVENTS[e][i]}: {', '.join(s)}.")
        n = com.WORDS[lang][len(parts)]
        meet = (f"Alle heutigen Buchungen der gewählten Teams fallen aus, die Räume sind dann frei. Dafür kommen {n} neue Termine dazu, jeder in einen eigenen Besprechungsraum, der genug Plätze hat und in "
                f"der ganzen Zeit frei ist. {' '.join(parts)} Es gibt genau eine Aufteilung, die passt. Stell in diesen Räumen jetzt schon die Heizung auf die genannte Temperatur und mach den Bildschirm "
                f"an." if de else
                f"All of today's bookings of the chosen teams are cancelled, so the rooms are free then. In return there are {n} new meetings, each in a meeting room of its own that has enough seats and is "
                f"free during the whole time. {' '.join(parts)} There is exactly one way that works. In these rooms, set the heating to the temperature given now and turn on the screen.")
    if de:
        return (f"Strom ist heute knapp, wir fahren den Notfallplan. Mach alle fünf Schritte jetzt, jeder baut auf den vorigen auf. Die Wochenendhinweise gelten heute nicht. "
                f"1) Homeoffice: Schick ganze Teams heim, deren Steckdosenleisten im ganzen Haus gerade zusammen mindestens {p['watt']} Watt ziehen, aber so wenig wie möglich mehr. Dabei dürfen "
                f"höchstens {p['most']} Personen gehen müssen, gezählt nach den Personen in den Büros. Das Team {stay} bleibt. In allen Büros der gewählten Teams: Steckdosenleiste und Deckenlicht aus, Heizung {p['away']} Grad. "
                f"2) Besprechungen: {meet} "
                f"3) Etagen: Zähl für jede Etage, wie viele Personen in den Büros der Teams sitzen, die bleiben. Besprechungsräume zählen nicht mit. Bei weniger als {p['few']} Personen geht auf der Etage das "
                f"Flurlicht aus, in den leeren Büros der bleibenden Teams kommt die Heizung auf {p['low']} Grad, und in deren besetzten Büros senkst du Heizungen, die über {p['cap']} Grad eingestellt sind, auf "
                f"{p['cap']} Grad. Außerdem geht auf allen Etagen in den leeren Büros der bleibenden Teams das Deckenlicht aus. "
                f"4) Autos: Die Ladepunkte dürfen zusammen {p['kw']} Kilowatt ziehen und dazu genau das, was in Schritt 1 an den Steckdosenleisten wegfällt. Kundenfahrzeuge laden immer weiter und zählen mit. Von "
                f"den übrigen Autos laden genau die weiter, mit denen die Summe so nah wie möglich an diese Grenze kommt, ohne darüber zu gehen. Die anderen Ladepunkte mit Auto schaltest du ab. "
                f"5) Steckdosen: Nimm die Etage, auf der die Steckdosenleisten der bleibenden Teams zusammen am meisten ziehen. Schalte dort Leisten in leeren Büros der bleibenden Teams ab, die mit der "
                f"höchsten Leistung zuerst, bis die Etage bei höchstens {p['max']} Watt ist, und keine mehr als nötig.")
    return (f"Power is short today, we are running the emergency plan. Do all five steps now, each builds on the ones before. The weekend notes do not apply today. "
            f"1) Home office: send whole teams home whose power strips in the whole building currently draw at least {p['watt']} watts together, but as little as possible more. No more than {p['most']} "
            f"people may have to leave, counting the people in the offices. The {stay} team stays. In all offices of the chosen teams: power strip and ceiling light off, heating {p['away']} degrees. "
            f"2) Meetings: {meet} "
            f"3) Floors: count for every floor how many people are in the offices of the teams that stay. Meeting rooms do not count. With fewer than {p['few']} people, the hallway light on that floor goes off, "
            f"in the empty offices of the teams that stay the heating goes to {p['low']} degrees, and in their occupied offices you turn heating that is set above {p['cap']} degrees down to {p['cap']} "
            f"degrees. In addition, on all floors the ceiling light goes off in the empty offices of the teams that stay. "
            f"4) Cars: the charging points may draw {p['kw']} kilowatts together, plus exactly what the power strips save in step 1. Customer cars always keep charging and count towards it. Of the other cars, "
            f"exactly those keep charging that bring the sum as close as possible to this limit without going over. Switch off the other charging points that have a car. "
            f"5) Power strips: take the floor where the power strips of the teams that stay draw the most in total. Switch off strips in empty offices of the teams that stay there, the one with the highest load "
            f"first, until the floor is at {p['max']} watts at most, and no more of them than necessary.")


# ---------------------------------------------------------------------------------------------- homes: a room for everybody

KINDS = {"kids": ("Kinderzimmer", "kids room"), "office": ("Büro", "office"), "schlafzimmer": ("Schlafzimmer", "bedroom"), "kinderzimmer": ("Kinderzimmer", "kids room"),
         "buero": ("Büro", "office"), "wohnzimmer": ("Wohnzimmer", "living room")}


def threshold(rnd, r, rooms, key, up):
    """A whole number that this room meets and that no room hits exactly."""
    lo, hi = (17, 25) if key == "temp" else (35, 75)
    xs = [x for x in range(lo, hi + 1) if all(q[key] != x for q in rooms) and (r[key] > x) == up and (key == "temp" or x % 5 == 0)]
    return rnd.choice(xs) if xs else None




def wishes_single(kinds: list[str], rooms: list[dict]):
    def single(rnd, r):
        kind = rnd.choice(kinds)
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
    return single


def wishes_double(kinds: list[str]):
    def double(rnd, a, b):
        kind = rnd.choice(kinds)
        return (kind, None) if TESTS[kind](a, b) else None
    return double


def give_rooms(rnd, rooms, n, singles, doubles, count) -> dict | None:
    """Step 1 in both homes: a room for everybody, with a temperature of their own"""
    people = rnd.sample(PEOPLE, n)
    got = puzzle(rnd, people, rooms, wishes_single(singles, rooms), wishes_double(doubles), count)
    if not got:
        return None
    temps = dict(zip(people, rnd.sample([17.5, 18, 18.5, 19, 19.5, 20, 20.5, 21, 21.5, 22, 22.5, 23, 23.5, 24], n)))
    return dict(people=people, wishes=got[1], temps=temps, rooms={q: got[0][q] for q in people})


def wishes_text(lang, g) -> str:
    de, i, parts = lang == "de", 0 if lang == "de" else 1, []
    for q in g["people"]:
        s = []
        for a, other, (kind, x) in g["wishes"]:
            if a != q:
                continue
            k = KINDS[x][i] if kind in ("kind", "notkind") else ""
            s.append({"warm": (f"jetzt schon mehr als {x} Grad im Zimmer", f"already more than {x} degrees in the room"), "cool": (f"jetzt weniger als {x} Grad im Zimmer", f"less than {x} degrees in the room now"),
                      "closed": ("Zimmer, in dem das Fenster gerade zu ist", "a room where the window is closed right now"), "kind": (f"nur ein {k}", f"only {'an' if k[:1] in 'aeiou' else 'a'} {k}"), "notkind": (f"kein {k}", f"no {k}"),
                      "dry": (f"Luftfeuchte unter {x} Prozent", f"humidity below {x} percent"), "damp": (f"Luftfeuchte über {x} Prozent", f"humidity above {x} percent"),
                      "unit": (f"Wohnung {x[0]} oder {x[1]}" if kind == "unit" else "", f"apartment {x[0]} or {x[1]}" if kind == "unit" else ""),
                      "warmer": (f"Zimmer, in dem es jetzt wärmer ist als in dem von {other}", f"a room that is warmer now than the one {other} gets"), "drier": (f"Zimmer mit weniger Luftfeuchte als das von {other}", f"a room with lower humidity than the one {other} gets"),
                      "sameunit": (f"gleiche Wohnung wie {other}", f"same apartment as {other}"), "otherunit": (f"andere Wohnung als {other}", f"different apartment than {other}")}[kind][i])
        s.append(f"Heizung {num(lang, g['temps'][q])} Grad" if de else f"heating {num(lang, g['temps'][q])} degrees")
        parts.append(f"{q}: {', '.join(s)}.")
    return " ".join(parts)


# ---------------------------------------------------------------------------------------------- large house: guests and solar power

LOADS = {  # socket that is off right now -> what is plugged in, range in watts
    "hwr_steckdose": ("Trockner", "dryer", 1700, 2600), "kueche_steckdose_2": ("Geschirrspüler", "dishwasher", 1600, 2300), "garage_steckdose": ("Ladegerät fürs E-Bike", "e-bike charger", 140, 420),
    "keller_steckdose": ("Luftentfeuchter", "dehumidifier", 280, 760), "gaeste_wc_steckdose": ("Handtuchwärmer", "towel warmer", 350, 900), "flur_eg_steckdose": ("Schuhtrockner", "shoe dryer", 120, 480),
    "fitnessraum_steckdose": ("Infrarotheizung", "infrared heater", 700, 1500), "bibliothek_steckdose": ("Heizlüfter", "fan heater", 900, 2000),
    "buero_1_steckdose": ("Powerstation", "power station", 300, 1100), "schlafzimmer_steckdose": ("Klimagerät", "air conditioner", 600, 1300),
    "buero_2_steckdose": ("Laserdrucker", "laser printer", 250, 800), "buero_3_steckdose_2": ("3D-Drucker", "3D printer", 150, 450),
    "kinderzimmer_1_steckdose": ("Aquariumheizung", "aquarium heater", 90, 310), "kinderzimmer_3_steckdose": ("Luftreiniger", "air purifier", 60, 260),
}


def socket_name(E, lang, key) -> str:
    return l6.L[lang]["socket2" if key.endswith("_2") else "socket"].format(r=E[f"switch.{key}"][lang])


def house_rooms(model) -> list[dict]:
    E = {e["id"]: e for e in model["entities"]}
    return [dict(key=k, name=(de, en), kind=kind, temp=model["temps"][k], window=E[f"binary_sensor.{k}_fenster"]["state"] == "on")
            for k, de, en, kind in l6.ROOMS if kind in ("sleep", "kids", "office") or k == "bibliothek"]


def lamps(E, key=None) -> list[str]:
    """Lights that are on, in the whole house or in one room"""
    return [i for i, e in E.items() if i.startswith("light.") and e["state"] == "on" and key in (None, e["key"])]


def lights_step(E, p, given, off) -> list[str] | None:
    """Step 5: from the coldest room to the warmest, all lights of a room at a time, until few enough are left"""
    left, end = len(lamps(E)) - len(off), []
    for k in sorted((k for k in p["temp"] if k not in given), key=p["temp"].get):
        if left <= p["most"]:
            break
        now = [i for i in lamps(E, k) if i not in off]
        left -= len(now)
        end += now
    return end if left <= p["most"] else None


def visit(E, rnd):
    g = give_rooms(rnd, E["rooms"], 6, ["warm", "cool", "closed", "kind", "notkind"], ["warmer"], (8, 13))
    return g and next((t for t in (visit_plan(E["entities"], E["rooms"], g, rnd) for _ in range(40)) if t), None)


def visit_plan(E, rooms, g, rnd):
    given = {r["key"]: q for q, r in g["rooms"].items()}
    empty = [r["key"] for r in rooms if r["key"] not in given]
    some = [g["temps"][q] for q, r in g["rooms"].items() if r["kind"] in ("kids", "office")]
    p = dict(g=g, names=[r["name"] for r in rooms], low=rnd.choice([16, 17]), eco=rnd.choice([17.5, 18.5]), each=10 * rnd.randint(12, 45), sun=10 * rnd.randint(320, 720), most=rnd.randint(4, 8),
             temp={e["key"]: float(e["state"]) for i, e in E.items() if i.startswith("sensor.")}, mean=sum(some) / len(some))
    if p["mean"] * 2 % 1 or p["mean"] == sum(g["temps"].values()) / 6 or p["mean"] in p["temp"].values():  # an exact half degree, no rounding needed
        return None
    end = {}
    for q, r in g["rooms"].items():
        end.update({f"climate.{r['key']}_heizung": heat(g["temps"][q]), f"cover.{r['key']}_rollladen": com.pos(0)})
    off = [i for k in empty for i in lamps(E, k)]
    end.update({**{i: OFF for i in off}, **{f"climate.{k}_heizung": heat(p["low"]) for k in empty}})
    # step 3: appliances for the surplus that is left after heating up the cold guest rooms
    keys = [k for k in LOADS if E[f"switch.{k}"]["state"] == "off"]
    p["watts"] = watts = {k: rnd.randint(*LOADS[k][2:]) for k in keys}
    p["fuse"] = tuple(rnd.sample([k for k in keys if E[f"switch.{k}"]["key"] not in {r["key"] for r in rooms}], 2))
    cold = sum(r["temp"] < g["temps"][q] for q, r in g["rooms"].items())

    def run(limit, allowed, fuse=True, quick=False):
        return best_load({k: watts[k] for k in allowed}, limit, lambda s, part=False: not (fuse and set(p["fuse"]) <= set(s)), quick)

    allowed = [k for k in keys if E[f"switch.{k}"]["key"] not in given]
    got = 2 <= cold <= 5 and run(p["sun"] - cold * p["each"], allowed, quick=True)
    if not got or len(got) < 3 or len(allowed) < 8 or got in (run(p["sun"], allowed), run(p["sun"] - cold * p["each"], keys), run(p["sun"] - cold * p["each"], allowed, fuse=False)):
        return None
    end.update({f"switch.{k}": ON for k in sorted(got)})
    # step 4: all other rooms with heating
    others = [i for i in E if i.startswith("climate.") and i not in end]
    warm = [i for i in others if p["temp"][E[i]["key"]] > p["mean"]]
    if not 2 <= len(warm) <= len(others) - 2:
        return None
    end.update({i: heat(p["eco"] if i in warm else p["mean"]) for i in others})
    lights = lights_step(E, p, given, off)
    if not lights or len(lights) < 3 or lights == lights_step(E, p, given, []) or lights == lights_step(E, p, {}, off):
        return None
    end.update({i: OFF for i in lights})
    return dict(end=end, key=[sorted((q, r["key"]) for q, r in g["rooms"].items()), sorted(got), sorted(lights)], p=p)


def visit_text(E, lang, p):
    E, de, i = E["entities"], lang == "de", 0 if lang == "de" else 1
    items = ", ".join(f"{socket_name(E, lang, k)} ({LOADS[k][i]}) {w} {'Watt' if de else 'watts'}" for k, w in p["watts"].items())
    (a, b), names = (socket_name(E, lang, k) for k in p["fuse"]), join(lang, [n[i] for n in p["names"]])
    if de:
        return (f"Heute Abend kommen sechs Gäste, und die Sonne scheint noch. Mach alle fünf Schritte jetzt, jeder baut auf den vorigen auf. "
                f"1) Zimmer: Jeder Gast bekommt ein eigenes Zimmer. Zur Auswahl stehen {names}. Die Wünsche: {wishes_text(lang, p['g'])} Es gibt genau eine Verteilung, bei der alle Wünsche passen. Stell in den "
                f"vergebenen Zimmern die Heizung auf die gewünschte Temperatur und mach dort den Rollladen ganz zu. "
                f"2) Leere Zimmer: In den Zimmern aus der Auswahl, die kein Gast bekommt, gehen alle Lampen aus und die Heizung kommt auf {p['low']} Grad. "
                f"3) Sonnenstrom: Die Solaranlage hat {p['sun']} Watt übrig. Für jedes vergebene Zimmer, in dem es jetzt kälter ist, als der Gast es möchte, gehen davon {p['each']} Watt für die Heizung ab. Mit dem Rest "
                f"sollen Geräte laufen, die an ausgeschalteten Steckdosen warten: {items}. Geräte in vergebenen Zimmern bleiben aus. {a} und {b} hängen an derselben Sicherung, davon läuft höchstens eine. "
                f"Schalte genau die Steckdosen ein, die zusammen so nah wie möglich an den Rest kommen, ohne darüber zu liegen. "
                f"4) Übrige Räume: Rechne den Durchschnitt der Wunschtemperaturen aller Gäste aus, die in einem Kinderzimmer oder Büro schlafen. Auf diesen Wert kommt die Heizung in allen Räumen, die nicht in der Auswahl "
                f"von Schritt 1 stehen und eine Heizung haben. Ist es in einem dieser Räume jetzt schon wärmer als dieser Wert, kommt die Heizung dort stattdessen auf {num(lang, p['eco'])} Grad. "
                f"5) Lampen: Zähl alle Lampen, die danach im ganzen Haus noch an sind. Es dürfen höchstens {p['most']} sein. Geh dafür alle Räume ohne Gast durch, vom kältesten zum wärmsten nach der jetzigen Temperatur, und "
                f"mach in jedem alle Lampen aus, bis höchstens {p['most']} im Haus übrig sind. Danach machst du keine weitere aus.")
    return (f"Six guests are coming tonight, and the sun is still shining. Do all five steps now, each builds on the ones before. "
            f"1) Rooms: every guest gets a room of their own. The choices are {names}. The wishes: {wishes_text(lang, p['g'])} There is exactly one way to give out the rooms so that all wishes are met. In the rooms given "
            f"out, set the heating to the temperature wanted and close the shutter completely. "
            f"2) Empty rooms: in the rooms from the choices that no guest gets, all lights go off and the heating goes to {p['low']} degrees. "
            f"3) Solar power: the solar system has {p['sun']} watts to spare. For every room given out that is colder now than its guest wants it, {p['each']} watts of that are needed for the heating. The rest is for "
            f"appliances that are waiting on sockets that are off: {items}. Appliances in rooms given out stay off. {a} and {b} are on the same fuse, so one of them at most runs. Turn on exactly those sockets that "
            f"together come as close as possible to the rest without going over. "
            f"4) Other rooms: work out the average of the temperatures wanted by all guests who sleep in a kids room or an office. The heating goes to this value in all rooms that are not among the choices of step 1 and "
            f"have heating. If one of these rooms is already warmer now than this value, the heating there goes to {num(lang, p['eco'])} degrees instead. "
            f"5) Lights: count all lights that are still on in the whole house after that. There may be {p['most']} at most. To get there, go through all rooms without a guest, from the coldest to the warmest by "
            f"their current temperature, and turn off all lights in each until {p['most']} at most are left in the house. After that you turn off no more.")


# ---------------------------------------------------------------------------------------------- apartment building: workers moving in

ROOMS3, HEATED = ("schlafzimmer", "kinderzimmer", "buero"), ("wohnzimmer", "kueche", "schlafzimmer", "kinderzimmer", "buero", "bad")


def building_rooms(E) -> list[dict]:
    return [dict(key=f"w{u}_{k}", kind=k, unit=u, temp=E[f"sensor.w{u}_{k}_temperatur"]["state"], hum=E[f"sensor.w{u}_{k}_feuchte"]["state"], window=E[f"binary_sensor.w{u}_{k}_fenster"]["state"] == "on")
            for u in fro.UNITS for k in ROOMS3]


def moving(E, rnd):
    rooms = building_rooms(E)
    g = give_rooms(rnd, rooms, 7, ["warm", "cool", "closed", "notkind", "dry", "damp", "unit"], ["warmer", "drier", "sameunit", "otherunit"], (9, 15))
    return g and next((t for t in (moving_plan(E, rooms, g, rnd) for _ in range(40)) if t), None)


def moving_plan(E, rooms, g, rnd):
    given = {r["key"]: q for q, r in g["rooms"].items()}
    p = dict(g=g, few=rnd.choice([2, 3]), low=rnd.choice([16, 17]), cap=rnd.choice([18, 19, 20]), watt=10 * rnd.randint(30, 130), up=rnd.choice([1.5, 2, 2.5]), down=rnd.choice([1, 1.5]))
    end, now = {}, {f"w{u}_{k}": E[f"climate.w{u}_{k}_heizung"]["temperature"] for u in fro.UNITS for k in HEATED}
    before = dict(now)
    for k, q in given.items():
        now[k] = g["temps"][q]
        end[f"cover.{k}_rollladen"] = com.pos(0)
    # step 2: rooms left empty and apartments with few new people
    sockets = {i[7:-10]: E[f"sensor.{i[7:-10]}_leistung"]["state"] for i, e in E.items() if e["kind"] == "socket" and e["state"] == "on"}
    for r in rooms:
        if r["key"] not in given:
            now[r["key"]] = p["low"]
            end[f"light.{r['key']}_decke"] = OFF
    quiet = [u for u in fro.UNITS if sum(k[1] == str(u) for k in given) < p["few"]]
    lower = [k for u in quiet for k in (f"w{u}_wohnzimmer", f"w{u}_kueche", f"w{u}_bad") if now[k] > p["cap"]]
    if not 1 <= len(quiet) <= 2 or not lower:
        return None
    now.update({k: p["cap"] for k in lower})
    # step 3: get the sockets below the limit, but only just
    cand = {k: w for k, w in sockets.items() if k not in given}
    room = p["watt"] - sum(w for k, w in sockets.items() if k in given)  # what the rooms not given out may still use
    keep = room > 0 and sum(cand.values()) > room and best_load(cand, room)
    if not keep or len(cand) < 5 or len(cand) - len(keep) < 2 or len(keep) < 2 or keep == best_load(cand, p["watt"], quick=False):
        return None
    end.update({f"switch.{k}_steckdose": OFF for k in cand if k not in keep})

    # step 4: the most humid room of every apartment that is not given out and has its window closed
    def damp(u, taken):
        return max((k for k in HEATED if f"w{u}_{k}" not in taken and E[f"binary_sensor.w{u}_{k}_fenster"]["state"] == "off"), key=lambda k: E[f"sensor.w{u}_{k}_feuchte"]["state"], default=None)

    wet = {u: damp(u, given) for u in fro.UNITS}
    if None in wet.values() or sum(wet[u] != damp(u, {}) for u in wet) < 2:
        return None
    for u, k in wet.items():
        now[f"w{u}_{k}"] += p["up"]
        end[f"cover.w{u}_{k}_rollladen"] = com.pos(100)
    # step 5: the apartment with the highest sum of set temperatures
    total = lambda t: sorted(fro.UNITS, key=lambda u: -sum(t[f"w{u}_{k}"] for k in HEATED))  # noqa: E731
    sums = {u: sum(now[f"w{u}_{k}"] for k in HEATED) for u in fro.UNITS}
    top = total(now)
    if sums[top[0]] - sums[top[1]] < 0.5 or top[0] == total(before)[0]:
        return None
    for k in HEATED:
        if f"w{top[0]}_{k}" not in given:
            now[f"w{top[0]}_{k}"] -= p["down"]
    touched = {r["key"] for r in rooms} | set(lower) | {f"w{u}_{k}" for u, k in wet.items()} | {f"w{top[0]}_{k}" for k in HEATED}
    end.update({f"climate.{k}_heizung": heat(now[k]) for k in now if k in touched})
    return dict(end=end, key=[sorted((q, r["key"]) for q, r in g["rooms"].items()), sorted(keep), wet, top[0]], p=p)


def moving_text(E, lang, p):
    n = lambda x: num(lang, x)  # noqa: E731
    if lang == "de":
        return (f"Heute ziehen sieben Monteure ein, und das Haus soll dabei nicht mehr Strom brauchen. Mach alle fünf Schritte jetzt, jeder baut auf den vorigen auf. "
                f"1) Zimmer: Jeder bekommt ein eigenes Zimmer. Zur Auswahl stehen Schlafzimmer, Kinderzimmer und Büro in allen vier Wohnungen. Die Wünsche: {wishes_text(lang, p['g'])} Es gibt genau eine Verteilung, bei "
                f"der alle Wünsche passen. Stell in den vergebenen Zimmern die Heizung auf die gewünschte Temperatur und mach dort den Rollladen ganz zu. "
                f"2) Leere Zimmer: In den Zimmern aus der Auswahl, die niemand bekommt, geht das Deckenlicht aus und die Heizung kommt auf {p['low']} Grad. Zähl außerdem, wie viele "
                f"Monteure in jede Wohnung ziehen. Sind es weniger als {p['few']}, senkst du in Wohnzimmer, Küche und Bad dieser Wohnung alle Heizungen, die über {p['cap']} Grad eingestellt sind, auf {p['cap']} Grad. "
                f"3) Strom: Alle Steckdosen in den vier Wohnungen zusammen sollen danach höchstens {p['watt']} Watt ziehen, aber so nah wie möglich an diesem Wert bleiben. Schalte dafür die passenden Steckdosen aus. "
                f"Die Steckdosen in vergebenen Zimmern bleiben, wie sie sind, zählen aber mit. Waschküche und Keller zählen nicht. "
                f"4) Feuchte: Such in jeder Wohnung unter Wohnzimmer, Küche, Schlafzimmer, Kinderzimmer, Büro und Bad den Raum mit der höchsten Luftfeuchte, der nicht vergeben ist und dessen Fenster zu ist. Mach dort den "
                f"Rollladen ganz auf und stell die Heizung {n(p['up'])} Grad höher, als sie nach Schritt 2 eingestellt ist. "
                f"5) Ausgleich: Zähl für jede Wohnung die eingestellten Temperaturen ihrer sechs Heizungen zusammen, so wie sie nach Schritt 4 stehen. In der Wohnung mit der höchsten Summe stellst du jede Heizung, die nicht "
                f"in einem vergebenen Zimmer ist, noch einmal {n(p['down'])} Grad niedriger.")
    return (f"Seven contract workers are moving in today, and the building should not need more power because of it. Do all five steps now, each builds on the ones before. "
            f"1) Rooms: everybody gets a room of their own. The choices are the bedroom, kids room and office in all four apartments. The wishes: {wishes_text(lang, p['g'])} There is exactly one way to give out the rooms "
            f"so that all wishes are met. In the rooms given out, set the heating to the temperature wanted and close the shutter completely. "
            f"2) Empty rooms: in the rooms from the choices that nobody gets, the ceiling light goes off and the heating goes to {p['low']} degrees. Also count how many workers move into "
            f"each apartment. If it is fewer than {p['few']}, turn all heating in the living room, kitchen and bathroom of that apartment that is set above {p['cap']} degrees down to {p['cap']} degrees. "
            f"3) Power: all sockets in the four apartments together should draw {p['watt']} watts at most after that, but stay as close as possible to this value. Switch off the right sockets for this. "
            f"The sockets in rooms given out stay as they are, but count towards it. The laundry room and the basement do not count. "
            f"4) Humidity: in each apartment, find the room with the highest humidity among living room, kitchen, bedroom, kids room, office and bathroom that is not given out and has its window closed. Open the shutter "
            f"there completely and set the heating {n(p['up'])} degrees higher than it is set after step 2. "
            f"5) Balance: for each apartment, add up the set temperatures of its six heating units as they are after step 4. In the apartment with the highest sum, turn every heating unit that is not in a room given out "
            f"down by another {n(p['down'])} degree{'' if p['down'] == 1 else 's'}.")


# ---------------------------------------------------------------------------------------------- main

def scenarios() -> list[tuple[dict, int, object, str, object, object]]:
    """home file per language, level, model, category, functions"""
    house = l6.build_home(random.Random(l6.SEED))
    out = [({"de": "grosshaus", "en": "large-house"}, 6, dict(entities={e["id"]: e for e in house["entities"]}, rooms=house_rooms(house)), "gaeste", visit, visit_text),
           ({k: v[0] for k, v in fro.HOME.items()}, 8, fro.build(random.Random(fro.SEED)), "einzug", moving, moving_text)]
    return out + [({k: v[0] for k, v in cfg["home"].items()}, cfg["level"], com.build(size, random.Random(cfg["seed"])), "strommangel", shortage, shortage_text) for size, cfg in com.SIZES.items()]


def plans(model, make, count: int, rnd: random.Random, seen: list) -> list[dict]:
    """No two plans of a home share the result of a step that asks for a combination or distribution."""
    out: list[dict] = []
    for _ in range(400000):
        if len(out) == count:
            return out
        t = make(model, rnd)
        if t and not any(json.dumps(t["key"][0]) == json.dumps(k[0]) and json.dumps(t["key"][1]) == json.dumps(k[1]) for k in seen):
            seen.append(t["key"])
            out.append(t)
    raise RuntimeError(f"only {len(out)} plans")


def cases_of(no: int, secret_seed: int | None) -> list[dict]:
    model, make, seen = scenarios()[no][2], scenarios()[no][4], []
    public = plans(model, make, PER_HOME, random.Random(SEED + no), seen)
    return public if secret_seed is None else plans(model, make, HIDDEN_PER_HOME, random.Random(secret_seed + no), seen)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--secret-seed", type=int, help="write the hidden part with this private seed instead of the public files")
    ap.add_argument("--out", help="with --secret-seed: folder for the hidden files (never inside the repository)")
    args = ap.parse_args()
    tag = "" if args.secret_seed is None else "S"
    with ProcessPoolExecutor() as pool:  # one process per home
        found = list(pool.map(cases_of, range(len(scenarios())), [args.secret_seed] * len(scenarios())))
    for (home, level, model, cat, _, text), cases in zip(scenarios(), found):
        for lang in ("de", "en"):
            rows = [dict(id=f"{home[lang]}-{tag}{level}{i}", home=home[lang], level=level, category=PREFIX + cat, text=text(model, lang, c["p"]), expect=dict(type="action", end=c["end"]), version=VERSION, lang=lang)
                    for i, c in enumerate(cases, 401)]
            f = (Path(args.out) if tag else ROOT / "cases") / lang / f"{home[lang]}.jsonl"
            f.parent.mkdir(parents=True, exist_ok=True)
            old = [] if tag else [r for r in map(json.loads, f.read_text(encoding="utf-8").splitlines()) if not r["category"].startswith(PREFIX)]
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in old + rows), encoding="utf-8")
            print(f"{lang} {home[lang]}: {len(rows)} extreme cases with {min(len(c['end']) for c in cases)} to {max(len(c['end']) for c in cases)} devices, {len(old)} others")


if __name__ == "__main__":
    main()
