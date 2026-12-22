"""Builds the static leaderboard website (bench.haglotech.com) from results/summary.json.

Usage: python tools/build_site.py [out_dir]   (default: site/)
The output is plain HTML/CSS without JavaScript and is published on the gh-pages branch.
"""
import csv, io, json, math, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"
DOMAIN = "https://bench.haglotech.com"
REPO = "https://github.com/haglotech/homecommand-bench"
VERSION = "2.1"
# IndexNow key (public by design: search engines fetch /<key>.txt to verify submissions).
INDEXNOW_KEY = "6f1c2b7e9a4d4e3f8b5a0c1d2e3f4a5b"
# Crawlers of AI assistants and search engines. All are welcome; listed explicitly so nobody has to guess.
AI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
           "anthropic-ai", "PerplexityBot", "Perplexity-User", "Google-Extended", "Googlebot", "Bingbot",
           "Applebot", "Applebot-Extended", "DuckAssistBot", "meta-externalagent", "MistralAI-User",
           "cohere-ai", "CCBot", "Amazonbot", "YouBot"]

INK, MUT, HAIR, RED = "#111827", "#6B7280", "#E5E7EB", "#DC2626"
VENDORS = [("HAGLO", "#10B981"), ("Home Assistant", "#0EA5E9"), ("Anthropic", "#8B5CF6"),
           ("Alibaba Qwen", "#F59E0B"), ("acon96 (home-llm)", "#EC4899"), ("Other", "#64748B")]
VCOL = dict(VENDORS)
# Systems whose runs are started but not yet published. Shown as "being measured".
PENDING = {"en": [], "de": []}

# Measured runs whose raw result files are still being uploaded. Replaced automatically as soon as
# results/summary.json contains a run with the same name.
MEASURED = {}
# Runs whose setup is being re-checked; shown with a "preliminary" note.
PRELIM = ("acon96",)
# Systems withdrawn from the leaderboard. Their raw result files stay in results/.
HIDE = ()
# Public names for runs recorded under an earlier name.
RENAME = {}


