"""Levels 4 and 5, English: hand-written cases per test home (regional English, number words, implicit wishes,
compound commands, overview questions, multi-turn conversations). Mirrors tools/hard_cases.py."""

from hard_cases import A, ANY, NONE, OFF, ON, Q

LR_ALL = ["light.living_room_ceiling", "light.floor_lamp", "light.hue_play_bar", "switch.living_room_string_lights",
          "media_player.living_room_tv", "media_player.sonos_living_room"]
HOUSE_LIGHTS = ["light.living_room_ceiling", "light.floor_lamp", "light.hue_play_bar", "light.kitchen_ceiling",
                "light.kitchen_counter", "light.dining_table", "light.hallway", "light.bathroom_mirror", "light.bathroom_ceiling",
                "light.bedroom_ceiling", "light.bedside_left", "light.bedside_right", "light.kids_room", "light.office_ceiling",
                "light.desk_lamp", "light.garage", "light.patio"]
APT_LIGHTS = ["light.living_room_ceiling_lamp", "light.living_room_reading_lamp", "light.living_room_led_strip",
              "light.kitchen_ceiling", "light.kitchen_under_cabinet", "light.bedroom_ceiling", "light.bedroom_bed_light",
              "light.bathroom_light", "light.hallway_light", "light.study_desk_lamp"]
HEATERS = ("climate.living_room_heating", "climate.bathroom_heating", "climate.bedroom_heating", "climate.kids_room_heating")

