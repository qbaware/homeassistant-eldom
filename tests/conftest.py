"""Fixtures and helpers for the Eldom integration tests.

The tests run a real Home Assistant instance with the real `pyeldom` version from the
manifest. Only the replies of the Eldom servers are fake.
"""

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.eldom.const import CONF_API, DOMAIN, ELDOM_API, IOT_ELDOM_API
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er

from .fake_eldom import FakeEldom


@pytest.fixture
def server(aioclient_mock: AiohttpClientMocker) -> FakeEldom:
    """Return the fake Eldom servers."""
    return FakeEldom(aioclient_mock)


def make_entry(api: str) -> MockConfigEntry:
    """Create a config entry for one of the two APIs."""
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id=f"user@example.com-{api}",
        data={
            CONF_USERNAME: "user@example.com",
            CONF_PASSWORD: "test-password",
            CONF_API: api,
        },
    )


@pytest.fixture(params=[ELDOM_API, IOT_ELDOM_API])
def any_entry(server: FakeEldom, request: pytest.FixtureRequest) -> MockConfigEntry:
    """Return a config entry, once for each of the two APIs."""
    return make_entry(request.param)


@pytest.fixture
def eldom_entry(server: FakeEldom) -> MockConfigEntry:
    """Return a `myeldom.com` config entry."""
    return make_entry(ELDOM_API)


@pytest.fixture
def iot_entry(server: FakeEldom) -> MockConfigEntry:
    """Return an `iot.myeldom.com` config entry."""
    return make_entry(IOT_ELDOM_API)


async def setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Set up the integration."""
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def entity_id(hass: HomeAssistant, platform: str, unique_id: str) -> str:
    """Return the ID of an entity."""
    result = er.async_get(hass).async_get_entity_id(platform, DOMAIN, unique_id)
    assert result, f"There's no {platform} entity with unique ID {unique_id}"
    return result


def state(hass: HomeAssistant, platform: str, unique_id: str) -> State:
    """Return the state of an entity."""
    result = hass.states.get(entity_id(hass, platform, unique_id))
    assert result
    return result