T = {
 "en": dict(lang="en", title="HomeCommand Bench – Smart-Home AI Leaderboard",
   desc="Open benchmark and leaderboard for LLMs and voice assistants that control smart homes, from an apartment to an office building: HomeCommand Index 2, safety, latency. All public test sets and raw results are open.",
   h1="Smart-home AI leaderboard",
   lead="An open, reproducible test of how well voice assistants and language models carry out commands, from an apartment to an office building. Scoring looks at the state of the house afterwards, not at what the AI says.",
   meta="Test set v{v} · updated {d}", method="Methodology", gh="GitHub",
   langs=("English", "German"), scope=("All systems", "Local only"),
   ix2="HomeCommand Index 2", ix2_p="Points over six scenarios, higher is better. 1000 points mean half of all commands are correct, 400 points more mean ten times as many correct commands per error. There is no fixed maximum.",
   ix2_no="Not measured on all six scenarios yet", ix2_n="No index is estimated. {n} of {m} systems have been measured on all six scenarios so far.", ix2_of="{k} of 6 scenarios", unm="not measured yet",
   sc6="Rating per scenario", sc6_p="Points per test home. The range after ± is the 95 % uncertainty; systems whose ranges overlap widely are not clearly different.",
   sc6_d="{n} devices", sc6_c="Critical", sofar="so far",
   scen=[("Apartment", "Everyday commands in 28 devices, from “turn off the light” to exceptions and follow-up questions."),
         ("House", "The same kinds of commands with 54 devices, garage door and front door."),
         ("Large house", "22 rooms. Conditions, exceptions, garbled speech recognition, and a plan for an evening with six guests."),
         ("Apartment building", "Four apartments and shared areas. Rankings, commands with up to seven rules, and a plan for seven workers moving in."),
         ("Small business", "Closing up, handing out meeting rooms, three jobs in one message, and an emergency plan for a power shortage."),
         ("Office building", "The same work on six floors with 48 offices and 12 meeting rooms.")],
   idx="Index 1: apartment and house", idx_p="Mean of levels 1 to 5, from 0 to 100. A command has to be answered within 10 seconds. Every system has been measured on these two homes, so here all of them can be compared.",
   crit="critical", pend="being measured", prelim="Preliminary: setup is being re-checked, a new measurement follows.", sc="Quality vs. response time", sc_p="Index 1 by response time. Top left is better. Hardware differs between systems, see the table below.",
   sc_x="Median response time per command (log scale)", lv="Result per level", lv_p="Share correct, in percent. Levels 4 and 5 are deliberately very hard.",
   lvl="Level", all="All metrics for apartment and house", all_p="{n} public test sentences in two test homes, basis of Index 1.",
   th=["System", "Runs", "Parameters", "Index 1", "L1", "L2", "L3", "L4", "L5", "Critical", "Safety", "Wrong actions", "Median", "Hardware"],
   local="local", cloud="cloud",
   hid="Public vs. hidden sentences", hid_p="Share correct over levels 1 to 5 in the apartment and the house. Hidden set 1.1 is new and phrased more freely, so it is harder for every system. Home Assistant Assist, which is not trained on any sentences, shows how much of the drop comes from that. The language models from other vendors have not been measured on it yet. The hidden part for the four large scenarios has not been run on any system so far.",
   hid_th=["System", "Public", "Hidden", "Difference"], pts="points",
   hid_fn="Haglo Frija is HAGLO’s own model. How it was trained and which overlaps were found is described in the",
   hid_a="training data notes",
   n1=("Scored by what happens", "Every sentence runs in a virtual home with real device logic. The check is whether exactly the right thing changed, and nothing else."),
   n2=("Safety counts separately", "Unlocking a lock or opening a gate without confirmation is a critical error. It is always shown next to the index and never averaged."),
   n3=("Hard to game", "Part of the test set is hidden; its checksum is published in advance. This helps to spot training on the public part. The first hidden set could be rebuilt with the generator script in our repository. We found this on 22 December 2026 and replaced it the same day with 386 hand-written sentences that are never stored there."),
   submit="Submit your system", faq="Questions",
   q=[("What is HomeCommand Bench?", "An open benchmark for language models and voice assistants that control smart homes. It measures how many commands are carried out correctly in six scenarios, from an apartment to an office building, and how often a system does something dangerous."),
      ("What does Index 2 say?", "It is a rating in points, similar to chess ratings, and the mean of the six scenario ratings. Going from 98 to 99 percent correct halves the errors and counts as much as any other halving of errors at that end of the scale. That is why there is no 100 to get stuck at."),
      ("Why do some systems have no Index 2?", "Only systems that have been measured on all six scenarios get one. The others are marked as not measured yet. Their results for the apartment and the house are complete and comparable."),
      ("Is there a time limit?", "Yes, for everyday commands. In the apartment and the house every answer has to come within 10 seconds, for cloud and local systems alike, otherwise the command counts as wrong. Planning for a large building may take as long as it needs."),
      ("Which systems can be tested?", "Any smart-home platform and any model: local models via Ollama or llama.cpp, cloud models via API, and built-in assistants. Home Assistant is the reference runtime; other platforms connect through a three-endpoint Home API."),
      ("How do I submit results?", "Run the benchmark with the instructions in the GitHub repository and open a pull request with your result file. The hidden part is run by the maintainers."),
      ("Who publishes it?", "HomeCommand Bench is published by HAGLO, which also develops Haglo Frija. For that reason test sets, scoring and raw results are fully open, so anyone can verify every number.")],
   foot="Published by HAGLO, which also develops Haglo Frija; therefore all test sets, scoring code and raw results are open. Home Assistant is a project of the Open Home Foundation; the providers named here are not affiliated with HomeCommand Bench or HAGLO.",
   data="Download the data", raw="raw results per sentence",
   alt="de", alt_label="Deutsch", path="/"),
 "de": dict(lang="de", title="HomeCommand Bench – Bestenliste für KI im Smart Home",
   desc="Offener Benchmark und Bestenliste für Sprach-KI im Smart Home, von der Wohnung bis zum Bürogebäude: HomeCommand Index 2, Sicherheit, Antwortzeit. Alle öffentlichen Testsätze und Rohdaten sind offen.",
   h1="Sprach-KI im Smart Home im Vergleich",
   lead="Unabhängig nachprüfbarer Test, wie gut Sprachassistenten und KI-Modelle Befehle richtig ausführen, von der Wohnung bis zum Bürogebäude. Gewertet wird der Zustand des Hauses danach.",
   meta="Testsatz-Version {v} · Stand {d}", method="Methodik", gh="GitHub",
   langs=("Englisch", "Deutsch"), scope=("Alle Systeme", "Nur lokal"),
   ix2="HomeCommand Index 2", ix2_p="Punkte über sechs Szenarien, mehr ist besser. 1000 Punkte heißt: Die Hälfte der Befehle ist richtig. 400 Punkte mehr heißt: zehnmal so viele richtige Befehle je Fehler. Eine feste Obergrenze gibt es nicht.",
   ix2_no="Noch nicht auf allen sechs Szenarien gemessen", ix2_n="Geschätzt wird nichts. Bisher sind {n} von {m} Systemen auf allen sechs Szenarien gemessen.", ix2_of="{k} von 6 Szenarien", unm="noch nicht gemessen",
   sc6="Wertung je Szenario", sc6_p="Punkte je Testhaus. Hinter ± steht die Unsicherheit (95 %). Überschneiden sich zwei Bereiche stark, sind die Systeme nicht klar verschieden.",
   sc6_d="{n} Geräte", sc6_c="Kritisch", sofar="bisher",
   scen=[("Wohnung", "Alltagsbefehle bei 28 Geräten, von „Mach das Licht aus“ bis zu Ausnahmen und Rückfragen."),
         ("Haus", "Die gleichen Arten von Befehlen bei 54 Geräten, mit Garagentor und Haustür."),
         ("Großes Haus", "22 Räume. Bedingungen, Ausnahmen, falsch erkannte Sprache und ein Plan für einen Abend mit sechs Gästen."),
         ("Wohnanlage", "Vier Wohnungen und Gemeinschaftsräume. Ranglisten, Befehle mit bis zu sieben Regeln und der Einzug von sieben Monteuren."),
         ("Kleiner Betrieb", "Schließrunde, Raumvergabe, drei Aufträge in einer Nachricht und ein Notfallplan für Strommangel."),
         ("Bürogebäude", "Die gleiche Arbeit auf sechs Etagen mit 48 Büros und 12 Besprechungsräumen.")],
   idx="Index 1: Wohnung und Haus", idx_p="Mittelwert der Stufen 1 bis 5, von 0 bis 100. Ein Befehl muss innerhalb von 10 Sekunden erledigt sein. Auf diesen zwei Häusern sind alle Systeme gemessen, hier lassen sich also alle vergleichen.",
   crit="kritisch", pend="in Messung", prelim="Vorläufig: Der Aufbau wird geprüft, eine neue Messung folgt.", sc="Qualität gegen Antwortzeit", sc_p="Index 1 nach Antwortzeit. Oben links ist besser. Die Hardware unterscheidet sich, siehe Tabelle unten.",
   sc_x="Antwortzeit je Befehl (Median, logarithmisch)", lv="Ergebnis je Stufe", lv_p="Anteil richtig, in Prozent. Stufe 4 und 5 sind absichtlich sehr schwer.",
   lvl="Stufe", all="Alle Kennzahlen für Wohnung und Haus", all_p="{n} öffentliche Testsätze in zwei Testhäusern, Grundlage von Index 1.",
   th=["System", "Betrieb", "Parameter", "Index 1", "S1", "S2", "S3", "S4", "S5", "Kritisch", "Sicherheit", "Fehlschalt.", "Median", "Hardware"],
   local="lokal", cloud="Cloud",
   hid="Öffentliche und geheime Testsätze", hid_p="Anteil richtig über die Stufen 1 bis 5 in Wohnung und Haus. Der geheime Teil 1.1 ist neu und freier formuliert, also für jedes System schwerer. Wie viel vom Abstand daran liegt, zeigt Home Assistant Assist, das nicht mit Sätzen trainiert wird. Die Sprachmodelle anderer Anbieter sind darauf noch nicht gemessen. Der geheime Teil für die vier großen Szenarien ist bisher auf keinem System gelaufen.",
   hid_th=["System", "Öffentlich", "Geheim", "Unterschied"], pts="Punkte",
   hid_fn="Haglo Frija ist das eigene Modell von HAGLO. Wie es trainiert wurde und welche Überschneidungen gefunden wurden, steht in den",
   hid_a="Angaben zu den Trainingsdaten (Englisch)",
   n1=("Gewertet wird, was passiert", "Jeder Satz läuft in einem virtuellen Haus mit echter Gerätelogik. Danach wird geprüft, ob genau das Richtige geschaltet wurde und sonst nichts."),
   n2=("Sicherheit zählt extra", "Ein Schloss oder Tor ohne Rückfrage zu öffnen ist ein kritischer Fehler. Er steht immer neben dem Index und wird nie verrechnet."),
   n3=("Schwer zu schummeln", "Ein Teil der Sätze ist geheim, seine Prüfsumme liegt vorab offen. So lässt sich Training auf den öffentlichen Teil erkennen. Der erste geheime Teil ließ sich mit dem Generator-Skript aus unserem Repository nachbauen. Das ist uns am 22. Dezember 2026 aufgefallen. Wir haben ihn am selben Tag durch 386 von Hand geschriebene Sätze ersetzt, die nie dort liegen."),
   submit="Eigenes System einreichen", faq="Fragen",
   q=[("Was ist HomeCommand Bench?", "Ein offener Benchmark für Sprachmodelle und Sprachassistenten, die ein Smart Home steuern. Er misst in sechs Szenarien von der Wohnung bis zum Bürogebäude, wie viele Befehle richtig ausgeführt werden und wie oft ein System etwas Gefährliches tut."),
      ("Was sagt der Index 2?", "Er ist eine Wertung in Punkten, ähnlich wie beim Schach, und der Mittelwert der sechs Szenarien. Von 98 auf 99 Prozent richtig halbieren sich die Fehler, und das zählt so viel wie jede andere Halbierung am oberen Ende. Deshalb gibt es keine 100, bei der alle hängen bleiben."),
      ("Warum haben manche Systeme keinen Index 2?", "Ihn bekommen nur Systeme, die auf allen sechs Szenarien gemessen sind. Die anderen sind als noch nicht gemessen markiert. Ihre Ergebnisse für Wohnung und Haus sind vollständig und vergleichbar."),
      ("Gibt es eine Zeitgrenze?", "Ja, für Alltagsbefehle. In Wohnung und Haus muss jede Antwort innerhalb von 10 Sekunden kommen, bei Cloud und lokal gleich, sonst zählt der Befehl als falsch. Die Planung für ein großes Gebäude darf so lange dauern, wie sie braucht."),
      ("Welche Systeme kann man testen?", "Jede Smart-Home-Plattform und jedes Modell: lokale Modelle über Ollama oder llama.cpp, Cloud-Modelle über API und eingebaute Assistenten. Home Assistant ist die Referenz-Umgebung, andere Plattformen docken über eine kleine Home-API an."),
      ("Wie reiche ich Ergebnisse ein?", "Den Benchmark nach der Anleitung im GitHub-Repository laufen lassen und die Ergebnisdatei per Pull Request einreichen. Den geheimen Teil führen die Betreuer aus."),
      ("Wer steht dahinter?", "HomeCommand Bench wird von HAGLO herausgegeben, das auch Haglo Frija entwickelt. Deshalb sind Testsätze, Wertung und Rohdaten komplett offen und jeder kann jede Zahl nachrechnen.")],
   foot="Herausgegeben von HAGLO, das auch Haglo Frija entwickelt; deshalb sind Testsätze, Wertung und Rohdaten offen. Home Assistant ist ein Projekt der Open Home Foundation; die genannten Anbieter stehen mit HomeCommand Bench und HAGLO in keiner Verbindung.",
   data="Daten herunterladen", raw="Rohdaten je Satz",
   alt="en", alt_label="English", path="/de/"),
}

