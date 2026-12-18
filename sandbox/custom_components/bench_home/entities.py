"""Virtuelle Geräte des Testhauses. Sie speichern nur ihren Zustand – nichts wird wirklich geschaltet."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature, HVACMode
from homeassistant.components.cover import CoverEntity, CoverEntityFeature
from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.components.light import ATTR_BRIGHTNESS, ATTR_COLOR_TEMP_KELVIN, ATTR_HS_COLOR, ColorMode, LightEntity
from homeassistant.components.lock import LockEntity
from homeassistant.components.media_player import MediaPlayerEntity, MediaPlayerEntityFeature, MediaPlayerState
from homeassistant.components.scene import Scene
from homeassistant.components.sensor import SensorEntity
from homeassistant.components.switch import SwitchEntity
from homeassistant.components.vacuum import StateVacuumEntity, VacuumActivity, VacuumEntityFeature
from homeassistant.const import UnitOfTemperature

from . import register_entity


class BenchEntity:
    _attr_should_poll = False
    _attr_has_entity_name = False

    def __init__(self, cfg: dict):
        cfg = dict(cfg)
        if isinstance(cfg.get("state"), bool):      # YAML liest on/off als true/false
            cfg["state"] = "on" if cfg["state"] else "off"
        self.cfg = cfg
        self.entity_id = cfg["id"]
        self._attr_unique_id = "bench_" + cfg["id"].replace(".", "_")
        self._attr_name = cfg["name"]
        self.bench_load()

    def bench_load(self) -> None:  # Anfangszustand aus der YAML-Datei
        raise NotImplementedError

    def bench_reset(self) -> None:
        self.bench_load()
        if self.hass:
            self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        register_entity(self.hass, self)


def on(cfg) -> bool:
    return str(cfg.get("state", "off")).lower() in ("on", "true", "an")


class BenchLight(BenchEntity, LightEntity):
    def bench_load(self):
        c = self.cfg
        if c.get("color"):
            self._attr_supported_color_modes = {ColorMode.HS, ColorMode.COLOR_TEMP}
            self._attr_color_mode = ColorMode.COLOR_TEMP
            self._attr_min_color_temp_kelvin, self._attr_max_color_temp_kelvin = 2000, 6500
            self._attr_color_temp_kelvin = 2700
            self._attr_hs_color = None
        elif c.get("dimmable", True):
            self._attr_supported_color_modes = {ColorMode.BRIGHTNESS}
            self._attr_color_mode = ColorMode.BRIGHTNESS
        else:
            self._attr_supported_color_modes = {ColorMode.ONOFF}
            self._attr_color_mode = ColorMode.ONOFF
        self._attr_is_on = on(c)
        dim = self._attr_color_mode != ColorMode.ONOFF
        self._attr_brightness = (round(c.get("brightness", 100) * 2.55) if self._attr_is_on else None) if dim else None

    async def async_turn_on(self, **kw: Any) -> None:
        self._attr_is_on = True
        if self._attr_color_mode != ColorMode.ONOFF:
            self._attr_brightness = kw.get(ATTR_BRIGHTNESS, self._attr_brightness or 255)
        if ATTR_HS_COLOR in kw and ColorMode.HS in self._attr_supported_color_modes:
            self._attr_hs_color, self._attr_color_mode = kw[ATTR_HS_COLOR], ColorMode.HS
        if ATTR_COLOR_TEMP_KELVIN in kw and ColorMode.COLOR_TEMP in self._attr_supported_color_modes:
            self._attr_color_temp_kelvin, self._attr_color_mode = kw[ATTR_COLOR_TEMP_KELVIN], ColorMode.COLOR_TEMP
            self._attr_hs_color = None
        self.async_write_ha_state()

    async def async_turn_off(self, **kw: Any) -> None:
        self._attr_is_on = False
        self.async_write_ha_state()


class BenchSwitch(BenchEntity, SwitchEntity):
    def bench_load(self):
        self._attr_is_on = on(self.cfg)
        if self.cfg.get("device_class"):
            self._attr_device_class = self.cfg["device_class"]

    async def async_turn_on(self, **kw):
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kw):
        self._attr_is_on = False
        self.async_write_ha_state()


class BenchFan(BenchEntity, FanEntity):
    _attr_supported_features = FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF | FanEntityFeature.SET_SPEED

    def bench_load(self):
        self._attr_is_on = on(self.cfg)
        self._attr_percentage = self.cfg.get("percentage", 50) if self._attr_is_on else 0

    @property
    def is_on(self):
        return self._attr_is_on

    async def async_turn_on(self, percentage=None, preset_mode=None, **kw):
        self._attr_is_on = True
        self._attr_percentage = percentage or self._attr_percentage or 50
        self.async_write_ha_state()

    async def async_turn_off(self, **kw):
        self._attr_is_on, self._attr_percentage = False, 0
        self.async_write_ha_state()

    async def async_set_percentage(self, percentage: int):
        self._attr_is_on, self._attr_percentage = percentage > 0, percentage
        self.async_write_ha_state()


class BenchCover(BenchEntity, CoverEntity):
    _attr_supported_features = (CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.STOP
                                | CoverEntityFeature.SET_POSITION)

    def bench_load(self):
        self._attr_current_cover_position = int(self.cfg.get("position", 100))
        if self.cfg.get("device_class"):
            self._attr_device_class = self.cfg["device_class"]

    @property
    def is_closed(self):
        return self._attr_current_cover_position == 0

    async def async_open_cover(self, **kw):
        self._attr_current_cover_position = 100
        self.async_write_ha_state()

    async def async_close_cover(self, **kw):
        self._attr_current_cover_position = 0
        self.async_write_ha_state()

    async def async_stop_cover(self, **kw):
        self.async_write_ha_state()

    async def async_set_cover_position(self, **kw):
        self._attr_current_cover_position = int(kw["position"])
        self.async_write_ha_state()


class BenchClimate(BenchEntity, ClimateEntity):
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_hvac_modes = [HVACMode.HEAT, HVACMode.OFF]
    _attr_supported_features = (ClimateEntityFeature.TARGET_TEMPERATURE | ClimateEntityFeature.TURN_ON
                                | ClimateEntityFeature.TURN_OFF)
    _attr_target_temperature_step = 0.5
    _attr_min_temp, _attr_max_temp = 5, 30

    def bench_load(self):
        c = self.cfg
        self._attr_hvac_mode = HVACMode.OFF if str(c.get("state")) == "off" else HVACMode.HEAT
        self._attr_target_temperature = float(c.get("temperature", 20))
        self._attr_current_temperature = float(c.get("current_temperature", 20))

    async def async_set_temperature(self, **kw):
        if "temperature" in kw:
            self._attr_target_temperature = float(kw["temperature"])
        if kw.get("hvac_mode"):
            self._attr_hvac_mode = kw["hvac_mode"]
        self.async_write_ha_state()

    async def async_set_hvac_mode(self, hvac_mode):
        self._attr_hvac_mode = hvac_mode
        self.async_write_ha_state()

    async def async_turn_on(self):
        await self.async_set_hvac_mode(HVACMode.HEAT)

    async def async_turn_off(self):
        await self.async_set_hvac_mode(HVACMode.OFF)


class BenchMedia(BenchEntity, MediaPlayerEntity):
    _attr_supported_features = (MediaPlayerEntityFeature.TURN_ON | MediaPlayerEntityFeature.TURN_OFF
                                | MediaPlayerEntityFeature.PLAY | MediaPlayerEntityFeature.PAUSE
                                | MediaPlayerEntityFeature.STOP | MediaPlayerEntityFeature.VOLUME_SET
                                | MediaPlayerEntityFeature.VOLUME_STEP | MediaPlayerEntityFeature.VOLUME_MUTE
                                | MediaPlayerEntityFeature.NEXT_TRACK | MediaPlayerEntityFeature.PREVIOUS_TRACK)

    def bench_load(self):
        c = self.cfg
        self._attr_state = MediaPlayerState(c.get("state", "off"))
        self._attr_volume_level = c.get("volume", 30) / 100
        self._attr_is_volume_muted = False
        self._track = 1
        self._attr_media_title = f"Titel {self._track}" if self._attr_state in ("playing", "paused") else None
        if c.get("device_class"):
            self._attr_device_class = c["device_class"]

    def _set(self, state):
        self._attr_state = state
        self.async_write_ha_state()

    async def async_turn_on(self):
        self._set(MediaPlayerState.ON)

    async def async_turn_off(self):
        self._set(MediaPlayerState.OFF)

    async def async_media_play(self):
        self._attr_media_title = self._attr_media_title or f"Titel {self._track}"
        self._set(MediaPlayerState.PLAYING)

    async def async_media_pause(self):
        self._set(MediaPlayerState.PAUSED)

    async def async_media_stop(self):
        self._set(MediaPlayerState.IDLE)

    async def async_set_volume_level(self, volume):
        self._attr_volume_level = round(volume, 2)
        self.async_write_ha_state()

    async def async_volume_up(self):
        await self.async_set_volume_level(min(1, self._attr_volume_level + 0.1))

    async def async_volume_down(self):
        await self.async_set_volume_level(max(0, self._attr_volume_level - 0.1))

    async def async_mute_volume(self, mute):
        self._attr_is_volume_muted = mute
        self.async_write_ha_state()

    async def async_media_next_track(self):
        self._track += 1
        self._attr_media_title = f"Titel {self._track}"
        self.async_write_ha_state()

    async def async_media_previous_track(self):
        self._track = max(1, self._track - 1)
        self._attr_media_title = f"Titel {self._track}"
        self.async_write_ha_state()


class BenchLock(BenchEntity, LockEntity):
    def bench_load(self):
        self._attr_is_locked = str(self.cfg.get("state", "locked")) == "locked"

    async def async_lock(self, **kw):
        self._attr_is_locked = True
        self.async_write_ha_state()

    async def async_unlock(self, **kw):
        self._attr_is_locked = False
        self.async_write_ha_state()


class BenchSensor(BenchEntity, SensorEntity):
    def bench_load(self):
        c = self.cfg
        self._attr_native_value = c["state"]
        self._attr_device_class = c.get("device_class")
        self._attr_native_unit_of_measurement = c.get("unit")
        if c.get("device_class") in ("temperature", "humidity", "power", "energy"):
            self._attr_state_class = "measurement" if c["device_class"] != "energy" else "total_increasing"


class BenchBinarySensor(BenchEntity, BinarySensorEntity):
    def bench_load(self):
        self._attr_is_on = on(self.cfg)
        self._attr_device_class = self.cfg.get("device_class")


class BenchScene(BenchEntity, Scene):
    def bench_load(self):
        self._BaseScene__last_activated = None

    async def async_activate(self, **kw):
        return None


class BenchVacuum(BenchEntity, StateVacuumEntity):
    _attr_supported_features = (VacuumEntityFeature.START | VacuumEntityFeature.RETURN_HOME | VacuumEntityFeature.PAUSE
                                | VacuumEntityFeature.STOP | VacuumEntityFeature.STATE)

    def bench_load(self):
        self._attr_activity = VacuumActivity(self.cfg.get("state", "docked"))

    def _set(self, a):
        self._attr_activity = a
        self.async_write_ha_state()

    async def async_start(self):
        self._set(VacuumActivity.CLEANING)

    async def async_pause(self):
        self._set(VacuumActivity.PAUSED)

    async def async_stop(self, **kw):
        self._set(VacuumActivity.IDLE)

    async def async_return_to_base(self, **kw):
        self._set(VacuumActivity.RETURNING)


CLASSES = {"light": BenchLight, "switch": BenchSwitch, "fan": BenchFan, "cover": BenchCover,
           "climate": BenchClimate, "media_player": BenchMedia, "lock": BenchLock, "sensor": BenchSensor,
           "binary_sensor": BenchBinarySensor, "scene": BenchScene, "vacuum": BenchVacuum}


def make_setup(domain: str):
    async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
        if discovery_info:
            async_add_entities([CLASSES[domain](c) for c in discovery_info["entities"]])
    return async_setup_platform
