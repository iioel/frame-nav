"""Time entities for Frame Nav daily sleep and wake times."""

from __future__ import annotations

from datetime import time

from homeassistant.components.time import TimeEntity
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
    """Set up Sleep time and Wake time entities."""
    coordinator: FrameNavCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            FrameNavScheduleTime(coordinator, entry, "sleep_time"),
            FrameNavScheduleTime(coordinator, entry, "wake_time"),
        ]
    )


class FrameNavScheduleTime(FrameNavEntity, TimeEntity):
    """Represents either the daily sleep time or wake time."""

    def __init__(self, coordinator: FrameNavCoordinator, entry: ConfigEntry, field: str) -> None:
        """Initialize time entity for the given schedule field."""
        super().__init__(coordinator, entry, field)
        self._field = field
        self._attr_translation_key = field

    @property
    def native_value(self) -> time | None:
        """Parse HH:MM from coordinator status."""
        if not self.coordinator.data:
            return None
        raw = getattr(self.coordinator.data, self._field, "")
        if len(raw) != 5 or raw[2] != ":":
            return None
        try:
            return time(int(raw[:2]), int(raw[3:]))
        except ValueError:
            return None

    async def async_set_value(self, value: time) -> None:
        """Send updated HH:MM schedule to the frame."""
        formatted = f"{value.hour:02d}:{value.minute:02d}"
        if self._field == "sleep_time":
            await self.coordinator.client.async_set_schedule(sleep_time=formatted)
        else:
            await self.coordinator.client.async_set_schedule(wake_time=formatted)
        await self.coordinator.async_request_refresh()