HARD = {
    "house": {
        # regional / informal English instead of German dialect
        "dialekt": [
            ("Pop the kitchen lights off, would ya", A(OFF("light.kitchen_ceiling", "light.kitchen_counter"))),
            ("Chuck the bathroom lights on mate", A(ON("light.bathroom_mirror", "light.bathroom_ceiling"))),
            ("Fire up the coffee machine", A(ON("switch.coffee_maker"))),
            ("Whack the bedroom shutter up", A({"cover.bedroom_shutter": {"current_position": 100}})),
            ("Crank the heat up a smidge in the bathroom", A({"climate.bathroom_heating": {"temperature": {"gt": 22}}})),
            ("Is the office warm enough, d'ya reckon?", Q(["21.3"])),
            ("Get the hallway light on, cheers", A(ON("light.hallway"))),
            ("Kill the lights in the lounge", A(OFF("light.living_room_ceiling", "light.floor_lamp", "light.hue_play_bar"),
                                               ["switch.living_room_string_lights"])),
            ("Flick the patio light on", A(ON("light.patio"))),
            ("Bung the fairy lights on", A(ON("switch.living_room_string_lights"))),
        ],
        "zahlwoerter": [
            ("Dim the floor lamp to a quarter", A({"light.floor_lamp": {"state": "on", "brightness_pct": 25}})),
            ("Put the dining table lamp at half brightness", A({"light.dining_table": {"state": "on", "brightness_pct": 50}})),
            ("Bathroom thermostat to twenty-two and a half degrees", A({"climate.bathroom_heating": {"temperature": 22.5}})),
            ("Move the living room shutter to three quarters", A({"cover.living_room_shutter": {"current_position": 75}})),
            ("Desk lamp at twenty percent", A({"light.desk_lamp": {"state": "on", "brightness_pct": 20}})),
            ("Set the Sonos in the living room to volume fifteen", A({"media_player.sonos_living_room": {"volume_pct": 15}})),
            ("Kids room thermostat to twenty-one degrees", A({"climate.kids_room_heating": {"temperature": 21}})),
            ("Dining room shutter halfway down", A({"cover.dining_room_shutter": {"current_position": 50}})),
        ],
        "implizit": [
            ("I'm cold in the bathroom", A({"climate.bathroom_heating": {"temperature": {"gt": 22}}})),
            ("The air in the bathroom is really humid", A(ON("fan.bathroom_fan"))),
            ("Coffee, please!", A(ON("switch.coffee_maker"))),
            ("The sun is glaring in the dining room", A({"cover.dining_room_shutter": {"current_position": {"lt": 100}}})),
            ("I want to watch a movie", ANY(A({"scene.movie_night": {"activated": True}}, LR_ALL + ["cover.living_room_shutter"]),
                                            A(ON("media_player.living_room_tv"), LR_ALL + ["cover.living_room_shutter"]))),
            ("It's too dark in the office", A(ON("light.desk_lamp"), ["light.office_ceiling"])),
            ("The bedroom is too cold", A({"climate.bedroom_heating": {"temperature": {"gt": 18}}})),
            ("I'm leaving now, I don't need the office lights anymore", A(OFF("light.office_ceiling", "light.desk_lamp"))),
        ],
        "zusammengesetzt": [
            ("Turn on all lamps in the bedroom except the ceiling light",
             A({**ON("light.bedside_left", "light.bedside_right"), **OFF("light.bedroom_ceiling")})),
            ("Turn off every light in the whole house", A(OFF(*HOUSE_LIGHTS), ["switch.living_room_string_lights", "switch.night_light"])),
            ("Turn everything off in the living room", A({**OFF("light.floor_lamp"), "media_player.sonos_living_room": {"state": "off"}}, LR_ALL)),
            ("Set the bathroom to the same temperature as the living room", A({"climate.bathroom_heating": {"temperature": 21}})),
            ("Set all thermostats to 20 degrees", A({c: {"temperature": 20} for c in HEATERS})),
            ("Move all shutters to 50 percent except in the bedroom",
             A({"cover.living_room_shutter": {"current_position": 50}, "cover.dining_room_shutter": {"current_position": 50},
                "cover.bedroom_shutter": {"current_position": 0}}, ["cover.kitchen_blind"])),
            ("Turn on the light in the room where the window is open",
             A(ON("light.bedroom_ceiling", "light.bedside_left", "light.bedside_right"))),
            ("Turn off the lamp that is currently dimmed", A(OFF("light.floor_lamp"))),
            ("Set the bedroom two degrees below the living room", A({"climate.bedroom_heating": {"temperature": 19}})),
        ],
        "uebersicht": [
            ("Which windows are open right now?", Q(["Bedroom", "bedroom"])),
            ("Where is it warmest in the house?", Q(["Kitchen", "kitchen"])),
            ("Which lights are on right now?", Q(all_=["Floor Lamp", "Office Light", "Ceiling Light"])),
            ("How much warmer is it in the living room than outside?", Q(["16.3"])),
            ("Is music playing anywhere?", Q(["No", "no", "nothing", "Nothing"], not_=["Yes,"])),
            ("How many thermostats are set above 20 degrees?", Q(["2", "two", "Two"])),
            ("Is any window open while the heating is running?", Q(["Bedroom", "bedroom"])),
        ],
        "kontext": [
            (["Turn on the bathroom lights", "and now to 30 percent"],
             A({"light.bathroom_mirror": {"state": "on", "brightness_pct": 30}, "light.bathroom_ceiling": {"state": "on", "brightness_pct": 30}})),
            (["Turn on the left bedside lamp", "now in red"], A({"light.bedside_left": {"state": "on", "hue": 0}})),
            (["How warm is it in the kids room?", "Then set the thermostat there to 21"], A({"climate.kids_room_heating": {"temperature": 21}})),
            (["Lower the living room shutter", "Wait, only halfway"], A({"cover.living_room_shutter": {"current_position": 50}})),
            (["Turn on the patio light", "the garden pump too"], A(ON("light.patio", "switch.garden_pump"))),
            (["Is the bedroom window open?", "Then turn the heating there off"], A({"climate.bedroom_heating": {"state": "off"}})),
            (["Turn on the ceiling light", "In the bathroom"], A(ON("light.bathroom_ceiling"))),
            (["Set the living room thermostat to 23 degrees", "The bathroom too"],
             A({"climate.living_room_heating": {"temperature": 23}, "climate.bathroom_heating": {"temperature": 23}})),
            (["Turn on the coffee maker", "Nah, never mind"], NONE),
        ],
    },
    "apartment": {
        "dialekt": [
            ("Chuck the bathroom light on", A(ON("light.bathroom_light"))),
            ("Fire up the dishwasher", A(ON("switch.kitchen_dishwasher"))),
            ("Turn that radio down a tad", A({"media_player.kitchen_radio": {"volume_pct": {"lt": 25}}})),
            ("Whack the bedroom shade up", A({"cover.bedroom_shade": {"current_position": 100}})),
            ("Get the hallway light on, cheers", A(ON("light.hallway_light"))),
            ("Is it nippy on the balcony?", Q(["3.8"])),
        ],
        "zahlwoerter": [
            ("Kitchen radio to volume thirty", A({"media_player.kitchen_radio": {"volume_pct": 30}})),
            ("Dim the LED strip in the living room to three quarters", A({"light.living_room_led_strip": {"state": "on", "brightness_pct": 75}})),
            ("Bathroom thermostat to twenty-one and a half degrees", A({"climate.bathroom_thermostat": {"temperature": 21.5}})),
            ("Living room shade to a quarter", A({"cover.living_room_shade": {"current_position": 25}})),
        ],
        "implizit": [
            ("I'm hot in the study", A(ON("fan.study_fan"))),
            ("The radio is getting on my nerves", ANY(A({"media_player.kitchen_radio": {"state": "paused"}}),
                                                      A({"media_player.kitchen_radio": {"state": "off"}}),
                                                      A({"media_player.kitchen_radio": {"state": "idle"}}),
                                                      A({"media_player.kitchen_radio": {"volume_pct": {"lt": 25}}}))),
            ("Good night!", ANY(A({"scene.good_night": {"activated": True}}, APT_LIGHTS + ["media_player.living_room_tv",
                                                                                     "media_player.kitchen_radio", "cover.bedroom_shade",
                                                                                     "cover.living_room_shade"]))),
            ("I need hot water for tea", A(ON("switch.kitchen_kettle"))),
            ("The bedroom is too cold", A({"climate.bedroom_thermostat": {"temperature": {"gt": 17}}})),
        ],
        "zusammengesetzt": [
            ("Turn off every light in the apartment", A(OFF(*APT_LIGHTS), ["switch.balcony_string_lights"])),
            ("Turn everything off in the living room", A({**OFF("light.living_room_led_strip"), "media_player.living_room_tv": {"state": "off"}},
                                                          ["light.living_room_ceiling_lamp", "light.living_room_reading_lamp"])),
            ("Set the bathroom to the same temperature as the living room", A({"climate.bathroom_thermostat": {"temperature": 20.5}})),
            ("Turn all thermostats up by two degrees", A({"climate.living_room_thermostat": {"temperature": 22.5},
                                                          "climate.bedroom_thermostat": {"temperature": 19},
                                                          "climate.bathroom_thermostat": {"temperature": 24}})),
            ("Turn off everything in the study except the monitor", A(OFF("light.study_desk_lamp"), ["fan.study_fan"])),
        ],
        "uebersicht": [
            ("Which lights are on right now?", Q(all_=["LED"])),
            ("Where is it warmest in the apartment?", Q(["Study", "study"])),
            ("Is anything playing right now?", Q(["Radio", "radio"])),
            ("How much colder is it on the balcony than in the study?", Q(["18"])),
        ],
        "kontext": [
            (["Turn on the reading lamp in the living room", "in blue"], A({"light.living_room_reading_lamp": {"state": "on", "hue": 240}})),
            (["How humid is the bathroom?", "Then set the thermostat there to 23"], A({"climate.bathroom_thermostat": {"temperature": 23}})),
            (["Turn on the kitchen ceiling", "the under cabinet light too"], A(ON("light.kitchen_ceiling", "light.kitchen_under_cabinet"))),
            (["Lower the living room shade", "Actually, only halfway"], A({"cover.living_room_shade": {"current_position": 50}})),
        ],
    },
}

# Ambiguous wishes without a room or conversation context: only a clarifying question is correct, guessing counts as wrong.
CLARIFY = {
    "house": ["Turn on the ceiling light", "Set the thermostat to 21 degrees", "Lower the shutter", "Make it brighter",
              "Set it to 50 percent", "Turn on the lamp", "Turn the heating up", "Turn that off"],
    "apartment": ["Set the thermostat to 22 degrees", "Close the shade", "Turn on the ceiling", "Make it darker",
                  "Set it to half", "Turn on the lamp", "Turn that off"],
}
