"""Tests for setting up the integration and for the states of its entities."""

from http import HTTPStatus

import pytest
from pytest_homeassistant.common import MockConfigEntry

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from .conftest import setup, state
from .fake_eldom import FakeEldom


async def test_eldom_devices(hass: HomeAssistant, eldom_entry: MockConfigEntry) -> None:
    """All `myeldom.com` device types get entities with the right states."""
    await setup(hass, eldom_entry)
    assert eldom_entry.state is ConfigEntryState.LOADED

    for unique_id, mode, current, target in (
        ("flat-boiler", "eco", 45, 60),
        ("smart-boiler", "electric", 45, 55),
        ("naturela-boiler", "electric", 40, 50),
    ):
        boiler = state(hass, "water_heater", unique_id)
        assert boiler.state == mode
        assert boiler.attributes["current_temperature"] == current
        assert boiler.attributes["temperature"] == target
        assert state(hass, "switch", f"{unique_id}-powerful-switch").state == "off"

    convector = state(hass, "climate", "convector")
    assert convector.state == "heat"
    assert convector.attributes["current_temperature"] == 19
    assert convector.attributes["temperature"] == 22

    energy = state(hass, "sensor", "flat-boiler-day-energy-consumption-sensor")
    assert energy.state == "12"


async def test_iot_devices(hass: HomeAssistant, iot_entry: MockConfigEntry) -> None:
    """All `iot.myeldom.com` device types get entities with the right states."""
    await setup(hass, iot_entry)
    assert iot_entry.state is ConfigEntryState.LOADED

    convector = state(hass, "climate", "iot-convector")
    assert convector.state == "heat"
    assert convector.attributes["current_temperature"] == 19.5
    assert convector.attributes["temperature"] == 21

    boiler = state(hass, "water_heater", "iot-boiler")
    assert boiler.state == "eco"
    assert boiler.attributes["current_temperature"] == 73


async def test_unload(hass: HomeAssistant, any_entry: MockConfigEntry) -> None:
    """The integration can be unloaded and set up again."""
    await setup(hass, any_entry)
    assert await hass.config_entries.async_unload(any_entry.entry_id)
    assert any_entry.state is ConfigEntryState.NOT_LOADED
    assert await hass.config_entries.async_setup(any_entry.entry_id)
    assert any_entry.state is ConfigEntryState.LOADED


@pytest.mark.parametrize(
    ("failure", "expected"),
    [
        # Invalid credentials need the user, so there's no point in retrying.
        (HTTPStatus.UNAUTHORIZED, ConfigEntryState.SETUP_ERROR),
        (HTTPStatus.INTERNAL_SERVER_ERROR, ConfigEntryState.SETUP_RETRY),
        (TimeoutError(), ConfigEntryState.SETUP_RETRY),
    ],
)
async def test_failed_connection(
    hass: HomeAssistant,
    server: FakeEldom,
    any_entry: MockConfigEntry,
    failure: HTTPStatus | Exception,
    expected: ConfigEntryState,
) -> None:
    """The setup is retried, unless the credentials are invalid."""
    server.failures = {"/api/device/getmy": failure, "/api/authenticate": failure}
    await setup(hass, any_entry)
    assert any_entry.state is expected


@pytest.mark.parametrize(
    "failure",
    [HTTPStatus.NOT_ACCEPTABLE, HTTPStatus.GATEWAY_TIMEOUT, TimeoutError()],
)
async def test_offline_iot_device(
    hass: HomeAssistant,
    server: FakeEldom,
    iot_entry: MockConfigEntry,
    failure: HTTPStatus | Exception,
) -> None:
    """An offline device is unavailable, and doesn't affect the other devices."""
    server.failures = {"iot-convector": failure}
    await setup(hass, iot_entry)
    assert iot_entry.state is ConfigEntryState.LOADED
    assert state(hass, "climate", "iot-convector").state == "unavailable"
    assert state(hass, "water_heater", "iot-boiler").state == "eco"


async def test_mixed_up_iot_status(
    hass: HomeAssistant, server: FakeEldom, iot_entry: MockConfigEntry
) -> None:
    """A boiler that gets the reply of another request doesn't affect other devices."""
    server.mixed_up = {("iot-boiler", "GetStatus")}
    await setup(hass, iot_entry)
    assert iot_entry.state is ConfigEntryState.LOADED
    assert state(hass, "water_heater", "iot-boiler").state == "unavailable"
    assert state(hass, "climate", "iot-convector").state == "heat"


async def test_iot_server_error(
    hass: HomeAssistant, server: FakeEldom, iot_entry: MockConfigEntry
) -> None:
    """A server error isn't mistaken for an offline device."""
    server.failures = {"iot-convector": HTTPStatus.INTERNAL_SERVER_ERROR}
    await setup(hass, iot_entry)
    assert iot_entry.state is ConfigEntryState.SETUP_RETRY
