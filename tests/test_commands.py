"""Tests for controlling the devices.

Each test calls a Home Assistant service, checks the request that reaches the Eldom
server, and then checks that the entity shows the new state.
"""

from typing import Any

import pytest
from pytest_homeassistant.common import MockConfigEntry

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .conftest import entity_id, setup, state
from .fake_eldom import FakeEldom

SET_TEMPERATURE = "water_heater.set_temperature"
SET_MODE = "water_heater.set_operation_mode"


async def call(
    hass: HomeAssistant, service: str, unique_id: str, data: dict[str, Any]
) -> None:
    """Call a service for an entity."""
    platform, name = service.split(".")
    target = {"entity_id": entity_id(hass, platform, unique_id)}
    await hass.services.async_call(platform, name, target | data, blocking=True)
    await hass.async_block_till_done()


@pytest.mark.parametrize(
    ("unique_id", "service", "temperature", "command", "field"),
    [
        (
            "flat-boiler",
            SET_TEMPERATURE,
            65,
            "flatboiler/setTemperature",
            "temperature",
        ),
        (
            "smart-boiler",
            SET_TEMPERATURE,
            65,
            "smartboiler/setTemperature",
            "temperature",
        ),
        ("naturela-boiler", SET_TEMPERATURE, 65, "boiler/save", "elSetTemp"),
        (
            "electric-boiler",
            SET_TEMPERATURE,
            70,
            "eboiler/setTemperature",
            "temperature",
        ),
        (
            "convector",
            "climate.set_temperature",
            24,
            "panelconvector/setTemperature",
            "temperature",
        ),
    ],
)
async def test_eldom_temperature(
    hass: HomeAssistant,
    server: FakeEldom,
    eldom_entry: MockConfigEntry,
    unique_id: str,
    service: str,
    temperature: int,
    command: str,
    field: str,
) -> None:
    """The target temperature of `myeldom.com` devices can be set."""
    await setup(hass, eldom_entry)
    await call(hass, service, unique_id, {"temperature": temperature})

    [(name, payload)] = server.commands
    assert name == command
    assert payload[field] == temperature
    assert payload["deviceId"] == unique_id
    entity = state(hass, service.split(".")[0], unique_id)
    assert entity.attributes["temperature"] == temperature


@pytest.mark.parametrize(
    ("unique_id", "service", "data", "command", "sent", "shown"),
    [
        (
            "flat-boiler",
            SET_MODE,
            {"operation_mode": "high_demand"},
            "flatboiler",
            3,
            "high_demand",
        ),
        ("smart-boiler", "water_heater.turn_off", {}, "smartboiler", 0, "off"),
        ("naturela-boiler", SET_MODE, {"operation_mode": "eco"}, "boiler", 2, "eco"),
        (
            "electric-boiler",
            SET_MODE,
            {"operation_mode": "timers"},
            "eboiler",
            2,
            "timers",
        ),
        ("electric-boiler", "water_heater.turn_off", {}, "eboiler", 128, "off"),
        ("convector", "climate.turn_off", {}, "panelconvector", 0, "off"),
    ],
)
async def test_eldom_mode(
    hass: HomeAssistant,
    server: FakeEldom,
    eldom_entry: MockConfigEntry,
    unique_id: str,
    service: str,
    data: dict[str, Any],
    command: str,
    sent: int,
    shown: str,
) -> None:
    """The mode of `myeldom.com` devices can be changed."""
    await setup(hass, eldom_entry)
    await call(hass, service, unique_id, data)

    payload = {"deviceId": unique_id, "state": sent}
    assert server.commands == [(f"{command}/setState", payload)]
    assert state(hass, service.split(".")[0], unique_id).state == shown


@pytest.mark.parametrize(
    ("unique_id", "command"),
    [("flat-boiler", "flatboiler"), ("electric-boiler", "eboiler")],
)
async def test_eldom_powerful_mode(
    hass: HomeAssistant,
    server: FakeEldom,
    eldom_entry: MockConfigEntry,
    unique_id: str,
    command: str,
) -> None:
    """The powerful mode can be turned on."""
    await setup(hass, eldom_entry)
    await call(hass, "switch.turn_on", f"{unique_id}-powerful-switch", {})
    payload = {"deviceId": unique_id, "heater": True}
    assert server.commands == [(f"{command}/setHeater", payload)]


