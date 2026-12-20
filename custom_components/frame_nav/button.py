"""Button entities to launch Home HQ or ImmichFrame on the frame."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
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
    """Set up app launcher buttons."""
    coordinator: FrameNavCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            FrameNavLaunchButton(coordinator, entry, "homehq", "open_homehq"),
            FrameNavLaunchButton(coordinator, entry, "immich", "open_immich"),
        ]
    )


class FrameNavLaunchButton(FrameNavEntity, ButtonEntity):
    """Button that opens an app on the photo frame."""

    def __init__(
        self,
        coordinator: FrameNavCoordinator,
        entry: ConfigEntry,
        app: str,
        translation_key: str,
    ) -> None:
        """Initialize launcher button."""
        super().__init__(coordinator, entry, translation_key)
        self._app = app
        self._attr_translation_key = translation_key

    async def async_press(self) -> None:
        """Launch the target app on the frame."""
        await self.coordinator.client.async_open_app(self._app)
