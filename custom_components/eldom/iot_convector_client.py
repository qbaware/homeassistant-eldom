"""IoT Eldom convector heater client with half-degree support.

The client in `pyeldom` has two limitations when setting the temperature:
- it's documented and used only with whole degrees,
- every request also sends hardcoded values of the tariff hours, system settings and
  child lock, so changing the temperature may overwrite what is set on the heater.

This client keeps the last raw status of each heater and sends back the settings that
the heater reports, e.g., the child lock.
"""

from typing import Any

from homeassistant.exceptions import HomeAssistantError
from ioteldom.constants import BASE_URL
from ioteldom.convector_heater import ConvectorHeaterClient
from ioteldom.crc import crc32
from ioteldom.crypto import parse_reply
from ioteldom.models import (
    ConvectorHeaterDetails,
    ConvectorHeaterStateChangeResponse,
    Device,
)

TEMPERATURE_STEP = 0.5

# Settings that the API expects along with the target temperature. The values are the
# ones hardcoded in pyeldom and are used only if the heater doesn't report its own.
# Heaters are known to report `Lock`, but not the other settings.
DEFAULT_SETTINGS = {
    "AutoTimeSet": "1",
    "Rate1": "06:00",
    "Rate2": "22:00",
    "SystemSettings": "1, 2, 2, 0",
    "Lock": "0",
}

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:144.0) "
    "Gecko/20100101 Firefox/144.0"
)


def round_to_step(temperature: float) -> float:
    """Round a temperature to the nearest half degree."""
    return round(temperature / TEMPERATURE_STEP) * TEMPERATURE_STEP


def _only_fields_of(model: type, reply: dict[str, Any]) -> dict[str, Any]:
    """Keep only the reply fields that the given dataclass knows."""
    return {k: v for k, v in reply.items() if k in model.__dataclass_fields__}


class HalfDegreeConvectorHeaterClient(ConvectorHeaterClient):
    """A convector heater client that can set half degrees and keeps other settings."""

    def __init__(self, session, token_provider) -> None:
        """Initialize the client."""
        super().__init__(session, token_provider)
        self._last_status: dict[str, dict[str, Any]] = {}

    async def _request(self, device: Device, fields: dict[str, str]) -> dict[str, Any]:
        """Send a request to the heater and return the parsed reply."""
        payload = {"ID": device.pairTok, **fields, "CID": "1"}
        payload["CRC"] = crc32(payload)

        response = await self.session.post(
            f"{BASE_URL}/api/direct-req",
            json=payload,
            headers={
                "ionic-idd": device.uuid,
                "Authorization": f"Bearer {await self.token_provider.provide()}",
                "User-Agent": USER_AGENT,
                "Content-Type": "application/json",
            },
        )
        response.raise_for_status()

        return parse_reply(await response.text())

    async def get_convector_heater_status(
        self, device: Device
    ) -> ConvectorHeaterDetails:
        """Get the status of a heater and remember it."""
        reply = await self._request(device, {"Req": "GetStatus"})
        self._last_status[device.uuid] = reply

        return ConvectorHeaterDetails(**_only_fields_of(ConvectorHeaterDetails, reply))

    async def set_convector_heater_temperature(
        self, device: Device, temperature: float
    ) -> ConvectorHeaterStateChangeResponse:
        """Set the target temperature in half-degree steps.

        Raises HomeAssistantError if the heater refuses the change.
        """
        status = self._last_status.get(device.uuid, {})
        settings = {
            name: str(status.get(name, default))
            for name, default in DEFAULT_SETTINGS.items()
        }

        reply = await self._request(
            device,
            {
                "Req": "SetParams",
                "TSet": f"{round_to_step(temperature):g}",
                **settings,
            },
        )

        if str(reply.get("Code", "0")) != "0":
            raise HomeAssistantError(
                f"Eldom heater {device.uuid[-4:]} refused temperature {temperature}: "
                f"{reply.get('Reason', 'unknown reason')} (code {reply['Code']})"
            )

        return ConvectorHeaterStateChangeResponse(
            **_only_fields_of(ConvectorHeaterStateChangeResponse, reply)
        )
