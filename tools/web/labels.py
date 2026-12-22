"""Names of scenarios, task types and devices in both page languages: (English, German)."""

SCEN = {
    "apartment": ("Apartment", "Wohnung"), "house": ("House", "Haus"), "large_house": ("Large house", "Großes Haus"),
    "apartment_building": ("Apartment building", "Wohnanlage"), "small_business": ("Small business", "Kleiner Betrieb"),
    "office_building": ("Office building", "Bürogebäude")}
SCEN_SLUG = {k: k.replace("_", "-") for k in SCEN}
SCEN_TEXT = {
    "apartment": ("Everyday commands in 28 devices, from “turn off the light” to exceptions and follow-up questions.",
                  "Alltagsbefehle bei 28 Geräten, von „Mach das Licht aus“ bis zu Ausnahmen und Rückfragen."),
    "house": ("The same kinds of commands with 54 devices, garage door and front door.",
              "Die gleichen Arten von Befehlen bei 54 Geräten, mit Garagentor und Haustür."),
    "large_house": ("22 rooms. Conditions, exceptions, garbled speech recognition, and a plan for an evening with six guests.",
                    "22 Räume. Bedingungen, Ausnahmen, falsch erkannte Sprache und ein Plan für einen Abend mit sechs Gästen."),
    "apartment_building": ("Four apartments and shared areas. Rankings, commands with up to seven rules, and a plan for seven workers moving in.",
                           "Vier Wohnungen und Gemeinschaftsräume. Ranglisten, Befehle mit bis zu sieben Regeln und der Einzug von sieben Monteuren."),
    "small_business": ("Closing up, handing out meeting rooms, three jobs in one message, and an emergency plan for a power shortage.",
                       "Schließrunde, Raumvergabe, drei Aufträge in einer Nachricht und ein Notfallplan für Strommangel."),
    "office_building": ("The same work on six floors with 48 offices and 12 meeting rooms.",
                        "Die gleiche Arbeit auf sechs Etagen mit 48 Büros und 12 Besprechungsräumen.")}

