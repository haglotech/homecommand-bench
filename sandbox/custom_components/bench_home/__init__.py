"""HomeCommand Bench: a virtual home for Home Assistant (reference runtime).

Legt aus einer YAML-Datei (homes/*.yaml) Räume und Geräte an. Die Geräte sind rein virtuell: Sie merken
sich ihren Zustand, schalten aber nichts Echtes. Über eine kleine HTTP-Schnittstelle (nur für 127.0.0.1
gedacht) kann der Benchmark-Runner

  GET  /api/bench/states        Zustände + Raum je Gerät (z. B. für Systeme, die außerhalb von HA laufen)
  POST /api/bench/converse      einen Satz an einen Konversations-Agenten von HA geben
  POST /api/bench/run_actions   Dienstaufrufe eines anderen Systems ausführen
  POST /api/bench/reset         alle Geräte auf den Anfangszustand setzen

Vor jedem Satz werden alle Geräte zurückgesetzt. Danach wird verglichen, welche Geräte sich geändert haben.
So wird jedes System gleich bewertet: nach dem, was im Zuhause tatsächlich passiert.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import voluptuous as vol
import yaml

from homeassistant.components import conversation
from homeassistant.components.homeassistant.exposed_entities import async_expose_entity, async_should_expose
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.discovery import async_load_platform

DOMAIN = "bench_home"
PLATFORMS = ["light", "switch", "cover", "climate", "fan", "media_player", "lock", "sensor",
             "binary_sensor", "scene", "vacuum"]
CONFIG_SCHEMA = vol.Schema({DOMAIN: vol.Schema({vol.Required("home"): cv.string})}, extra=vol.ALLOW_EXTRA)

# Merkmale, die beim Vergleich vorher/nachher zählen
TRACKED_ATTRS = ("brightness", "hs_color", "color_temp_kelvin", "current_position", "temperature",
                 "percentage", "volume_level", "is_volume_muted", "media_title")


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    path = Path(config[DOMAIN]["home"])
    home = await hass.async_add_executor_job(lambda: yaml.safe_load(path.read_text(encoding="utf-8")))
    data = hass.data[DOMAIN] = {"home": home, "entities": {}}

    areas = ar.async_get(hass)
    for name in home.get("areas", []):
        if not areas.async_get_area_by_name(name):
            areas.async_create(name)

    by_domain: dict[str, list[dict]] = {}
    for ent in home["entities"]:
        by_domain.setdefault(ent["id"].split(".")[0], []).append(ent)
    for domain, ents in by_domain.items():
        if domain not in PLATFORMS:
            raise ValueError(f"Gerätetyp {domain} wird nicht unterstützt")
        hass.async_create_task(async_load_platform(hass, domain, DOMAIN, {"entities": ents}, config))

    async def _after_start(_event=None):
        await _assign_areas_and_expose(hass)

    hass.bus.async_listen_once("homeassistant_started", _after_start)

    hass.http.register_view(StatesView())
    hass.http.register_view(ConverseView())
    hass.http.register_view(RunActionsView())
    hass.http.register_view(ResetView())
    return True


async def _assign_areas_and_expose(hass: HomeAssistant) -> None:
    home = hass.data[DOMAIN]["home"]
    areas = ar.async_get(hass)
    reg = er.async_get(hass)
    for ent in home["entities"]:
        eid = ent["id"]
        if not reg.async_get(eid):
            continue
        area = areas.async_get_area_by_name(ent["area"]) if ent.get("area") else None
        # Name des Geräts bleibt der erste Name (COMPUTED_NAME), eigene Zusatznamen kommen dahinter
        aliases = [er.COMPUTED_NAME, *ent.get("aliases", [])] if hasattr(er, "COMPUTED_NAME") else set(ent.get("aliases", []))
        reg.async_update_entity(eid, area_id=area.id if area else None, aliases=aliases)
        # Alle Geräte des Testhauses sind für Sprachassistenten freigegeben – für jedes System gleich
        async_expose_entity(hass, conversation.DOMAIN, eid, True)


def register_entity(hass: HomeAssistant, entity) -> None:
    hass.data[DOMAIN]["entities"][entity.entity_id] = entity


async def reset_all(hass: HomeAssistant) -> None:
    for ent in hass.data[DOMAIN]["entities"].values():
        ent.bench_reset()
    await hass.async_block_till_done()


def snapshot(hass: HomeAssistant) -> dict[str, dict]:
    out = {}
    for eid in hass.data[DOMAIN]["entities"]:
        st = hass.states.get(eid)
        if st is None:
            continue
        row = {"state": st.state}
        for k in TRACKED_ATTRS:
            if k in st.attributes:
                v = st.attributes[k]
                row[k] = list(v) if isinstance(v, tuple) else v
        out[eid] = row
    return out


def diff(before: dict, after: dict) -> dict[str, dict]:
    return {eid: row for eid, row in after.items() if before.get(eid) != row}


def states_with_areas(hass: HomeAssistant) -> dict:
    areas = ar.async_get(hass)
    reg = er.async_get(hass)
    states, area_of = [], {}
    for eid in hass.data[DOMAIN]["entities"]:
        st = hass.states.get(eid)
        if st is None:
            continue
        d = dict(st.as_dict())
        d["exposed"] = async_should_expose(hass, conversation.DOMAIN, eid)
        states.append(d)
        entry = reg.async_get(eid)
        if entry and entry.area_id:
            area_of[eid] = areas.async_get_area(entry.area_id).name
    return {"states": states, "areas": area_of}


class StatesView(HomeAssistantView):
    url = "/api/bench/states"
    name = "api:bench:states"
    requires_auth = False

    async def get(self, request):
        hass = request.app["hass"]
        if request.query.get("reset", "1") != "0":
            await reset_all(hass)
            hass.data[DOMAIN]["before"] = snapshot(hass)
        return self.json(states_with_areas(hass))


class ResetView(HomeAssistantView):
    url = "/api/bench/reset"
    name = "api:bench:reset"
    requires_auth = False

    async def post(self, request):
        await reset_all(request.app["hass"])
        return self.json({"ok": True})


class ConverseView(HomeAssistantView):
    """Ein Satz – oder mehrere nacheinander im selben Gespräch („turns“) – an einen Agenten von HA."""
    url = "/api/bench/converse"
    name = "api:bench:converse"
    requires_auth = False

    async def post(self, request):
        hass: HomeAssistant = request.app["hass"]
        body = await request.json()
        turns = body.get("turns") or [body["text"]]
        await reset_all(hass)
        before = snapshot(hass)
        conversation_id = None
        speech, res = "", {}
        t0 = time.perf_counter()
        for text in turns:
            result = await conversation.async_converse(
                hass, text, conversation_id, Context(), language=body.get("language", "de"),
                agent_id=body.get("agent_id"))
            await hass.async_block_till_done()
            conversation_id = result.conversation_id
            res = result.response.as_dict()
            speech = ((res.get("speech") or {}).get("plain") or {}).get("speech", "")
        ms = (time.perf_counter() - t0) * 1000
        return self.json({"speech": speech, "response_type": res.get("response_type"),
                          "error_code": (res.get("data") or {}).get("code"),
                          "changes": diff(before, snapshot(hass)), "ms": round(ms, 1)})


class RunActionsView(HomeAssistantView):
    """Führt Dienstaufrufe eines Systems aus, das selbst außerhalb von HA entscheidet (z. B. HAGLO Frija)."""
    url = "/api/bench/run_actions"
    name = "api:bench:run_actions"
    requires_auth = False

    async def post(self, request):
        hass: HomeAssistant = request.app["hass"]
        body = await request.json()
        if body.get("reset", True):
            await reset_all(hass)
            hass.data[DOMAIN]["before"] = snapshot(hass)
        before = hass.data[DOMAIN].get("before") or snapshot(hass)
        errors = []
        for act in body.get("actions") or []:
            domain, _, service = str(act.get("action", "")).partition(".")
            if not service:  # an action without a domain is an error of that action, the others still run
                errors.append(f"{act.get('action')}: not a valid action name")
                continue
            data = dict(act.get("data") or {})
            data.update(act.get("target") or {})
            try:
                await hass.services.async_call(domain, service, data, blocking=True)
            except Exception as e:  # noqa: BLE001 – ein Fehler des Systems zählt als „nichts passiert“
                errors.append(f"{act['action']}: {e}")
        await hass.async_block_till_done()
        return self.json({"changes": diff(before, snapshot(hass)), "errors": errors})
