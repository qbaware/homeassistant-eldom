"""A wrapper Eldom client uses whichever of the two clients is authenticaed."""

from http import HTTPStatus
import logging

import aiohttp
from eldom.client import Client as EldomClient
from ioteldom.client import Client as IoTEldomClient

from .const import (
    DEVICE_TYPE_CONVECTOR_HEATER_ELDOM,
    DEVICE_TYPE_CONVECTOR_HEATER_IOT_ELDOM,
    DEVICE_TYPE_E_BOILER_ELDOM,
    DEVICE_TYPE_FLAT_BOILER_ELDOM,
    DEVICE_TYPE_FLAT_BOILER_IOT_ELDOM,
    DEVICE_TYPE_NATURELA_BOILER_ELDOM,
    DEVICE_TYPE_SMART_BOILER_ELDOM,
    ELDOM_API,
    IOT_ELDOM_API,
)
from .eboiler_api import EBoilerClient
from .eldom_boiler import (
    EEldomBoiler,
    FlatEldomBoiler,
    FlatIoTEldomBoiler,
    NaturelaEldomBoiler,
    SmartEldomBoiler,
)
from .eldom_convector import EldomConvectorHeater, IoTEldomConvectorHeater

_LOGGER = logging.getLogger(__name__)


def _is_device_offline(err: Exception) -> bool:
    """Return True if a failed status request means that the device is offline.

    The API relays the request to the device and answers with 406 Not Acceptable
    if the device can't be reached. Other error responses, such as 401 or 403, are
    not about the device, so they must not be mistaken for an offline one.
    """
    if isinstance(err, aiohttp.ClientResponseError):
        return err.status == HTTPStatus.NOT_ACCEPTABLE
    return isinstance(err, (aiohttp.ClientConnectionError, TimeoutError))


