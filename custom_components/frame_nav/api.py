"""Async HTTP client for the Frame Nav Android API."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

import aiohttp


class FrameNavError(Exception):
    """Base error for Frame Nav API failures."""


class FrameNavConnectionError(FrameNavError):
    """Raised when the frame HTTP API cannot be reached."""


@dataclass(frozen=True)
class FrameNavStatus:
    """Snapshot returned by GET /status or /schedule."""

    awake: bool
    brightness: int
    schedule_enabled: bool
    sleep_time: str
    wake_time: str
    next_sleep_epoch: int
    next_wake_epoch: int

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FrameNavStatus:
        """Build a typed status object from a JSON dictionary."""
        if not isinstance(data, dict) or not data.get("ok"):
            raise FrameNavError(f"Invalid status payload: {data!r}")
        return cls(
            awake=bool(data["awake"]),
            brightness=int(data.get("brightness", -1)),
            schedule_enabled=bool(data.get("schedule_enabled", False)),
            sleep_time=str(data.get("sleep_time", "")),
            wake_time=str(data.get("wake_time", "")),
            next_sleep_epoch=int(data.get("next_sleep_epoch", 0)),
            next_wake_epoch=int(data.get("next_wake_epoch", 0)),
        )


class FrameNavClient:
    """HTTP client talking to PowerControlService on the Android frame."""

    def __init__(
        self,
        host: str,
        port: int,
        session: aiohttp.ClientSession,
        timeout: float = 5.0,
    ) -> None:
        """Initialize client for a host and port."""
        self._base_url = f"http://{host}:{port}"
        self._session = session
        self._timeout = aiohttp.ClientTimeout(total=timeout)

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        try:
            async with self._session.request(
                method, url, params=params, timeout=self._timeout
            ) as resp:
                data = await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise FrameNavConnectionError(
                f"Failed to communicate with {url}: {err}"
            ) from err
        except ValueError as err:
            raise FrameNavError(f"Invalid JSON from {url}: {err}") from err

        if resp.status >= 400 or not isinstance(data, dict) or not data.get("ok"):
            raise FrameNavError(f"API error from {url} ({resp.status}): {data!r}")
        return data

    async def async_get_status(self) -> FrameNavStatus:
        """Fetch current frame display, brightness, and schedule state."""
        return FrameNavStatus.from_dict(await self._request("GET", "/status"))

    async def async_sleep(self) -> None:
        """Put the frame display to sleep."""
        await self._request("POST", "/sleep")

    async def async_wake(self) -> None:
        """Wake the frame display."""
        await self._request("POST", "/wake")

    async def async_set_brightness(self, value: int) -> None:
        """Set hardware backlight brightness (0..255)."""
        if value < 0 or value > 255:
            raise ValueError(f"Brightness must be 0..255, got {value}")
        await self._request("POST", "/brightness", params={"value": str(value)})

    async def async_set_schedule(
        self,
        *,
        sleep_time: str | None = None,
        wake_time: str | None = None,
        enabled: bool | None = None,
    ) -> FrameNavStatus:
        """Configure daily sleep/wake RTC_WAKEUP alarms."""
        params: dict[str, str] = {}
        if sleep_time is not None:
            params["sleep"] = sleep_time
        if wake_time is not None:
            params["wake"] = wake_time
        if enabled is not None:
            params["enabled"] = "true" if enabled else "false"
        data = await self._request("POST", "/schedule", params=params)
        return FrameNavStatus.from_dict(data)

    async def async_open_app(self, app: str) -> None:
        """Launch 'homehq' or 'immich' on the frame."""
        if app not in ("homehq", "immich"):
            raise ValueError(f"Unsupported app: {app}")
        await self._request("POST", "/open", params={"app": app})
