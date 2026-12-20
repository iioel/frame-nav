"""Unit tests for Frame Nav coordinator, entities, setup, and config flow."""

from __future__ import annotations

import asyncio
from datetime import datetime, time, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.frame_nav import async_setup_entry, async_unload_entry
from custom_components.frame_nav.api import FrameNavConnectionError, FrameNavError, FrameNavStatus
from custom_components.frame_nav.button import FrameNavLaunchButton
from custom_components.frame_nav.config_flow import FrameNavConfigFlow, FrameNavOptionsFlow
from custom_components.frame_nav.const import CONF_SCAN_INTERVAL, DOMAIN
from custom_components.frame_nav.coordinator import FrameNavCoordinator
from custom_components.frame_nav.light import FrameNavDisplayLight
from custom_components.frame_nav.sensor import FrameNavScheduleSensor
from custom_components.frame_nav.switch import FrameNavScheduleSwitch
from custom_components.frame_nav.time import FrameNavScheduleTime
from homeassistant.components.light import ATTR_BRIGHTNESS
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.helpers.update_coordinator import UpdateFailed


def _sample_status(**overrides) -> FrameNavStatus:
    defaults = dict(
        awake=True,
        brightness=205,
        schedule_enabled=True,
        sleep_time="22:30",
        wake_time="07:00",
        next_sleep_epoch=1797802200,
        next_wake_epoch=1797832800,
    )
    defaults.update(overrides)
    return FrameNavStatus(**defaults)


def _make_entry(
    entry_id: str = "e1",
    title: str = "Living Frame",
    host: str = "192.168.44.149",
    port: int = 8085,
    options: dict | None = None,
) -> SimpleNamespace:
    unloads: list = []
    return SimpleNamespace(
        entry_id=entry_id,
        domain=DOMAIN,
        title=title,
        state=ConfigEntryState.SETUP_IN_PROGRESS,
        data={CONF_NAME: title, CONF_HOST: host, CONF_PORT: port},
        options=options or {},
        async_on_unload=lambda cb: unloads.append(cb),
        add_update_listener=lambda cb: cb,
        _unloads=unloads,
    )


def _async_run_hass_job(job, *args, **kwargs):
    res = job.target(*args)
    if asyncio.iscoroutine(res):
        return asyncio.ensure_future(res)
    return None


def _make_hass(loop: asyncio.AbstractEventLoop | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        loop=loop,
        data={},
        state=None,
        is_running=True,
        is_stopping=False,
        bus=SimpleNamespace(
            async_listen_once=lambda *args, **kwargs: (lambda: None),
        ),
        async_run_hass_job=_async_run_hass_job,
        async_create_task=lambda coro, *args, **kwargs: asyncio.ensure_future(coro),
        async_create_background_task=lambda coro, *args, **kwargs: asyncio.ensure_future(coro),
        config_entries=SimpleNamespace(
            async_entries=lambda domain=None: [],
        ),
    )


def _mock_coordinator(
    status: FrameNavStatus | None = None,
    loop: asyncio.AbstractEventLoop | None = None,
) -> FrameNavCoordinator:
    client = AsyncMock()
    client.async_get_status.return_value = status or _sample_status()
    coord = FrameNavCoordinator(_make_hass(loop), client, "Frame", 30, _make_entry())
    coord.data = client.async_get_status.return_value
    return coord


def test_coordinator_update_and_failure() -> None:
    """Coordinator propagates FrameNavError as UpdateFailed."""

    async def _run() -> None:
        coord = _mock_coordinator(loop=asyncio.get_running_loop())
        res = await coord._async_update_data()
        assert res.brightness == 205

        coord.client.async_get_status.side_effect = FrameNavError("boom")
        with pytest.raises(UpdateFailed):
            await coord._async_update_data()

    asyncio.run(_run())


