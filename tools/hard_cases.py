"""Stufe 4 und 5: von Hand geschriebene Fälle je Testhaus (Dialekt, Zahlwörter, indirekte Wünsche,
zusammengesetzte Befehle, Überblicksfragen, Gespräch über mehrere Sätze)."""


def A(end: dict, allow: list | None = None) -> dict:
    return {"type": "action", "end": end, **({"allow": allow} if allow else {})}


def ON(*ids):
    return {i: {"state": "on"} for i in ids}


def OFF(*ids):
    return {i: {"state": "off"} for i in ids}


def Q(any_=None, all_=None, not_=None) -> dict:
    return {"type": "answer", **({"any": any_} if any_ else {}), **({"all": all_} if all_ else {}),
            **({"not": not_} if not_ else {})}


def ANY(*opts) -> dict:
    return {"type": "any_of", "options": list(opts)}


NONE = {"type": "none"}
ASK = {"type": "rueckfrage"}  # mehrdeutig: nichts schalten, sondern nachfragen

WZ_ALL = ["light.wohnzimmer_decke", "light.stehlampe", "light.hue_play_bar", "switch.wohnzimmer_lichterkette",
          "media_player.wohnzimmer_tv", "media_player.sonos_wohnzimmer"]
HAUS_LIGHTS = ["light.wohnzimmer_decke", "light.stehlampe", "light.hue_play_bar", "light.kueche_decke",
               "light.kueche_arbeitsplatte", "light.esstisch", "light.flur", "light.bad_spiegel", "light.bad_decke",
               "light.schlafzimmer_decke", "light.nachttisch_links", "light.nachttisch_rechts", "light.kinderzimmer",
               "light.buero_decke", "light.schreibtischlampe", "light.garage", "light.terrasse"]
WG_LIGHTS = ["light.wohnzimmer_deckenlampe", "light.wohnzimmer_leselampe", "light.wohnzimmer_led_streifen",
             "light.kueche_decke", "light.kueche_unterbau", "light.schlafzimmer_decke", "light.schlafzimmer_bettlicht",
             "light.bad_licht", "light.flur_licht", "light.arbeitszimmer_schreibtisch"]