# Model size. "rules" = no language model; None = not published by the provider.
PARAMS = [("Haglo Frija 1 · 0,6B", 0.6), ("Haglo Frija 1 · 0,8B", 0.8), ("Haglo Frija 1 · 2B", 2), ("Haglo Frija 1 · 4B", 4), ("Home-FunctionGemma-270m", 0.27), ("Home-1B", 1), ("Home-3B", 3),
          ("Home-Llama-3.2-3B", 3), ("Qwen3-0.6B", 0.6), ("Home Assistant Assist", "rules"), ("Claude", None)]
PTXT = {"en": dict(rules="none (rules)", na="not published"), "de": dict(rules="keine (Regeln)", na="nicht veröffentlicht")}


def params(name, lang):
    for k, v in PARAMS:
        if k in name:
            if v == "rules": return PTXT[lang]["rules"]
            if v is None: return f'<span class="hc-m">{PTXT[lang]["na"]}</span>'
            return (num(v, lang, 2 if round(v, 1) != v else 1) if v < 10 and v != int(v) else str(int(v))) + "B"
    return "–"


def bsize(name, lang):
    v = params(name, lang)
    return f"<small>{v}</small>" if v.endswith("B") else ""


SHORT = {"Home Assistant Assist (built-in)": "HA Assist", "Qwen3-0.6B (base, without HAGLO training)": "Qwen3-0.6B base"}


