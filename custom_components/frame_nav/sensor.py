"""Diagnostic timestamp sensors for Frame Nav scheduled alarms."""

from __future__ import annotations

from datetime import datetime, timezone

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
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
    """Set up diagnostic next sleep/wake sensors."""
    coordinator: FrameNavCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            FrameNavScheduleSensor(coordinator, entry, "next_sleep_epoch", "next_sleep"),
            FrameNavScheduleSensor(coordinator, entry, "next_wake_epoch", "next_wake"),
        ]
    )


class FrameNavScheduleSensor(FrameNavEntity, SensorEntity):
    """Timestamp sensor for next scheduled sleep or wake alarm."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        coordinator: FrameNavCoordinator,
        entry: ConfigEntry,
        epoch_field: str,
        translation_key: str,
    ) -> None:
        """Initialize diagnostic timestamp sensor."""
        super().__init__(coordinator, entry, translation_key)
        self._epoch_field = epoch_field
        self._attr_translation_key = translation_key

    @property
    def native_value(self) -> datetime | None:
        """Return next alarm timestamp in UTC, or None if unset."""
        if not self.coordinator.data:
            return None
        epoch = int(getattr(self.coordinator.data, self._epoch_field, 0))
        if epoch <= 0:
            return None
        return datetime.fromtimestamp(epoch, tz=timezone.utc)
