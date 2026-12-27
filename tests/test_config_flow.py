"""Tests for the config flow."""

from http import HTTPStatus

from pytest_homeassistant.common import MockConfigEntry

from custom_components.eldom.const import DOMAIN
from homeassistant.config_entries import SOURCE_USER, ConfigFlowResult
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .fake_eldom import FakeEldom


async def submit(hass: HomeAssistant, entry: MockConfigEntry) -> ConfigFlowResult:
    """Open the form and submit it with the data of the entry."""
    form = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert form["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        form["flow_id"], dict(entry.data)
    )
    await hass.async_block_till_done()
    return result


async def test_success(hass: HomeAssistant, any_entry: MockConfigEntry) -> None:
    """Valid credentials create an entry."""
    result = await submit(hass, any_entry)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "user@example.com"
    assert result["data"] == any_entry.data


async def test_already_configured(
    hass: HomeAssistant, any_entry: MockConfigEntry
) -> None:
    """The same account can't be added twice."""
    any_entry.add_to_hass(hass)
    result = await submit(hass, any_entry)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_no_connection(
    hass: HomeAssistant, server: FakeEldom, any_entry: MockConfigEntry
) -> None:
    """The form is shown again with an error if the API can't be reached."""
    failure = HTTPStatus.INTERNAL_SERVER_ERROR
    server.failures = {"/api/device/getmy": failure, "/api/authenticate": failure}
    result = await submit(hass, any_entry)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"]["base"]