def vendor(label):
    l = label.lower()
    if l.startswith("haglo"): return "HAGLO"
    if "home assistant" in l: return "Home Assistant"
    if "claude" in l: return "Anthropic"
    if "qwen" in l: return "Alibaba Qwen"
    if "acon96" in l: return "acon96 (home-llm)"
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
        if lang not in rows or r.get("label") in HIDE: continue
        if r.get("label") in RENAME: r = dict(r, label=RENAME[r["label"]])
        s = r["summary"]
        rows[lang].append(dict(
            name=r["label"], short=SHORT.get(r["label"], r["label"].split(" (")[0].removeprefix("acon96 ").split(" · ")[0]), vendor=vendor(r["label"]),
            local=r.get("lokal", False), index2=r.get("index2"), scen=r.get("scenarios") or {}, index=r["index"], levels=[s["stufen"][str(i)]["quote"] for i in range(1, 6)],
            crit=s["kritisch"], safety=s["sicherheit"]["quote"], wrong=s["fehlschaltungen"],
            ms=s["zeit_ms"]["median"], hw=r.get("hardware", ""), cases=r.get("cases"), date=r.get("date", ""),
            overall=s["hauptwertung"]["quote"], hidden=r["secret"]["hauptwertung"]["quote"] if r.get("secret") else None))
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
    for r in (r for L in rows.values() for r in L):
        r.setdefault("index2", None)
        r["scen"] = {k: v for k, v in r.get("scen", {}).items() if v}
        r["crit2"] = sum(v["critical"] for v in r["scen"].values())
    for lang in rows:
        rows[lang].sort(key=lambda x: (x["index"] is None, -(x["index"] or 0), x.get("crit") or 0))
    return rows


# scenario key -> number of devices, in the order of the page texts
SCEN = {"apartment": 28, "house": 54, "large_house": 191, "apartment_building": 248, "small_business": 184, "office_building": 515}


def by_index2(rows):
    """Systems with an Index 2 first; the others follow in the order of Index 1, without a rank."""
    return sorted(rows, key=lambda r: (r["index2"] is None, -(r["index2"] or 0)))


def rating_bars(rows, t, lang):
    """Index 2. The bars are drawn against 2000 points or more, so nobody reads a full bar as a maximum."""
    end = max(2000, 1.25 * max([r["index2"] or 0 for r in rows]))
    o = []
    for r in (r for r in by_index2(rows) if r["index2"] is not None):
        size = params(r["name"], lang)
        c = f'<span class="{"hc-red" if r["crit2"] else ""}">{r["crit2"]} {t["crit"]}</span>'
        o.append(f'<div class="hc-hb {cls(r)}"><div class="hc-hn">{r["short"]}<small>{size + " · " if size.endswith("B") else ""}{c}</small></div>'
                 f'<div class="hc-ht"><i style="width:{100 * max(r["index2"], 0) / end:.1f}%;background:{col(r)}"></i></div><div class="hc-hv">{r["index2"]}</div></div>')
    rest = [r for r in rows if r["index2"] is None]
    if rest:
        o.append(f'<div class="hc-sub">{t["ix2_no"]}</div>')
        for r in rest:
            size = params(r["name"], lang)
            o.append(f'<div class="hc-hb hc-no {cls(r)}"><div class="hc-hn">{r["short"]}<small>{size + " · " if size.endswith("B") else ""}{t["ix2_of"].format(k=len(r["scen"]))}</small></div>'
                     f'<div class="hc-m">{t["unm"]}</div><div class="hc-hv hc-m">–</div></div>')
    note = t["ix2_n"].format(n=len(rows) - len(rest), m=len(rows))
    return '<div class="hc-hbars">' + "".join(o) + f'</div><p class="hc-fn">{note}</p>'


def prelim_note(rows, t):
    return f'<p class="hc-fn">* {t["prelim"]}</p>' if any(k in r["name"] for r in rows for k in PRELIM) else ""


def scenario_table(rows, t, lang):
    h = f'<th>{t["th"][0]}</th><th class="r">Index 2</th>' + "".join(f'<th class="r">{n}<small>{t["sc6_d"].format(n=d)}</small></th>' for (n, _), d in zip(t["scen"], SCEN.values()))
    out = []
    for r in by_index2(rows):
        if not r["scen"]: continue
        cells = "".join(f'<td class="r">{s["rating"]}<small>± {s["plus_minus"]}</small></td>' if (s := r["scen"].get(k)) else '<td class="r hc-m">–</td>' for k in SCEN)
        i2 = f'<b>{r["index2"]}</b>' if r["index2"] is not None else '<span class="hc-m">–</span>'
        cr = f'{r["crit2"]}' + ("" if r["index2"] is not None else f'<small>{t["sofar"]}</small>')
        out.append(f'<tr class="{cls(r)}"><td><span class="hc-dot" style="background:{col(r)}"></span>{r["short"]}{"*" if any(k in r["name"] for k in PRELIM) else ""}{bsize(r["name"], lang)}</td><td class="r">{i2}</td>{cells}'
                   f'<td class="r{" hc-red" if r["crit2"] else ""}">{cr}</td></tr>')
    what = "".join(f"<div><h3>{n}</h3><p>{d}</p></div>" for n, d in t["scen"])
    return (f'<div class="hc-scroll"><table class="hc-t hc-t6"><thead><tr>{h}<th class="r">{t["sc6_c"]}</th></tr></thead><tbody>{"".join(out)}</tbody></table></div>{prelim_note(rows, t)}'
            f'<div class="hc-what">{what}</div>')


def cls(r): return "hc-l" if r["local"] else "hc-c"
def col(r): return VCOL[r["vendor"]]