async def test_electric_boiler_smart_control(
    hass: HomeAssistant, server: FakeEldom, eldom_entry: MockConfigEntry
) -> None:
    """The "Smart control" mode of electric boilers can be changed."""
    await setup(hass, eldom_entry)
    unique_id = "electric-boiler-smart-control-mode-select"
    await call(hass, "select.select_option", unique_id, {"option": "power"})

    [(name, payload)] = server.commands
    assert name == "eboiler/save"
    assert (payload["deviceId"], payload["smartControl"]) == ("electric-boiler", 2)
    assert (payload["state"], payload["elSetTemp"]) == (1, 65)
    assert state(hass, "select", unique_id).state == "power"


@pytest.mark.parametrize(
    ("temperature", "sent", "shown"),
    [(24, "24", 24), (20.5, "20.5", 20.5), (20.3, "20.5", 20.5)],
)
async def test_iot_temperature(
    hass: HomeAssistant,
    server: FakeEldom,
    iot_entry: MockConfigEntry,
    temperature: float,
    sent: str,
    shown: float,
) -> None:
    """The temperature of IoT convector heaters can be set in steps of 0.5 degrees."""
    await setup(hass, iot_entry)
    data = {"temperature": temperature}
    await call(hass, "climate.set_temperature", "iot-convector", data)

    [(device_id, payload)] = server.commands
    assert device_id == "iot-convector"
    assert (payload["Req"], payload["TSet"]) == ("SetParams", sent)
    attributes = state(hass, "climate", "iot-convector").attributes
    assert attributes["temperature"] == shown
    assert attributes["target_temp_step"] == 0.5


async def test_iot_temperature_keeps_child_lock(
    hass: HomeAssistant, server: FakeEldom, iot_entry: MockConfigEntry
) -> None:
    """Setting the temperature keeps the child lock, even if it was just turned on."""
    await setup(hass, iot_entry)
    server.iot_devices["iot-convector"]["Lock"] = "1"
    data = {"temperature": 24}
    await call(hass, "climate.set_temperature", "iot-convector", data)
    assert server.iot_devices["iot-convector"]["Lock"] == "1"


async def test_iot_temperature_refused(
    hass: HomeAssistant, server: FakeEldom, iot_entry: MockConfigEntry
) -> None:
    """If the heater refuses a temperature, there's an error and the old one is shown."""
    await setup(hass, iot_entry)
    server.refuse_commands = True
    data = {"temperature": 24}
    with pytest.raises(HomeAssistantError, match="REFUSED"):
        await call(hass, "climate.set_temperature", "iot-convector", data)
    assert state(hass, "climate", "iot-convector").attributes["temperature"] == 21


@pytest.mark.parametrize(
    ("unique_id", "service", "data", "sent", "shown"),
    [
        ("iot-convector", "climate.turn_off", {}, "Off", "off"),
        ("iot-boiler", "water_heater.turn_off", {}, "Off", "off"),
        (
            "iot-boiler",
            SET_MODE,
            {"operation_mode": "performance"},
            "Powerfull",
            "performance",
        ),
        (
            "iot-boiler",
            SET_MODE,
            {"operation_mode": "electric"},
            "ExtraSave",
            "electric",
        ),
    ],
)
async def test_iot_mode(
    hass: HomeAssistant,
    server: FakeEldom,
    iot_entry: MockConfigEntry,
    unique_id: str,
    service: str,
    data: dict[str, Any],
    sent: str,
    shown: str,
) -> None:
    """The mode of IoT devices can be changed."""
    await setup(hass, iot_entry)
    await call(hass, service, unique_id, data)

    [(device_id, payload)] = server.commands
    assert (device_id, payload["Req"]) == (unique_id, sent)
    assert state(hass, service.split(".")[0], unique_id).state == shown
