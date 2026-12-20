"""Pytest configuration and optional lightweight Home Assistant stubs for offline runs."""

from __future__ import annotations

from datetime import timedelta
import sys
import types


def _install_ha_stubs_if_missing() -> None:
    try:
        import homeassistant  # noqa: F401
        return
    except ImportError:
        pass

    # Minimal voluptuous shim if absent on host Python.
    if "voluptuous" not in sys.modules:
        vol = types.ModuleType("voluptuous")

        class _Marker:
            def __init__(self, key, default=None):
                self.schema = key
                self.default = default

        vol.Schema = lambda s: s
        vol.Optional = lambda k, default=None: _Marker(k, default)
        vol.Required = lambda k, default=None: _Marker(k, default)
        vol.All = lambda *args: args
        vol.Coerce = lambda t: t
        vol.Range = lambda **kw: kw
        sys.modules["voluptuous"] = vol

    ha = types.ModuleType("homeassistant")
    sys.modules["homeassistant"] = ha

    # const
    const = types.ModuleType("homeassistant.const")
    const.CONF_HOST = "host"
    const.CONF_NAME = "name"
    const.CONF_PORT = "port"

    class _Platform:
        LIGHT = "light"
        SWITCH = "switch"
        TIME = "time"
        BUTTON = "button"
        SENSOR = "sensor"

    class _EntityCategory:
        DIAGNOSTIC = "diagnostic"

    const.Platform = _Platform
    const.EntityCategory = _EntityCategory
    sys.modules["homeassistant.const"] = const

    # core
    core = types.ModuleType("homeassistant.core")
    core.HomeAssistant = object
    core.callback = lambda fn: fn
    sys.modules["homeassistant.core"] = core

    # config_entries
    ce = types.ModuleType("homeassistant.config_entries")

    class ConfigEntry:
        def __init__(self, entry_id="entry1", title="Photo Frame", data=None, options=None):
            self.entry_id = entry_id
            self.title = title
            self.data = data or {}
            self.options = options or {}
            self._unloads = []

        def async_on_unload(self, cb):
            self._unloads.append(cb)

        def add_update_listener(self, cb):
            return cb

    class ConfigFlow:
        def __init_subclass__(cls, domain=None, **kwargs):
            cls.domain = domain

        async def async_set_unique_id(self, uid):
            self._uid = uid

        def _abort_if_unique_id_configured(self):
            if getattr(self, "_already_configured", False):
                raise RuntimeError("already_configured")

        def async_create_entry(self, *, title, data):
            return {"type": "create_entry", "title": title, "data": data}

        def async_show_form(self, *, step_id, data_schema, errors=None):
            return {"type": "form", "step_id": step_id, "errors": errors or {}}

    class OptionsFlow:
        def async_create_entry(self, *, title, data):
            return {"type": "create_entry", "title": title, "data": data}

        def async_show_form(self, *, step_id, data_schema):
            return {"type": "form", "step_id": step_id}

    class ConfigEntryState:
        SETUP_IN_PROGRESS = "setup_in_progress"
        LOADED = "loaded"

    ce.ConfigEntry = ConfigEntry
    ce.ConfigEntryState = ConfigEntryState
    ce.ConfigFlow = ConfigFlow
    ce.ConfigFlowResult = dict
    ce.OptionsFlow = OptionsFlow
    sys.modules["homeassistant.config_entries"] = ce

    # helpers
    helpers = types.ModuleType("homeassistant.helpers")
    sys.modules["homeassistant.helpers"] = helpers

    aiohttp_client = types.ModuleType("homeassistant.helpers.aiohttp_client")
    aiohttp_client.async_get_clientsession = lambda hass: getattr(hass, "session", None)
    sys.modules["homeassistant.helpers.aiohttp_client"] = aiohttp_client

    dev_reg = types.ModuleType("homeassistant.helpers.device_registry")
    dev_reg.DeviceInfo = lambda **kw: kw
    sys.modules["homeassistant.helpers.device_registry"] = dev_reg

    ent_plat = types.ModuleType("homeassistant.helpers.entity_platform")
    ent_plat.AddEntitiesCallback = object
    sys.modules["homeassistant.helpers.entity_platform"] = ent_plat

    upd = types.ModuleType("homeassistant.helpers.update_coordinator")

    class UpdateFailed(Exception):
        pass

    class DataUpdateCoordinator:
        def __class_getitem__(cls, item):
            return cls

        def __init__(
            self,
            hass,
            logger,
            *,
            name,
            update_interval: timedelta,
            config_entry=None,
        ):
            self.hass = hass
            self.logger = logger
            self.name = name
            self.update_interval = update_interval
            self.config_entry = config_entry
            self.data = None

        async def async_config_entry_first_refresh(self):
            self.data = await self._async_update_data()

        async def async_request_refresh(self):
            self.data = await self._async_update_data()

    class CoordinatorEntity:
        def __class_getitem__(cls, item):
            return cls

        def __init__(self, coordinator):
            self.coordinator = coordinator

    upd.DataUpdateCoordinator = DataUpdateCoordinator
    upd.CoordinatorEntity = CoordinatorEntity
    upd.UpdateFailed = UpdateFailed
    sys.modules["homeassistant.helpers.update_coordinator"] = upd

    # components
    comps = types.ModuleType("homeassistant.components")
    sys.modules["homeassistant.components"] = comps

    light = types.ModuleType("homeassistant.components.light")
    light.ATTR_BRIGHTNESS = "brightness"
    light.ColorMode = types.SimpleNamespace(BRIGHTNESS="brightness")
    light.LightEntity = type("LightEntity", (), {})
    sys.modules["homeassistant.components.light"] = light

    switch = types.ModuleType("homeassistant.components.switch")
    switch.SwitchEntity = type("SwitchEntity", (), {})
    sys.modules["homeassistant.components.switch"] = switch

    time_mod = types.ModuleType("homeassistant.components.time")
    time_mod.TimeEntity = type("TimeEntity", (), {})
    sys.modules["homeassistant.components.time"] = time_mod

    btn = types.ModuleType("homeassistant.components.button")
    btn.ButtonEntity = type("ButtonEntity", (), {})
    sys.modules["homeassistant.components.button"] = btn

    sensor = types.ModuleType("homeassistant.components.sensor")
    sensor.SensorDeviceClass = types.SimpleNamespace(TIMESTAMP="timestamp")
    sensor.SensorEntity = type("SensorEntity", (), {})
    sys.modules["homeassistant.components.sensor"] = sensor


_install_ha_stubs_if_missing()