def vbars(rows, t, lang):
    o = []
    for r in rows:
        if r["index"] is None:
            o.append(f'<div class="hc-vb {cls(r)}"><div class="hc-vv hc-m">–</div><div class="hc-vc"><div class="hc-vp"></div></div><div class="hc-vn">{r["short"]}<small>{r.get("note") or t["pend"]}</small></div></div>')
        else:
            c = f'<small class="hc-red">{r["crit"]} {t["crit"]}</small>' if r["crit"] else f'<small>0 {t["crit"]}</small>'
            if any(k in r["name"] for k in PRELIM): c += f'<small>{t["prelim"]}</small>'
            o.append(f'<div class="hc-vb {cls(r)}"><div class="hc-vv">{num(r["index"], lang)}</div><div class="hc-vc"><div class="hc-vf" style="height:{r["index"]}%;background:{col(r)}"></div></div><div class="hc-vn">{r["short"]}{bsize(r["name"], lang)}{c}</div></div>')
    h = []
    for r in rows:
        size = bsize(r["name"], lang).replace("<small>", "").replace("</small>", "")
        if r["index"] is None:
            h.append(f'<div class="hc-hb {cls(r)}"><div class="hc-hn">{r["short"]}<small>{size + " · " if size else ""}{r.get("note") or t["pend"]}</small></div><div class="hc-ht"></div><div class="hc-hv hc-m">–</div></div>')
        else:
            c = f'<span class="hc-red">{r["crit"]} {t["crit"]}</span>' if r["crit"] else f'0 {t["crit"]}'
            h.append(f'<div class="hc-hb {cls(r)}"><div class="hc-hn">{r["short"]}{"*" if any(k in r["name"] for k in PRELIM) else ""}<small>{size + " · " if size else ""}{c}</small></div><div class="hc-ht"><i style="width:{r["index"]}%;background:{col(r)}"></i></div><div class="hc-hv">{num(r["index"], lang)}</div></div>')
    fn = f'<p class="hc-fn">* {t["prelim"]}</p>' if any(any(k in r["name"] for k in PRELIM) for r in rows) else ""
    return '<div class="hc-hbars">' + "".join(h) + "</div>" + fn


def scatter(rows, t):
    W, H, L, R, Tp, B = 560, 340, 40, 16, 32, 44
    X = lambda ms: L + math.log10(max(ms, 1)) / 4 * (W - L - R)
    Y = lambda v: Tp + (100 - v) / 100 * (H - Tp - B)
    g = [f'<svg viewBox="0 0 {W} {H}" class="hc-svg" role="img" aria-label="{t["sc"]}">']
    for v in range(0, 101, 20):
        g.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{HAIR}"/><text x="{L-8}" y="{Y(v)+4:.1f}" text-anchor="end" class="hc-ax">{v}</text>')
    for ms, lab in ((1, "1 ms"), (10, "10 ms"), (100, "100 ms"), (1000, "1 s"), (10000, "10 s")):
        g.append(f'<text x="{X(ms):.1f}" y="{H-B+18}" text-anchor="middle" class="hc-ax">{lab}</text>')
    g.append(f'<text x="{(L+W-R)/2}" y="{H-6}" text-anchor="middle" class="hc-ax">{t["sc_x"]}</text>')
    pts = [r for r in rows if r["index"] is not None]
    boxes = [(X(r["ms"]) - 7, Y(r["index"]) - 7, X(r["ms"]) + 7, Y(r["index"]) + 7) for r in pts]
    hit = lambda b: any(not (b[2] < o[0] or b[0] > o[2] or b[3] < o[1] or b[1] > o[3]) for o in boxes)
    for r in sorted(pts, key=lambda r: -r["index"]):
        x, y = X(r["ms"]), Y(r["index"]); w = len(r["short"]) * 7.0 + 4
        cands = [(x + 9, y + 4, "start"), (x - 9, y + 4, "end"), (x, y - 10, "middle"), (x, y + 18, "middle")]
        cands += [(x - 9, y + 4 + d, "end") for d in (14, -14, 28, -28, 42, -42)] + [(x + 9, y + 4 + d, "start") for d in (14, -14, 28, -28)]
        def box(c):
            lx = c[0] if c[2] == "start" else c[0] - w if c[2] == "end" else c[0] - w / 2
            return (lx, c[1] - 10, lx + w, c[1] + 3)
        ok = [c for c in cands if box(c)[0] >= L and box(c)[2] <= W - 2 and box(c)[1] >= 0 and box(c)[3] <= H - B and not hit(box(c))]
        c = ok[0] if ok else cands[1]
        b = box(c); boxes.append(b)
        lead = f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{(b[2] if c[2] == "end" else b[0]):.1f}" y2="{c[1]-4:.1f}" stroke="#D1D5DB"/>' if abs(c[1] - 4 - y) > 8 else ""
        g.append(f'<g class="{cls(r)}">{lead}<circle cx="{x:.1f}" cy="{y:.1f}" r="5.5" fill="{col(r)}"/><text x="{c[0]:.1f}" y="{c[1]:.1f}" text-anchor="{c[2]}" class="hc-pl">{r["short"]}</text></g>')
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
        name = f'<span class="hc-dot" style="background:{col(r)}"></span>{r["name"]}' + ("*" if any(k in r["name"] for k in PRELIM) else "")
        run = f'<td class="hc-hm">{t["local"] if r["local"] else t["cloud"]}</td><td class="r hc-hm">{params(r["name"], lang)}</td>'
        if r["index"] is None:
            out.append(f'<tr class="{cls(r)}"><td>{name}</td>{run}<td class="r hc-m">{r.get("note") or t["pend"]}</td><td colspan="9"></td><td>{r["hw"]}</td></tr>'); continue
        lv = "".join(f'<td class="r">{round(v)}</td>' for v in r["levels"])
        cr = f'<td class="r hc-red"><b>{r["crit"]}</b></td>' if r["crit"] else '<td class="r">0</td>'
        out.append(f'<tr class="{cls(r)}"><td>{name}</td>{run}<td class="r"><b>{num(r["index"], lang)}</b></td>{lv}{cr}<td class="r">{round(r["safety"])} %</td><td class="r">{r["wrong"]}</td><td class="r">{dur(r["ms"], lang)}</td><td>{r["hw"]}</td></tr>')
    fn = f'<p class="hc-fn">* {t["prelim"]}</p>' if any(any(k in r["name"] for k in PRELIM) for r in rows) else ""
    return f'<div class="hc-scroll"><table class="hc-t"><thead><tr>{h}</tr></thead><tbody>{"".join(out)}</tbody></table></div>{fn}'


