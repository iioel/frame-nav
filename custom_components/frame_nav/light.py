"""Display light entity for Frame Nav."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ATTR_BRIGHTNESS, ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import FrameNavCoordinator
from .entity import FrameNavEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Frame Nav display light entity."""
    coordinator: FrameNavCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([FrameNavDisplayLight(coordinator, entry)])


class FrameNavDisplayLight(FrameNavEntity, LightEntity):
    """Represents the photo frame screen power and brightness."""

    _attr_translation_key = "display"
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}
    _attr_color_mode = ColorMode.BRIGHTNESS

    def __init__(self, coordinator: FrameNavCoordinator, entry: ConfigEntry) -> None:
        """Initialize display light."""
        super().__init__(coordinator, entry, "display")

    @property
    def is_on(self) -> bool | None:
        """Return true if the display is awake."""
        return self.coordinator.data.awake if self.coordinator.data else None

    @property
    def brightness(self) -> int | None:
        """Return current backlight brightness (0..255)."""
        if not self.coordinator.data or self.coordinator.data.brightness < 0:
            return None
        return self.coordinator.data.brightness

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Wake the display and optionally adjust brightness."""
        await self.coordinator.client.async_wake()
        if ATTR_BRIGHTNESS in kwargs:
            await self.coordinator.client.async_set_brightness(int(kwargs[ATTR_BRIGHTNESS]))
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Put the display to sleep."""
        await self.coordinator.client.async_sleep()
        await self.coordinator.async_request_refresh()