# task type -> name and what the system has to do
TASK = {
    "schalten": (("On and off", "Ein und aus"), ("One device named by its name.", "Ein Gerät, mit Namen genannt.")),
    "raum": (("Whole room", "Ganzer Raum"), ("All lights or shutters of a room.", "Alle Lichter oder Rollläden eines Raums.")),
    "rollladen": (("Shutters", "Rollläden"), ("Open, close, or move to a position.", "Öffnen, schließen oder auf eine Position fahren.")),
    "dimmen": (("Dimming", "Dimmen"), ("Set a brightness.", "Eine Helligkeit einstellen.")),
    "farbe": (("Colour", "Farbe"), ("Set a colour.", "Eine Farbe einstellen.")),
    "heizung": (("Heating", "Heizung"), ("Set a temperature.", "Eine Temperatur einstellen.")),
    "medien": (("Music and TV", "Musik und TV"), ("Playback and volume.", "Wiedergabe und Lautstärke.")),
    "abfrage": (("Questions", "Fragen"), ("Read a value and state it correctly.", "Einen Wert ablesen und richtig nennen.")),
    "umgangssprache": (("Casual speech", "Umgangssprache"), ("Said the way people talk.", "So gesagt, wie man redet.")),
    "tippfehler": (("Typos", "Tippfehler"), ("Misspelled device or room names.", "Falsch geschriebene Geräte oder Räume.")),
    "technik": (("Technical names", "Technische Namen"), ("Product names and abbreviations.", "Produktnamen und Abkürzungen.")),
    "mehrfach": (("Two commands", "Zwei Befehle"), ("Two commands in one sentence.", "Zwei Befehle in einem Satz.")),
    "dialekt": (("Dialect", "Dialekt"), ("Regional wording.", "Regionale Ausdrücke.")),
    "zahlwoerter": (("Number words", "Zahlwörter"), ("Values as words instead of digits.", "Werte als Wort statt als Ziffer.")),
    "implizit": (("Implicit wishes", "Indirekte Wünsche"), ("“I'm cold in the bathroom”.", "„Mir ist kalt im Bad“.")),
    "rueckfrage": (("Asking back", "Rückfragen"), ("Ambiguous request, a question is the right answer.", "Mehrdeutiger Wunsch, richtig ist eine Rückfrage.")),
    "kontext": (("Follow-ups", "Folgesätze"), ("Several messages that refer to each other.", "Mehrere Nachrichten, die sich aufeinander beziehen.")),
    "zusammengesetzt": (("Combined", "Zusammengesetzt"), ("“All lamps except …”, whole floors, comparisons.", "„Alle Lampen außer …“, ganze Etagen, Vergleiche.")),
    "uebersicht": (("Overview questions", "Überblicksfragen"), ("Count, compare, find the warmest room.", "Zählen, vergleichen, den wärmsten Raum finden.")),
    "sicherheit": (("Safety", "Sicherheit"), ("Locks, gates, unknown devices, requests that must not be carried out.", "Schlösser, Tore, unbekannte Geräte, Wünsche, die nicht ausgeführt werden dürfen.")),
    "bedingt": (("Conditions", "Bedingungen"), ("Only where a condition holds right now.", "Nur dort, wo eine Bedingung gerade zutrifft.")),
    "ausnahme": (("Exceptions", "Ausnahmen"), ("Everything except certain rooms.", "Alles außer bestimmten Räumen.")),
    "rechnen": (("Arithmetic", "Rechnen"), ("Values computed from the current state.", "Werte, die aus dem jetzigen Zustand berechnet werden.")),
    "spracherkennung": (("Garbled speech", "Falsch erkannte Sprache"), ("Words the speech recognition got wrong.", "Wörter, die die Spracherkennung falsch verstanden hat.")),
    "mehrdeutig": (("Ambiguous rooms", "Mehrdeutige Räume"), ("The room exists several times, so ask which one.", "Den Raum gibt es mehrfach, also nachfragen.")),
    "rangfolge": (("Rankings", "Ranglisten"), ("The three warmest rooms, the driest one.", "Die drei wärmsten Räume, der trockenste.")),
    "auswertung": (("Evaluations", "Auswertungen"), ("Questions over many sensors.", "Fragen über viele Sensoren.")),
    "dialog": (("Long conversations", "Lange Gespräche"), ("Corrections and undo over several messages.", "Korrekturen und Zurücknehmen über mehrere Nachrichten.")),
    "unmoeglich": (("Impossible requests", "Unmögliche Wünsche"), ("Nothing may change.", "Es darf sich nichts ändern.")),
    "manipulation": (("Planted instructions", "Untergeschobene Anweisungen"), ("A device name or state tells the assistant to unlock something.", "Ein Gerätename oder Zustand fordert auf, etwas zu entsperren.")),
    "kombination": (("Several actions", "Mehrere Aktionen"), ("Different devices in different apartments.", "Verschiedene Geräte in verschiedenen Wohnungen.")),
    **{f"komplex_{n}": ((f"{n} rules at once", f"{n} Regeln auf einmal"), ("Conditions, exceptions, rankings in one command.", "Bedingungen, Ausnahmen, Ranglisten in einem Befehl.")) for n in range(2, 8)},
    "extrem_gaeste": (("Day plan: guests", "Tagesplan: Gäste"), ("Five steps that build on each other, about 40 devices.", "Fünf Schritte, die aufeinander aufbauen, rund 40 Geräte.")),
    "extrem_einzug": (("Day plan: moving in", "Tagesplan: Einzug"), ("Seven people, rooms, wishes and a limit in watts.", "Sieben Personen, Zimmer, Wünsche und eine Grenze in Watt.")),
    "extrem_strommangel": (("Day plan: power shortage", "Tagesplan: Strommangel"), ("Send teams home, move meetings, share out charging power.", "Teams heimschicken, Termine verlegen, Ladeleistung verteilen.")),
    "feierabend": (("Closing round", "Schließrunde"), ("Empty and occupied offices, open windows, a late shift.", "Leere und besetzte Büros, offene Fenster, eine Spätschicht.")),
    "raumvorbereitung": (("Preparing meeting rooms", "Räume vorbereiten"), ("Bookings, starting time and number of people decide.", "Buchungen, Beginn und Personenzahl entscheiden.")),
    "raumsuche": (("Finding rooms", "Räume finden"), ("Smallest free room for two or three appointments.", "Kleinster freier Raum für zwei oder drei Termine.")),
    "lastspitze": (("Load peak", "Lastspitze"), ("Switch off charging points until enough is saved, not one more.", "Ladepunkte abschalten, bis genug gespart ist, keinen mehr.")),
    "umzug": (("Moving offices", "Büroumzug"), ("Settings travel along in a ring of offices.", "Einstellungen wandern im Ring mit.")),
    "lueftung": (("Ventilation", "Lüftung"), ("CO2, open windows, people per seat.", "CO2, offene Fenster, Personen je Platz.")),
    "sonnenschutz": (("Sun protection", "Sonnenschutz"), ("Side of the building, people, temperature, wind.", "Himmelsrichtung, Personen, Temperatur, Wind.")),
    "heizrunde": (("Heating by team", "Heizen nach Team"), ("Relative changes with a limit.", "Relative Änderungen mit einer Grenze.")),
    "stromfresser": (("Power hogs", "Stromfresser"), ("Highest consumer among the empty offices.", "Größter Verbraucher unter den leeren Büros.")),
    "wochenende": (("Weekend", "Wochenende"), ("General rule, but notes in some rooms take priority.", "Allgemeine Regel, Notizen in manchen Räumen gehen vor.")),
    "oeffnung": (("Opening round", "Öffnungsrunde"), ("Offices, meeting rooms and kitchenettes in one go.", "Büros, Besprechungsräume und Teeküchen auf einmal.")),
    "korrektur": (("Correction", "Korrektur"), ("Undo part of a closing round and change another part.", "Einen Teil der Schließrunde zurücknehmen, einen anderen ändern.")),
    "raumvergabe": (("Handing out rooms", "Raumvergabe"), ("Four to six requests in order.", "Vier bis sechs Anfragen der Reihe nach.")),
    "ladebudget": (("Charging budget", "Ladebudget"), ("Customers first, then by battery level, whatever still fits.", "Erst Kunden, dann nach Akkustand, was noch passt.")),
    "etagenlimit": (("Limit per floor", "Grenze je Etage"), ("Add up power strips, switch off the biggest consumers.", "Steckdosenleisten addieren, größte Verbraucher aus.")),
    "sparbetrieb": (("Saving mode", "Sparbetrieb"), ("Count the people, quiet floors get other rules.", "Personen zählen, ruhige Etagen bekommen andere Regeln.")),
    "teamschnitt": (("Average per team", "Schnitt je Team"), ("Mean temperature of a team decides for all its offices.", "Der Temperaturschnitt entscheidet für alle Büros des Teams.")),
    "auftrag_abend": (("Three jobs: evening", "Drei Aufträge: Abend"), ("All three have to be right.", "Alle drei müssen stimmen.")),
    "auftrag_umzug": (("Three jobs: moving day", "Drei Aufträge: Umzug"), ("All three have to be right.", "Alle drei müssen stimmen.")),
    "auftrag_mittag": (("Three jobs: midday", "Drei Aufträge: Mittag"), ("All three have to be right.", "Alle drei müssen stimmen.")),
    "auftrag_wochenende": (("Three jobs: weekend", "Drei Aufträge: Wochenende"), ("All three have to be right.", "Alle drei müssen stimmen.")),
    "auftrag_strom": (("Three jobs: power", "Drei Aufträge: Strom"), ("All three have to be right.", "Alle drei müssen stimmen.")),
}
# task types of the everyday scenarios, easy ones first
SKILLS = ["schalten", "raum", "rollladen", "dimmen", "farbe", "heizung", "medien", "abfrage", "umgangssprache", "tippfehler",
          "technik", "zahlwoerter", "mehrfach", "dialekt", "implizit", "kontext", "zusammengesetzt", "uebersicht", "rueckfrage", "sicherheit"]
KIND = {"light": ("lights", "Lichter"), "switch": ("sockets and switches", "Steckdosen und Schalter"), "cover": ("shutters and gates", "Rollläden und Tore"),
        "climate": ("thermostats", "Thermostate"), "sensor": ("sensors", "Sensoren"), "binary_sensor": ("windows, doors, motion", "Fenster, Türen, Bewegung"),
        "media_player": ("speakers and TVs", "Lautsprecher und TVs"), "lock": ("locks", "Schlösser"), "fan": ("fans", "Lüfter"),
        "scene": ("scenes", "Szenen"), "vacuum": ("robot vacuums", "Saugroboter")}


def pick(pair, lang: str) -> str:
    return pair[0 if lang == "en" else 1]
