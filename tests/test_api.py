"""Tests for FrameNavClient against a live local aiohttp test server."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp
from aiohttp import web
import pytest

from custom_components.frame_nav.api import (
    FrameNavClient,
    FrameNavConnectionError,
    FrameNavError,
    FrameNavStatus,
)


async def _start_server() -> tuple[web.AppRunner, int, dict[str, Any]]:
    state: dict[str, Any] = {
        "awake": True,
        "brightness": 205,
        "schedule_enabled": False,
        "sleep_time": "",
        "wake_time": "",
        "next_sleep_epoch": 0,
        "next_wake_epoch": 0,
        "opened": [],
        "fail_status": False,
    }

    async def status_payload() -> dict[str, Any]:
        return {"ok": True, **{k: v for k, v in state.items() if k not in ("opened", "fail_status")}}

    async def handle_status(request: web.Request) -> web.Response:
        if state["fail_status"]:
            return web.Response(status=500, text="not-json")
        return web.json_response(await status_payload())

    async def handle_sleep(request: web.Request) -> web.Response:
        state["awake"] = False
        return web.json_response({"ok": True, "action": "sleep"})

    async def handle_wake(request: web.Request) -> web.Response:
        state["awake"] = True
        return web.json_response({"ok": True, "action": "wake"})

    async def handle_brightness(request: web.Request) -> web.Response:
        val = int(request.query["value"])
        state["brightness"] = val
        return web.json_response({"ok": True, "brightness": val})

    async def handle_schedule(request: web.Request) -> web.Response:
        if "sleep" in request.query:
            state["sleep_time"] = request.query["sleep"]
            state["next_sleep_epoch"] = 1797804000
        if "wake" in request.query:
            state["wake_time"] = request.query["wake"]
            state["next_wake_epoch"] = 1797832800
        if "enabled" in request.query:
            state["schedule_enabled"] = request.query["enabled"] == "true"
        elif "sleep" in request.query or "wake" in request.query:
            state["schedule_enabled"] = True
        return web.json_response(await status_payload())

    async def handle_open(request: web.Request) -> web.Response:
        app = request.query.get("app", "")
        if app not in ("homehq", "immich"):
            return web.json_response({"ok": False, "error": "bad_app"}, status=400)
        state["opened"].append(app)
        return web.json_response({"ok": True, "app": app})

    app = web.Application()
    app.router.add_get("/status", handle_status)
    app.router.add_post("/sleep", handle_sleep)
    app.router.add_post("/wake", handle_wake)
    app.router.add_post("/brightness", handle_brightness)
    app.router.add_post("/schedule", handle_schedule)
    app.router.add_post("/open", handle_open)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]  # type: ignore[union-attr]
    return runner, port, state


def test_status_from_dict_validation() -> None:
    """Reject malformed status payloads."""
    with pytest.raises(FrameNavError):
        FrameNavStatus.from_dict({"ok": False})
    parsed = FrameNavStatus.from_dict({"ok": True, "awake": True, "brightness": 180})
    assert parsed.awake is True
    assert parsed.brightness == 180


def test_client_full_lifecycle() -> None:
    """Exercise all FrameNavClient calls against a live HTTP server."""

    async def _run() -> None:
        runner, port, state = await _start_server()
        try:
            async with aiohttp.ClientSession() as session:
                client = FrameNavClient("127.0.0.1", port, session)

                status = await client.async_get_status()
                assert status.awake is True
                assert status.brightness == 205

                await client.async_sleep()
                assert state["awake"] is False

                await client.async_wake()
                assert state["awake"] is True

                await client.async_set_brightness(120)
                assert state["brightness"] == 120

                sched = await client.async_set_schedule(
                    sleep_time="22:30", wake_time="07:00", enabled=True
                )
                assert sched.schedule_enabled is True
                assert sched.sleep_time == "22:30"
                assert sched.wake_time == "07:00"
                assert sched.next_sleep_epoch == 1797804000

                await client.async_open_app("homehq")
                await client.async_open_app("immich")
                assert state["opened"] == ["homehq", "immich"]

                with pytest.raises(ValueError):
                    await client.async_set_brightness(256)
                with pytest.raises(ValueError):
                    await client.async_open_app("invalid")

                state["fail_status"] = True
                with pytest.raises(FrameNavError):
                    await client.async_get_status()
        finally:
            await runner.cleanup()

    asyncio.run(_run())


def test_client_connection_error() -> None:
    """Raise FrameNavConnectionError on closed port."""

    async def _run() -> None:
        async with aiohttp.ClientSession() as session:
            client = FrameNavClient("127.0.0.1", 1, session, timeout=0.5)
            with pytest.raises(FrameNavConnectionError):
                await client.async_get_status()

    asyncio.run(_run())