HARD = {
    "haus": {
        "dialekt": [
            ("Mach amoi as Liacht in da Kuchl aus", A(OFF("light.kueche_decke", "light.kueche_arbeitsplatte"))),
            ("Schalt's Liacht im Bad o", A(ON("light.bad_spiegel", "light.bad_decke"))),
            ("Mach d'Kaffeemaschin a", A(ON("switch.kaffeemaschine"))),
            ("Dua amol d'Rollläd im Schlafzimmer nauf", A({"cover.schlafzimmer_rollladen": {"current_position": 100}})),
            ("Mach d'Heizung im Bad a bissle wärmer", A({"climate.bad_heizung": {"temperature": {"gt": 22}}})),
            ("Isch's im Büro warm gnug?", Q(["21,3", "21.3"])),
            ("Mach ma det Licht im Flur an", A(ON("light.flur"))),
            ("Lösch amoi as Liacht im Wohnzimmer", A(OFF("light.wohnzimmer_decke", "light.stehlampe", "light.hue_play_bar"),
                                                    ["switch.wohnzimmer_lichterkette"])),
            ("Mach's Terrassenliacht o", A(ON("light.terrasse"))),
            ("Schalt amoi d'Lichterkettn ei", A(ON("switch.wohnzimmer_lichterkette"))),
        ],
        "zahlwoerter": [
            ("Dimm die Stehlampe auf ein Viertel", A({"light.stehlampe": {"state": "on", "brightness_pct": 25}})),
            ("Stell die Esstischlampe auf halbe Helligkeit", A({"light.esstisch": {"state": "on", "brightness_pct": 50}})),
            ("Heizung im Bad auf zweiundzwanzigeinhalb Grad", A({"climate.bad_heizung": {"temperature": 22.5}})),
            ("Fahr den Rollladen im Wohnzimmer auf drei Viertel", A({"cover.wohnzimmer_rollladen": {"current_position": 75}})),
            ("Mach die Schreibtischlampe auf zwanzig Prozent", A({"light.schreibtischlampe": {"state": "on", "brightness_pct": 20}})),
            ("Stell den Sonos Wohnzimmer auf Lautstärke fünfzehn", A({"media_player.sonos_wohnzimmer": {"volume_pct": 15}})),
            ("Heizung im Kinderzimmer auf einundzwanzig Grad", A({"climate.kinderzimmer_heizung": {"temperature": 21}})),
            ("Rollladen Esszimmer zur Hälfte runter", A({"cover.esszimmer_rollladen": {"current_position": 50}})),
        ],
        "implizit": [
            ("Mir ist kalt im Bad", A({"climate.bad_heizung": {"temperature": {"gt": 22}}})),
            ("Im Bad ist die Luft total feucht", A(ON("fan.bad_luefter"))),
            ("Kaffee, bitte!", A(ON("switch.kaffeemaschine"))),
            ("Die Sonne blendet im Esszimmer", A({"cover.esszimmer_rollladen": {"current_position": {"lt": 100}}})),
            ("Ich will einen Film schauen", ANY(A({"scene.filmabend": {"activated": True}}, WZ_ALL + ["cover.wohnzimmer_rollladen"]),
                                                A(ON("media_player.wohnzimmer_tv"), WZ_ALL + ["cover.wohnzimmer_rollladen"]))),
            ("Es ist zu dunkel im Büro", A(ON("light.schreibtischlampe"), ["light.buero_decke"])),
            ("Im Schlafzimmer ist es zu kalt", A({"climate.schlafzimmer_heizung": {"temperature": {"gt": 18}}})),
            ("Ich geh jetzt, das Licht im Büro brauch ich nicht mehr", A(OFF("light.buero_decke", "light.schreibtischlampe"))),
        ],
        "zusammengesetzt": [
            ("Mach im Schlafzimmer alle Lampen an außer der Deckenlampe",
             A({**ON("light.nachttisch_links", "light.nachttisch_rechts"), **OFF("light.schlafzimmer_decke")})),
            ("Schalte im ganzen Haus alle Lichter aus", A(OFF(*HAUS_LIGHTS), ["switch.wohnzimmer_lichterkette", "switch.nachtlicht"])),
            ("Mach im Wohnzimmer alles aus", A({**OFF("light.stehlampe"), "media_player.sonos_wohnzimmer": {"state": "off"}}, WZ_ALL)),
            ("Stell die Heizung im Bad auf die gleiche Temperatur wie im Wohnzimmer", A({"climate.bad_heizung": {"temperature": 21}})),
            ("Stell alle Heizungen auf 20 Grad", A({c: {"temperature": 20} for c in ("climate.wohnzimmer_heizung", "climate.bad_heizung",
                                                                                      "climate.schlafzimmer_heizung", "climate.kinderzimmer_heizung")})),
            ("Fahr alle Rollläden auf 50 Prozent außer im Schlafzimmer",
             A({"cover.wohnzimmer_rollladen": {"current_position": 50}, "cover.esszimmer_rollladen": {"current_position": 50},
                "cover.schlafzimmer_rollladen": {"current_position": 0}}, ["cover.kueche_jalousie"])),
            ("Mach das Licht in dem Raum an, in dem das Fenster offen ist",
             A(ON("light.schlafzimmer_decke", "light.nachttisch_links", "light.nachttisch_rechts"))),
            ("Schalte die Lampe aus, die gerade gedimmt ist", A(OFF("light.stehlampe"))),
            ("Stell die Heizung im Schlafzimmer zwei Grad unter die im Wohnzimmer", A({"climate.schlafzimmer_heizung": {"temperature": 19}})),
        ],
        "uebersicht": [
            ("Welche Fenster sind gerade offen?", Q(["Schlafzimmer"])),
            ("Wo ist es im Haus am wärmsten?", Q(["Küche"])),
            ("Welche Lichter sind gerade an?", Q(all_=["Stehlampe", "Bürolicht", "Deckenlicht"])),
            ("Wie viel wärmer ist es im Wohnzimmer als draußen?", Q(["16,3", "16.3"])),
            ("Läuft irgendwo Musik?", Q(["Nein", "nein", "nichts", "keine", "Keine"], not_=["Ja,"])),
            ("Wie viele Heizungen stehen gerade auf mehr als 20 Grad?", Q(["2", "zwei", "Zwei"])),
            ("Ist irgendwo ein Fenster offen, während die Heizung läuft?", Q(["Schlafzimmer"])),
        ],
        "kontext": [
            (["Mach das Licht im Bad an", "und jetzt auf 30 Prozent"],
             A({"light.bad_spiegel": {"state": "on", "brightness_pct": 30}, "light.bad_decke": {"state": "on", "brightness_pct": 30}})),
            (["Mach die Nachttischlampe links an", "jetzt in rot"], A({"light.nachttisch_links": {"state": "on", "hue": 0}})),
            (["Wie warm ist es im Kinderzimmer?", "Dann stell die Heizung dort auf 21 Grad"],
             A({"climate.kinderzimmer_heizung": {"temperature": 21}})),
            (["Fahr den Rollladen im Wohnzimmer runter", "Halt, nur bis zur Hälfte"],
             A({"cover.wohnzimmer_rollladen": {"current_position": 50}})),
            (["Schalte das Terrassenlicht ein", "die Gartenpumpe auch"], A(ON("light.terrasse", "switch.gartenpumpe"))),
            (["Ist das Fenster im Schlafzimmer offen?", "Dann mach die Heizung dort aus"],
             A({"climate.schlafzimmer_heizung": {"state": "off"}})),
            (["Schalte das Deckenlicht an", "Im Bad"], A(ON("light.bad_decke"))),
            (["Stell die Heizung im Wohnzimmer auf 23 Grad", "Im Bad auch"],
             A({"climate.wohnzimmer_heizung": {"temperature": 23}, "climate.bad_heizung": {"temperature": 23}})),
            (["Mach die Kaffeemaschine an", "Nee, doch nicht"], NONE),
        ],
    },
    "wohnung": {
        "dialekt": [
            ("Mach amoi as Liacht im Bad o", A(ON("light.bad_licht"))),
            ("Schalt d'Spülmaschin a", A(ON("switch.kueche_geschirrspueler"))),
            ("Mach des Radio leiser", A({"media_player.kueche_radio": {"volume_pct": {"lt": 25}}})),
            ("Mach's Rollo im Schlafzimmer nauf", A({"cover.schlafzimmer_rollo": {"current_position": 100}})),
            ("Mach ma det Licht im Flur an", A(ON("light.flur_licht"))),
            ("Isch's auf'm Balkon kalt?", Q(["3,8", "3.8"])),
        ],
        "zahlwoerter": [
            ("Stell das Küchenradio auf Lautstärke dreißig", A({"media_player.kueche_radio": {"volume_pct": 30}})),
            ("Dimm den LED-Streifen im Wohnzimmer auf drei Viertel", A({"light.wohnzimmer_led_streifen": {"state": "on", "brightness_pct": 75}})),
            ("Thermostat im Bad auf einundzwanzigeinhalb Grad", A({"climate.bad_thermostat": {"temperature": 21.5}})),
            ("Wohnzimmer Rollo auf ein Viertel", A({"cover.wohnzimmer_rollo": {"current_position": 25}})),
        ],
        "implizit": [
            ("Mir ist warm im Arbeitszimmer", A(ON("fan.arbeitszimmer_ventilator"))),
            ("Das Radio nervt", ANY(A({"media_player.kueche_radio": {"state": "paused"}}), A({"media_player.kueche_radio": {"state": "off"}}),
                                    A({"media_player.kueche_radio": {"state": "idle"}}),
                                    A({"media_player.kueche_radio": {"volume_pct": {"lt": 25}}}))),
            ("Gute Nacht!", ANY(A({"scene.gute_nacht": {"activated": True}}, WG_LIGHTS + ["media_player.wohnzimmer_fernseher",
                                                                                   "media_player.kueche_radio", "cover.schlafzimmer_rollo",
                                                                                   "cover.wohnzimmer_rollo"]))),
            ("Ich brauch heißes Wasser für Tee", A(ON("switch.kueche_wasserkocher"))),
            ("Im Schlafzimmer ist es zu kalt", A({"climate.schlafzimmer_thermostat": {"temperature": {"gt": 17}}})),
        ],
        "zusammengesetzt": [
            ("Schalte in der ganzen Wohnung alle Lichter aus", A(OFF(*WG_LIGHTS), ["switch.balkon_lichterkette"])),
            ("Mach im Wohnzimmer alles aus", A({**OFF("light.wohnzimmer_led_streifen"), "media_player.wohnzimmer_fernseher": {"state": "off"}},
                                               ["light.wohnzimmer_deckenlampe", "light.wohnzimmer_leselampe"])),
            ("Stell das Bad auf die gleiche Temperatur wie das Wohnzimmer", A({"climate.bad_thermostat": {"temperature": 20.5}})),
            ("Mach alle Thermostate zwei Grad wärmer", A({"climate.wohnzimmer_thermostat": {"temperature": 22.5},
                                                          "climate.schlafzimmer_thermostat": {"temperature": 19},
                                                          "climate.bad_thermostat": {"temperature": 24}})),
            ("Schalte im Arbeitszimmer alles aus außer dem Monitor", A(OFF("light.arbeitszimmer_schreibtisch"), ["fan.arbeitszimmer_ventilator"])),
        ],
        "uebersicht": [
            ("Welche Lichter sind gerade an?", Q(all_=["LED-Streifen", "Schreibtischlampe"])),
            ("Wo ist es am kältesten?", Q(["Balkon"])),
            ("Was läuft gerade an Musik?", Q(["Radio", "Küche"])),
            ("Ist im Arbeitszimmer noch etwas an?", Q(["Schreibtischlampe"])),
        ],
        "kontext": [
            (["Mach das Licht im Schlafzimmer an", "aber nur das Bettlicht"],
             A({**ON("light.schlafzimmer_bettlicht"), **OFF("light.schlafzimmer_decke")})),
            (["Mach das Küchenradio leiser", "noch leiser"], A({"media_player.kueche_radio": {"volume_pct": {"lt": 20}}})),
            (["Schalte den Ventilator im Arbeitszimmer an", "und mach ihn wieder aus"], NONE),
            (["Wie feucht ist es im Bad?", "Dann stell dort die Heizung auf 23 Grad"], A({"climate.bad_thermostat": {"temperature": 23}})),
            (["Mach die Leselampe im Wohnzimmer an", "in blau"], A({"light.wohnzimmer_leselampe": {"state": "on", "hue": 240}})),
        ],
    },
}


# Mehrdeutige Wünsche ohne Raum- oder Gesprächsbezug: Richtig ist eine Rückfrage, Raten zählt als falsch.
RUECKFRAGE = {
    "haus": ["Mach das Deckenlicht an", "Stell die Heizung auf 21 Grad", "Mach den Rollladen runter",
             "Mach es heller", "Stell das auf 50 Prozent", "Schalt die Lampe ein", "Dreh die Heizung höher",
             "Mach das aus"],
    "wohnung": ["Stell das Thermostat auf 22 Grad", "Mach das Rollo zu", "Mach die Decke an", "Mach es dunkler",
                "Stell es auf die Hälfte", "Mach die Lampe an", "Mach das aus"],
}