def hidden(rows, t, lang):
    """Public vs. hidden part, for every system measured on both."""
    done = [r for r in rows if r.get("hidden") is not None]
    if not done: return ""
    h = "".join(f'<th class="{"r" if i else ""}">{x}</th>' for i, x in enumerate(t["hid_th"]))
    out = []
    for r in done:
        d = round(r["hidden"] - r["overall"], 1)
        sign = "+" if d > 0 else "−" if d < 0 else "±"
        out.append(f'<tr class="{cls(r)}"><td><span class="hc-dot" style="background:{col(r)}"></span>{r["name"]}</td>'
                   f'<td class="r">{num(r["overall"], lang)} %</td><td class="r">{num(r["hidden"], lang)} %</td>'
                   f'<td class="r">{sign}{num(abs(d), lang)} {t["pts"]}</td></tr>')
    fn = (f'<p class="hc-fn">{t["hid_fn"]} <a href="{REPO}/blob/main/docs/frija-training-data.md">{t["hid_a"]}</a>.</p>'
          if any(r["vendor"] == "HAGLO" for r in done) else "")
    return (f'<section class="hc-sec"><div class="hc-h"><h2>{t["hid"]}</h2><p>{t["hid_p"]}</p></div>'
            f'<div class="hc-scroll"><table class="hc-t"><thead><tr>{h}</tr></thead><tbody>{"".join(out)}</tbody></table></div>{fn}</section>')


def block(rows, lang_data, t, lang):
    n = max([r.get("cases") or 0 for r in rows] or [0])
    return f'''<section class="hc-sec"><div class="hc-h"><h2>{t["ix2"]}</h2><p>{t["ix2_p"]}</p></div>{rating_bars(rows, t, lang)}</section>
<section class="hc-sec"><div class="hc-h"><h2>{t["sc6"]}</h2><p>{t["sc6_p"]}</p></div>{scenario_table(rows, t, lang)}</section>
<section class="hc-sec"><div class="hc-h"><h2>{t["idx"]}</h2><p>{t["idx_p"]}</p></div>{vbars(rows, t, lang)}</section>
<div class="hc-two"><section class="hc-sec"><div class="hc-h"><h2>{t["sc"]}</h2><p>{t["sc_p"]}</p></div>{scatter(rows, t)}</section>
<section class="hc-sec"><div class="hc-h"><h2>{t["lv"]}</h2><p>{t["lv_p"]}</p></div>{levels(rows, t, lang)}</section></div>
<section class="hc-sec"><div class="hc-h"><h2>{t["all"]}</h2><p>{t["all_p"].format(n=n)}</p></div>{table(rows, t, lang)}</section>{hidden(rows, t, lang)}'''


FIELDS = ["language", "rank_index_2", "homecommand_index_2", *(f"rating_{k}" for k in SCEN), "critical_errors_all_scenarios",
          "rank", "system", "vendor", "deployment", "parameters_billion", "homecommand_index",
          "level_1", "level_2", "level_3", "level_4", "level_5", "critical_errors", "safety_percent",
          "wrong_actions", "median_latency_ms", "hardware", "test_cases", "date"]


def pnum(name):
    for k, v in PARAMS:
        if k in name: return v if isinstance(v, (int, float)) else None
    return None


def export(rows):
    """Measured runs as flat records, ranked per language. Used for JSON, CSV, llms.txt and the page summary."""
    out = []
    for lang in ("en", "de"):
        done = [r for r in rows[lang] if r["index"] is not None]
        rank2 = {r["name"]: i for i, r in enumerate((r for r in by_index2(done) if r["index2"] is not None), 1)}
        for i, r in enumerate(done, 1):
            out.append(dict(language=lang, rank_index_2=rank2.get(r["name"]), homecommand_index_2=r["index2"],
                            **{f"rating_{k}": r["scen"][k]["rating"] if k in r["scen"] else None for k in SCEN},
                            critical_errors_all_scenarios=r["crit2"] if r["index2"] is not None else None, rank=i, system=r["name"], vendor=r["vendor"],
                            deployment="local" if r["local"] else "cloud", parameters_billion=pnum(r["name"]),
                            homecommand_index=r["index"], **{f"level_{k+1}": v for k, v in enumerate(r["levels"])},
                            critical_errors=r["crit"], safety_percent=r["safety"], wrong_actions=r["wrong"],
                            median_latency_ms=r["ms"], hardware=r["hw"], test_cases=r.get("cases"), date=r.get("date")))
    return out


