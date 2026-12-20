"""DataUpdateCoordinator for Frame Nav."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import FrameNavClient, FrameNavError, FrameNavStatus
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class FrameNavCoordinator(DataUpdateCoordinator[FrameNavStatus]):
    """Polls Frame Nav HTTP /status endpoint."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: FrameNavClient,
        name: str,
        scan_interval: int,
        config_entry: ConfigEntry,
    ) -> None:
        """Initialize coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN}_{name}",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client

    async def _async_update_data(self) -> FrameNavStatus:
        try:
            return await self.client.async_get_status()
        except FrameNavError as err:
            raise UpdateFailed(str(err)) from err
