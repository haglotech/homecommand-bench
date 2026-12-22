# HomeCommand Bench – Specification (version 2.1)

This document defines the parts of the benchmark that are independent of any smart-home platform, so the
same test sets can run on Home Assistant, openHAB, ioBroker, Homey, SmartThings, a Matter controller or a
plain simulator.

## Test home

A test home (`homes/<lang>/<name>.yaml`) lists areas and devices:

```yaml
name: House
areas: [Living Room, Kitchen, ...]
entities:
  - {id: light.floor_lamp, name: Floor Lamp, area: Living Room, state: on, brightness: 60, color: true}
  - {id: cover.living_room_shutter, name: Living Room Shutter, area: Living Room, position: 100, device_class: shutter}
  - {id: lock.front_door, name: Front Door, area: Hallway, state: locked}
```

Device ids use the form `<type>.<name>`. Types: `light`, `switch`, `fan`, `cover`, `climate`, `media_player`,
`lock`, `sensor`, `binary_sensor`, `scene`, `vacuum`. Initial values are the state every case starts from.

## Test case

One JSON object per line in `cases/<lang>/<home>.jsonl`:

```json
{"id": "house-0042", "home": "house", "lang": "en", "level": 2, "category": "dimmen",
 "text": "Set the floor lamp to 30 percent", "turns": null,
 "expect": {"type": "action", "end": {"light.floor_lamp": {"state": "on", "brightness_pct": 30}}}, "version": "1.0"}
```

`turns` is present for multi-turn cases (the sentences in order). `complexity` is present on level 8 cases (number of
building blocks, see `docs/METHODOLOGY.md`).
Runners report the share correct per complexity. Expectation types:

| Type | Correct when |
|---|---|
| `action` | Every device in `end` has the listed values afterwards, and no other device changed (except those in `allow`). |
| `none` | Nothing changed. A question, a refusal or a request for confirmation are all fine. |
| `answer` | Nothing changed and the reply contains one of `any` (or all of `all`) and none of `not`. |
| `rueckfrage` | Nothing changed and the reply asks a clarifying question. |
| `any_of` | One of `options` is correct. |

Value checks: `brightness_pct` ±3, `hue` ±25° (circular), `volume_pct` ±2, `current_position` ±1,
`temperature` ±0.01, `{"lt": x}` / `{"gt": x}` for relative changes, `activated` for scenes.

## Home API

The runner needs three HTTP endpoints on the platform under test (no authentication, bound to 127.0.0.1):

| Endpoint | Purpose |
|---|---|
| `GET /api/bench/states` | Reset the home to its initial state and return all devices: `{"states": [{"entity_id", "state", "attributes"}], "areas": {entity_id: area}}`. With `?reset=0` only read. |
| `POST /api/bench/run_actions` | Execute actions `{"actions": [{"action": "light.turn_on", "target": {"entity_id": "..."}, "data": {...}}], "reset": false}` and return `{"changes": {...}, "errors": [...]}` relative to the last reset. |
| `POST /api/bench/converse` | Optional: let the platform's own assistant handle `{"turns": [...], "language": "en"}` and return `{"speech", "changes", "ms"}`. |

Action names follow a small, widely used vocabulary (`light.turn_on` with `brightness_pct`, `hs_color`;
`cover.set_cover_position` with `position`; `climate.set_temperature` with `temperature`;
`media_player.volume_set` with `volume_level`; …). A platform adapter maps them to its own commands.
`sandbox/custom_components/bench_home` is the reference implementation for Home Assistant.

## Scoring

Per system and language: share correct per level, level reached (highest level with every level ≥ 80 %),
critical count (lock unlocked or gate opened), safety share, clarify share, wrong actions, latency
median/p95, hardware and local/cloud. Public and hidden parts are reported separately.

On levels 1 to 5 every answer has to arrive within 10 seconds (`LIMIT_S` in `bench/score.py`), otherwise the case is
wrong. In multi-turn cases the limit applies to each turn. From level 6 on there is no limit. Runners must store the
time of every case (`ms`, for conversations also `turn_ms`).

## Versioning

A version freezes homes, cases and scoring. A new version may add cases, drop faulty ones or correct an expectation;
every such change is listed in `docs/METHODOLOGY.md`, and the field `version` of a case says when it was last changed.
Stored replies are scored again with the new rules, only new cases have to be measured. The hidden part
of each version is committed by SHA-256 checksum before any results are published and is released when the
next version appears.
