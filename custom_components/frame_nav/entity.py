"""Base entity for Frame Nav."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FrameNavCoordinator


class FrameNavEntity(CoordinatorEntity[FrameNavCoordinator]):
    """Shared device metadata for Frame Nav entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: FrameNavCoordinator, entry: ConfigEntry, key: str) -> None:
        """Initialize entity with unique ID and device info."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Frame Nav",
            model="Android Photo Frame",
            configuration_url=f"http://{entry.data[CONF_HOST]}:{entry.data[CONF_PORT]}",
        )