def test_entities_behavior() -> None:
    """Exercise light, switch, time, button, and sensor entities."""

    async def _run() -> None:
        coord = _mock_coordinator(loop=asyncio.get_running_loop())
        entry = _make_entry()

        light = FrameNavDisplayLight(coord, entry)  # type: ignore[arg-type]
        assert light.is_on is True
        assert light.brightness == 205
        await light.async_turn_off()
        coord.client.async_sleep.assert_awaited_once()
        await light.async_turn_on(**{ATTR_BRIGHTNESS: 140})
        coord.client.async_wake.assert_awaited_once()
        coord.client.async_set_brightness.assert_awaited_once_with(140)

        sw = FrameNavScheduleSwitch(coord, entry)  # type: ignore[arg-type]
        assert sw.is_on is True
        await sw.async_turn_off()
        coord.client.async_set_schedule.assert_awaited_with(enabled=False)
        await sw.async_turn_on()
        coord.client.async_set_schedule.assert_awaited_with(enabled=True)

        sleep_t = FrameNavScheduleTime(coord, entry, "sleep_time")  # type: ignore[arg-type]
        wake_t = FrameNavScheduleTime(coord, entry, "wake_time")  # type: ignore[arg-type]
        assert sleep_t.native_value == time(22, 30)
        assert wake_t.native_value == time(7, 0)
        await sleep_t.async_set_value(time(23, 15))
        coord.client.async_set_schedule.assert_awaited_with(sleep_time="23:15")
        await wake_t.async_set_value(time(6, 45))
        coord.client.async_set_schedule.assert_awaited_with(wake_time="06:45")

        btn_hq = FrameNavLaunchButton(coord, entry, "homehq", "open_homehq")  # type: ignore[arg-type]
        btn_im = FrameNavLaunchButton(coord, entry, "immich", "open_immich")  # type: ignore[arg-type]
        await btn_hq.async_press()
        await btn_im.async_press()
        assert [c.args for c in coord.client.async_open_app.await_args_list] == [
            ("homehq",),
            ("immich",),
        ]

        s_sleep = FrameNavScheduleSensor(
            coord, entry, "next_sleep_epoch", "next_sleep"  # type: ignore[arg-type]
        )
        assert s_sleep.native_value == datetime.fromtimestamp(1797802200, tz=timezone.utc)
        coord.data = _sample_status(next_sleep_epoch=0)
        assert s_sleep.native_value is None

    asyncio.run(_run())


def test_config_and_options_flow(monkeypatch: pytest.MonkeyPatch) -> None:
    """Exercise ConfigFlow success and error paths plus OptionsFlow."""

    async def _run() -> None:
        flow = FrameNavConfigFlow()
        flow.hass = _make_hass(asyncio.get_running_loop())  # type: ignore[assignment]
        flow.async_set_unique_id = AsyncMock()  # type: ignore[method-assign]
        flow._abort_if_unique_id_configured = lambda: None  # type: ignore[method-assign]

        form = await flow.async_step_user(None)
        assert form["type"] == "form"

        fake_client = AsyncMock()
        monkeypatch.setattr(
            "custom_components.frame_nav.config_flow.FrameNavClient",
            lambda host, port, session: fake_client,
        )
        monkeypatch.setattr(
            "custom_components.frame_nav.config_flow.async_get_clientsession",
            lambda hass: None,
        )

        # Connection failure
        fake_client.async_get_status.side_effect = FrameNavConnectionError("down")
        res = await flow.async_step_user(
            {CONF_NAME: "Kitchen", CONF_HOST: "192.168.44.149", CONF_PORT: 8085}
        )
        assert res["errors"]["base"] == "cannot_connect"

        # Bad payload
        fake_client.async_get_status.side_effect = FrameNavError("bad")
        res = await flow.async_step_user(
            {CONF_NAME: "Kitchen", CONF_HOST: "192.168.44.149", CONF_PORT: 8085}
        )
        assert res["errors"]["base"] == "invalid_response"

        # Success
        fake_client.async_get_status.side_effect = None
        fake_client.async_get_status.return_value = _sample_status()
        res = await flow.async_step_user(
            {CONF_NAME: "Kitchen", CONF_HOST: "192.168.44.149", CONF_PORT: 8085}
        )
        assert res["type"] == "create_entry"
        assert res["title"] == "Kitchen"
        assert res["data"][CONF_HOST] == "192.168.44.149"

        entry = _make_entry(options={CONF_SCAN_INTERVAL: 45})
        opt = FrameNavConfigFlow.async_get_options_flow(entry)  # type: ignore[arg-type]
        assert isinstance(opt, FrameNavOptionsFlow)
        opt_res = await opt.async_step_init({CONF_SCAN_INTERVAL: 15})
        assert opt_res["type"] == "create_entry"
        assert opt_res["data"][CONF_SCAN_INTERVAL] == 15

    asyncio.run(_run())


def test_setup_and_unload_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify async_setup_entry and async_unload_entry wire up coordinator and platforms."""

    async def _run() -> None:
        fake_client = AsyncMock()
        fake_client.async_get_status.return_value = _sample_status()
        monkeypatch.setattr(
            "custom_components.frame_nav.FrameNavClient",
            lambda host, port, session: fake_client,
        )
        monkeypatch.setattr(
            "custom_components.frame_nav.async_get_clientsession",
            lambda hass: None,
        )

        forwarded = []
        unloaded = []

        async def forward(entry, platforms):
            forwarded.extend(platforms)

        async def unload(entry, platforms):
            unloaded.extend(platforms)
            return True

        hass = _make_hass(asyncio.get_running_loop())
        hass.config_entries = SimpleNamespace(
            async_forward_entry_setups=forward,
            async_unload_platforms=unload,
        )
        entry = _make_entry()
        assert await async_setup_entry(hass, entry) is True  # type: ignore[arg-type]
        assert entry.entry_id in hass.data[DOMAIN]
        assert len(forwarded) == 5

        assert await async_unload_entry(hass, entry) is True  # type: ignore[arg-type]
        assert entry.entry_id not in hass.data[DOMAIN]
        assert len(unloaded) == 5

    asyncio.run(_run())