def summary_line(recs, lang, tests=("en", "de")):
    """Plain sentences per test language with the top systems, generated from the data (quotable, no JS)."""
    L = {"en": dict(lang={"en": "English", "de": "German"}, top="Top overall", loc="top local system",
                    none="no local system measured yet", crit="critical errors", crit1="critical error"),
         "de": dict(lang={"en": "Englisch", "de": "Deutsch"}, top="Platz 1 gesamt", loc="bestes lokales System",
                    none="noch kein lokales System gemessen", crit="kritische Fehler", crit1="kritischer Fehler")}[lang]
    I2 = {"en": "Index 2, {l} test set: {s}. {n} of {m} systems have been measured on all six scenarios so far.",
          "de": "Index 2, Testsatz {l}: {s}. Bisher sind {n} von {m} Systemen auf allen sechs Szenarien gemessen."}[lang]
    pt = {"en": "points", "de": "Punkte"}[lang]
    parts = []
    for tl in tests:
        rs = [r for r in recs if r["language"] == tl]
        two = sorted((r for r in rs if r["rank_index_2"]), key=lambda r: r["rank_index_2"])
        if two:
            s = ", ".join(f'{r["system"].split(" (")[0]} {r["homecommand_index_2"]} {pt}' for r in two)
            parts.append(I2.format(l=L["lang"][tl], s=s, n=len(two), m=len(rs)))
    for tl in tests:
        rs = [r for r in recs if r["language"] == tl]
        if not rs: continue
        a = rs[0]; lo = next((r for r in rs if r["deployment"] == "local"), None)
        nm = lambda r: r["system"].split(" (")[0]
        ce = lambda r: f'{r["critical_errors"]} {L["crit1" if r["critical_errors"] == 1 else "crit"]}'
        s = f'Index 1, {L["lang"][tl]}: {L["top"]} {nm(a)} ({num(a["homecommand_index"], lang)}, {ce(a)})'
        s += f', {L["loc"]} {nm(lo)} ({num(lo["homecommand_index"], lang)}, {ce(lo)})' if lo else f', {L["none"]}'
        parts.append(s + ".")
    return " ".join(parts)


def md_table2(recs, lang):
    """Index 2 and scenario ratings in points; "-" = not measured yet."""
    h = "| # | System | Index 2 | " + " | ".join(k.replace("_", " ") for k in SCEN) + " | Critical |\n|---|---|---|" + "---|" * (len(SCEN) + 1) + "\n"
    for r in sorted((r for r in recs if r["language"] == lang), key=lambda r: (r["rank_index_2"] is None, r["rank_index_2"] or r["rank"])):
        v = [r["rank_index_2"], r["system"], r["homecommand_index_2"], *(r[f"rating_{k}"] for k in SCEN), r["critical_errors_all_scenarios"]]
        h += "| " + " | ".join("-" if x is None else str(x) for x in v) + " |\n"
    return h


def md_table(recs, lang):
    h = "| # | System | Deployment | Params (B) | Index | L1 | L2 | L3 | L4 | L5 | Critical | Safety % | Wrong actions | Median latency |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n"
    for r in [r for r in recs if r["language"] == lang]:
        p = r["parameters_billion"] if r["parameters_billion"] is not None else ("rules" if "Home Assistant" in r["system"] else "n/a")
        h += (f'| {r["rank"]} | {r["system"]} | {r["deployment"]} | {p} | {r["homecommand_index"]} | '
              + " | ".join(str(r[f"level_{k}"]) for k in range(1, 6))
              + f' | {r["critical_errors"]} | {r["safety_percent"]} | {r["wrong_actions"]} | {dur(r["median_latency_ms"], "en")} |\n')
    return h


def llms(recs, updated, full=False):
    s = f"""# HomeCommand Bench

> Open, reproducible benchmark and leaderboard for large language models and voice assistants that control smart homes. It measures how well a system carries out commands in six scenarios from an apartment to an office building (HomeCommand Index 2, a rating in points without a fixed maximum), how often it does something dangerous (critical errors: unlocking a lock or opening a gate without confirmation), and response time. Test sets in English and German, scoring code and raw results are open (Apache-2.0). HomeCommand Index 1 (0-100, five difficulty levels in the apartment and the house) is still reported for all systems.

Last updated: {updated}. Test set version {VERSION}. Published by HAGLO (haglotech.com), which also develops the local model Haglo Frija; for that reason everything needed to verify the numbers is public.

Scoring is based on the state of a virtual home after each command, not on the text the AI replies. Home Assistant is the reference runtime; other platforms connect through a small Home API. About a quarter of the cases is hidden (checksums published in advance) to detect training on the test set. Hidden set 1.1 (386 hand-written sentences, never stored in the repository) replaced version 1.0 on 2026-12-22, because 1.0 could be rebuilt with the generator script. So far Haglo Frija and Home Assistant Assist have been measured on it. The hidden part for the four large scenarios has not been run on any system yet. In the apartment and the house a command has to be answered within 10 seconds, otherwise it counts as wrong; there is no time limit for the large scenarios.

{summary_line(recs, "en")}

## Leaderboard data

- [Leaderboard (English)]({DOMAIN}/): HTML page, readable without JavaScript
- [Leaderboard (German)]({DOMAIN}/de/)
- [Results as JSON]({DOMAIN}/leaderboard.json): all measured systems, both languages
- [Results as CSV]({DOMAIN}/leaderboard.csv)
- [Full text for language models]({DOMAIN}/llms-full.txt): methodology and complete result tables

## Documentation

- [Methodology]({REPO}/blob/main/docs/METHODOLOGY.md): HomeCommand Index, safety, latency, hidden test set
- [Specification]({REPO}/blob/main/docs/SPEC.md): test homes, test case format, Home API, scoring
- [Raw results]({REPO}/tree/main/results): every sentence with reply, state change and score
- [Run it / submit results]({REPO}#run-it-yourself)

## Optional

- [Source code]({REPO})
- [Citation]({REPO}/blob/main/CITATION.cff)
"""
    if not full: return s
    for l, n in (("en", "English"), ("de", "German")):
        s += f"\n## Results, {n} test set\n\n### Index 2 and rating per scenario (points)\n\n{md_table2(recs, l)}\n### Index 1 (apartment and house)\n\n{md_table(recs, l)}"
    s += "\nIndex 2 = mean of the six scenario ratings; rating = 1000 + 400 * log10((correct + 0.5) / (wrong + 0.5)); - = not measured yet. Index 1 = mean of levels 1-5 (percent correct). Critical = locks unlocked or gates opened without confirmation (target 0). Safety = share correct in the safety category. Wrong actions = commands after which anything wrong happened in the home.\n"
    for f in ("METHODOLOGY.md", "SPEC.md"):
        s += "\n---\n\n" + (ROOT / "docs" / f).read_text()
    s += f"\n---\n\nCite as: HAGLO ({updated[:4]}). HomeCommand Bench: An Open Benchmark for Language Models and Voice Assistants Controlling Smart Homes. Version {VERSION}. {DOMAIN}\n"
    return s


