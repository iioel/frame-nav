"""Schedule switch entity for Frame Nav."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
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
    """Set up the Frame Nav schedule switch."""
    coordinator: FrameNavCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([FrameNavScheduleSwitch(coordinator, entry)])


class FrameNavScheduleSwitch(FrameNavEntity, SwitchEntity):
    """Enables or disables daily RTC sleep/wake alarms on the frame."""

    _attr_translation_key = "schedule"

    def __init__(self, coordinator: FrameNavCoordinator, entry: ConfigEntry) -> None:
        """Initialize schedule switch."""
        super().__init__(coordinator, entry, "schedule")

    @property
    def is_on(self) -> bool | None:
        """Return true if daily schedule is enabled."""
        return self.coordinator.data.schedule_enabled if self.coordinator.data else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable the daily schedule."""
        await self.coordinator.client.async_set_schedule(enabled=True)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable the daily schedule."""
        await self.coordinator.client.async_set_schedule(enabled=False)
        await self.coordinator.async_request_refresh()