class EldomClientWrapper:
    """An Eldom client wrapper that uses whichever of the two clients is authenticated."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        username: str,
        password: str,
        api: str,
    ) -> None:
        """Creates a wrapper Eldom client that operates based on which API is chosen."""
        self.username = username
        self.password = password
        self.api = api

        self.eldom_client = EldomClient(session)
        self.eboiler_client = EBoilerClient(session)
        self.iot_eldom_client = IoTEldomClient(session, username, password)

    async def login(self):
        """Try to login with the clients."""
        if self.api == ELDOM_API:
            await self.eldom_client.login(self.username, self.password)
        elif self.api == IOT_ELDOM_API:
            return

    async def is_connected(self):
        """Returns true if the corresponding API client is connected."""
        if self.api == ELDOM_API:
            return await self.eldom_client.is_connected()

        if self.api == IOT_ELDOM_API:
            return await self.iot_eldom_client.is_connected()

        raise ValueError("Invalid API")

    async def get_devices(self):
        """Fetches all devices from the connected API client."""
        (
            eldom_flat_boilers,
            eldom_smart_boilers,
            eldom_naturela_boilers,
            eldom_convector_heaters,
            eldom_e_boilers,
        ) = await self._fetch_eldom_data()
        (
            iot_eldom_convector_heaters,
            iot_eldom_flat_boilers,
        ) = await self._fetch_iot_eldom_data()

        return {
            DEVICE_TYPE_FLAT_BOILER_ELDOM: eldom_flat_boilers,
            DEVICE_TYPE_SMART_BOILER_ELDOM: eldom_smart_boilers,
            DEVICE_TYPE_NATURELA_BOILER_ELDOM: eldom_naturela_boilers,
            DEVICE_TYPE_CONVECTOR_HEATER_ELDOM: eldom_convector_heaters,
            DEVICE_TYPE_E_BOILER_ELDOM: eldom_e_boilers,
            DEVICE_TYPE_CONVECTOR_HEATER_IOT_ELDOM: iot_eldom_convector_heaters,
            DEVICE_TYPE_FLAT_BOILER_IOT_ELDOM: iot_eldom_flat_boilers,
        }

    async def _fetch_eldom_data(self):
        if self.api != ELDOM_API:
            return {}, {}, {}, {}, {}

        devices = await self.eldom_client.get_devices()

        flat_boilers: dict[str, FlatEldomBoiler] = {
            device.id: FlatEldomBoiler(
                device.id,
                await self.eldom_client.flat_boiler.get_flat_boiler_status(device.id),
                self.eldom_client,
            )
            for device in devices
            if device.deviceType == DEVICE_TYPE_FLAT_BOILER_ELDOM
        }

        smart_boilers: dict[str, SmartEldomBoiler] = {
            device.id: SmartEldomBoiler(
                device.id,
                await self.eldom_client.smart_boiler.get_smart_boiler_status(device.id),
                self.eldom_client,
            )
            for device in devices
            if device.deviceType == DEVICE_TYPE_SMART_BOILER_ELDOM
        }

        naturela_boilers: dict[str, NaturelaEldomBoiler] = {
            device.id: NaturelaEldomBoiler(
                device.id,
                await self.eldom_client.naturela_boiler.get_naturela_boiler_status(
                    device.id
                ),
                self.eldom_client,
            )
            for device in devices
            if device.deviceType == DEVICE_TYPE_NATURELA_BOILER_ELDOM
        }

        convector_heaters: dict[str, EldomConvectorHeater] = {
            device.id: EldomConvectorHeater(
                device.id,
                await self.eldom_client.convector_heater.get_convector_heater_status(
                    device.id
                ),
                self.eldom_client,
            )
            for device in devices
            if device.deviceType == DEVICE_TYPE_CONVECTOR_HEATER_ELDOM
        }

        e_boilers: dict[str, EEldomBoiler] = {
            device.id: EEldomBoiler(
                device.id,
                device.name,
                await self.eboiler_client.get_eboiler_status(device.id),
                self.eboiler_client,
            )
            for device in devices
            if device.deviceType == DEVICE_TYPE_E_BOILER_ELDOM
        }

        return (
            flat_boilers,
            smart_boilers,
            naturela_boilers,
            convector_heaters,
            e_boilers,
        )

    async def _fetch_iot_eldom_data(self):
        if self.api != IOT_ELDOM_API:
            return {}, {}

        devices = await self.iot_eldom_client.get_devices()

        convector_heaters: dict[str, IoTEldomConvectorHeater] = {
            device.uuid: IoTEldomConvectorHeater(
                device,
                await self._get_iot_device_status(
                    self.iot_eldom_client.convector_heater.get_convector_heater_status,
                    device,
                ),
                self.iot_eldom_client,
            )
            for device in devices
            if device.model == DEVICE_TYPE_CONVECTOR_HEATER_IOT_ELDOM
        }

        flat_boilers: dict[str, FlatIoTEldomBoiler] = {
            device.uuid: FlatIoTEldomBoiler(
                device,
                await self._get_iot_device_status(
                    self.iot_eldom_client.flat_boiler.get_flat_boiler_status,
                    device,
                ),
                self.iot_eldom_client,
            )
            for device in devices
            if device.model == DEVICE_TYPE_FLAT_BOILER_IOT_ELDOM
        }

        return convector_heaters, flat_boilers

    async def _get_iot_device_status(self, get_status, device):
        """Fetch a device's status with `get_status`, or None if it is offline.

        The status request is relayed to the device itself, so a device that has
        dropped off its WiFi makes it fail (e.g. with 406 Not Acceptable). That
        should only make this device unavailable, not fail the whole entry.
        """
        try:
            return await get_status(device)
        except (aiohttp.ClientError, TimeoutError) as err:
            if not _is_device_offline(err):
                raise
            _LOGGER.warning(
                "Device %s (%s) is not responding, marking it unavailable: %s",
                device.uuid,
                device.model,
                err,
            )
            return None