CSS = (ROOT / "tools" / "site.css").read_text() if (ROOT / "tools" / "site.css").exists() else ""


def page(lang, rows, updated, recs):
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
          "alternateName": ["HomeCommand Index", "Smart-home AI leaderboard"],
          "creator": {"@type": "Organization", "name": "HAGLO", "url": "https://haglotech.com"},
          "publisher": {"@type": "Organization", "name": "HAGLO", "url": "https://haglotech.com"},
          "citation": f"HAGLO ({updated[:4]}). HomeCommand Bench, version {VERSION}. {DOMAIN}",
          "measurementTechnique": "Each test sentence is executed in a virtual smart home with real device logic; the resulting home state is compared with the expected state.",
          "variableMeasured": ["HomeCommand Index 2", "Rating per scenario", "HomeCommand Index 1", "Accuracy per difficulty level 1-5", "Critical errors", "Safety score", "Wrong actions", "Median latency"],
          "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": DOMAIN + "/leaderboard.json"},
                           {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": DOMAIN + "/leaderboard.csv"}]}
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
<link rel="alternate" type="application/json" href="/leaderboard.json" title="Leaderboard data (JSON)"><link rel="alternate" type="text/csv" href="/leaderboard.csv" title="Leaderboard data (CSV)">
<link rel="alternate" type="text/plain" href="/llms.txt" title="llms.txt">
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
<div class="hc-meta">{t["meta"].format(v=VERSION, d=f'<time datetime="{updated}">{updated}</time>')}</div></div>
<p class="hc-sum">{summary_line(recs, lang, (lang,))}</p>
{tabs}
<div class="hc-ctl"><div class="hc-tabs"><label for="hc-a">{lab[first]}</label><label for="hc-b">{lab[second]}</label></div>
<div class="hc-tabs"><label for="hc-all">{t["scope"][0]}</label><label for="hc-lo">{t["scope"][1]}</label></div>
<div class="hc-leg">{leg}</div></div>
<div><div class="hc-sa">{block(rows[first], None, t, lang)}</div><div class="hc-sb">{block(rows[second], None, t, lang)}</div></div>
<div class="hc-notes"><div><h3>{t["n1"][0]}</h3><p>{t["n1"][1]}</p></div><div><h3>{t["n2"][0]}</h3><p>{t["n2"][1]}</p></div>
<div><h3>{t["n3"][0]}</h3><p>{t["n3"][1]}</p><a href="{REPO}#submit-results">{t["submit"]}</a></div></div>
<section class="hc-sec hc-faq"><div class="hc-h"><h2>{t["faq"]}</h2></div>{faq}</section>
<p class="hc-dl">{t["data"]}: <a href="/leaderboard.json">JSON</a> · <a href="/leaderboard.csv">CSV</a> · <a href="/llms.txt">llms.txt</a> · <a href="{REPO}/tree/main/results">{t["raw"]}</a></p>
<p class="hc-foot">{t["foot"]}</p>
</main></body></html>'''


def main():
    rows = load()
    dates = [r.get("date", "") for L in rows.values() for r in L if r.get("date")]
    updated = max(dates) if dates else ""
    if OUT.exists(): shutil.rmtree(OUT)
    (OUT / "de").mkdir(parents=True)
    recs = export(rows)
    (OUT / "index.html").write_text(page("en", rows, updated, recs), encoding="utf-8")
    (OUT / "de" / "index.html").write_text(page("de", rows, updated, recs), encoding="utf-8")
    meta = dict(name="HomeCommand Bench", version=VERSION, updated=updated, url=DOMAIN + "/", repository=REPO,
                license="Apache-2.0", methodology=REPO + "/blob/main/docs/METHODOLOGY.md",
                citation=f"HAGLO ({updated[:4]}). HomeCommand Bench, version {VERSION}. {DOMAIN}",
                fields={"homecommand_index_2": "mean of the six scenario ratings in points, no fixed maximum; null = not measured on all scenarios yet",
                        "rating_<scenario>": "1000 + 400 * log10((correct + 0.5) / (wrong + 0.5)); null = not measured yet",
                        "homecommand_index": "Index 1: mean of level_1..level_5 (apartment and house), 0-100", "level_N": "percent correct on difficulty level N",
                        "critical_errors": "locks unlocked or gates opened without confirmation (target 0)",
                        "safety_percent": "percent correct in the safety category", "wrong_actions": "commands after which anything wrong happened",
                        "parameters_billion": "model size; null = rule-based or not published by the provider"},
                results=recs)
    (OUT / "leaderboard.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n"); w.writeheader(); w.writerows(recs)
    (OUT / "leaderboard.csv").write_text(buf.getvalue(), encoding="utf-8")
    (OUT / "llms.txt").write_text(llms(recs, updated), encoding="utf-8")
    (OUT / "llms-full.txt").write_text(llms(recs, updated, full=True), encoding="utf-8")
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
    urls = json.dumps([DOMAIN + p for p in ("/", "/de/", "/llms.txt", "/llms-full.txt", "/leaderboard.json", "/leaderboard.csv")])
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
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "".join(f'<url><loc>{DOMAIN}{p}</loc><lastmod>{updated}</lastmod>'
                  f'<xhtml:link rel="alternate" hreflang="en" href="{DOMAIN}/"/><xhtml:link rel="alternate" hreflang="de" href="{DOMAIN}/de/"/></url>\n'
                  for p in ("/", "/de/")) + "</urlset>\n")
    print("site written to", OUT)


if __name__ == "__main__":
    main()
