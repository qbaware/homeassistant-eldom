"""Eldom convector heater objects."""

import logging

from eldom.client import Client as EldomClient
from eldom.models import ConvectorHeaterDetails as EldomConvectorHeaterDetails
from ioteldom.client import Client as IoTEldomClient
from ioteldom.convector_heater import TEMPERATURE_STEP
from ioteldom.models import (
    ConvectorHeaterDetails as IoTEldomConvectorHeaterDetails,
    Device as IoTEldomConvectorHeaterDevice,
)

from homeassistant.components.climate import HVACMode

ELDOM_OPERATION_MODES = {0: HVACMode.OFF, 1: HVACMode.HEAT}
IOT_ELDOM_OPERATION_MODES = {"0": HVACMode.OFF, "16": HVACMode.HEAT}
# The ELDOM app (HTRCNV checkDeviceStatuses) splits Operation into a
# high-nibble operating mode and low-nibble flags. Keep command IDs separate:
# pyeldom only implements the On/Off commands, not schedule activation.
IOT_ELDOM_BASE_MODES = {
    0: (HVACMode.OFF, "off"),
    1: (HVACMode.HEAT, "manual"),
    2: (HVACMode.AUTO, "weekly_program"),
    3: (HVACMode.AUTO, "timer"),
}

MAX_TEMP = 35
MIN_TEMP = 5

_LOGGER = logging.getLogger(__name__)


class EldomConvectorHeater:
    """An Eldom convector heater representation object."""

    def __init__(
        self,
        id: int,
        convector_heater_details: EldomConvectorHeaterDetails,
        eldom_client: EldomClient,
    ) -> None:
        """Initialize the heater."""
        self._id = id
        self._convector_heater_details = convector_heater_details
        self._eldom_client = eldom_client

    @property
    def id(self) -> int:
        """Retrieve the heater's ID."""
        return self._id

    @property
    def device_id(self) -> str:
        """Retrieve the heater's device ID."""
        return self._convector_heater_details.DeviceID

    @property
    def name(self) -> str:
        """Retrieve the heater's name."""
        return f"Convector Heater ({self._convector_heater_details.DeviceID[-4:]})"

    @property
    def type(self) -> int:
        """Retrieve the heater's type."""
        return self._convector_heater_details.Type

    @property
    def software_version(self) -> str:
        """Retrieve the heater's software version."""
        return self._convector_heater_details.SoftwareVersion

    @property
    def hardware_version(self) -> str:
        """Retrieve the heater's hardware version."""
        return self._convector_heater_details.HardwareVersion

    @property
    def operation_modes(self) -> list[HVACMode]:
        """Retrieve the heater's operation modes. Modes are: Off, Heat."""
        return list(ELDOM_OPERATION_MODES.values())

    @property
    def max_temperature(self) -> float:
        """Retrieve the heater's maximum temperature."""
        return MAX_TEMP

    @property
    def min_temperature(self) -> float:
        """Retrieve the heater's minimum temperature."""
        return MIN_TEMP

    @property
    def current_temperature(self) -> float:
        """Retrieve the heater's current temperature."""
        return self._convector_heater_details.AmbientTemp

    @property
    def target_temperature(self) -> float:
        """Retrieve the heater's target temperature."""
        return self._convector_heater_details.SetTemp

    @property
    def powerful_enabled(self) -> bool:
        """Retrieve whether the heater's powerful mode is enabled."""
        return self._convector_heater_details.BoostHeating

    @property
    def day_energy_consumption(self) -> float:
        """Retrieve the heater's day energy consumption."""
        return self._convector_heater_details.EnergyD

    @property
    def night_energy_consumption(self) -> float:
        """Retrieve the heater's night energy consumption."""
        return self._convector_heater_details.EnergyN

    @property
    def current_operation(self) -> HVACMode:
        """Return current operation ie. Off or Heat."""
        return ELDOM_OPERATION_MODES.get(
            self._convector_heater_details.State, "Unknown"
        )

    @property
    def power_level(self) -> int:
        """Retrieve the heating level of the heater."""
        return self._convector_heater_details.Power

    async def turn_on(self) -> None:
        """Turn the heater on."""
        await self.set_operation_mode(HVACMode.HEAT)

    async def turn_off(self) -> None:
        """Turn the heater off."""
        await self.set_operation_mode(HVACMode.OFF)

    async def set_operation_mode(self, operation_mode: HVACMode) -> None:
        """Set new target operation mode."""
        if operation_mode not in ELDOM_OPERATION_MODES.values():
            raise ValueError("Operation mode not supported")

        operation_mode_id = {v: k for k, v in ELDOM_OPERATION_MODES.items()}[
            operation_mode
        ]

        self._convector_heater_details.State = operation_mode_id

        await self._eldom_client.convector_heater.set_convector_heater_state(
            self.device_id, operation_mode_id
        )

    async def set_temperature(self, temperature: float) -> None:
        """Set the temperature of the heater."""
        self._convector_heater_details.SetTemp = temperature

        await self._eldom_client.convector_heater.set_convector_heater_temperature(
            self.device_id, temperature
        )


class IoTEldomConvectorHeater:
    """An IoT Eldom convector heater representation object."""

    def __init__(
        self,
        device: IoTEldomConvectorHeaterDevice,
        convector_heater_details: IoTEldomConvectorHeaterDetails | None,
        iot_eldom_client: IoTEldomClient,
    ) -> None:
        """Initialize the heater."""
        self._convector_heater_device = device
        self._convector_heater_details = convector_heater_details
        self._iot_eldom_client = iot_eldom_client

    @property
    def available(self) -> bool:
        """Return False if the heater did not respond to the last status request."""
        return self._convector_heater_details is not None

    @property
    def id(self) -> int:
        """Retrieve the heater's ID."""
        return self._convector_heater_device.uuid

    @property
    def device_id(self) -> str:
        """Retrieve the heater's device ID."""
        return self._convector_heater_device.uuid

    @property
    def name(self) -> str:
        """Retrieve the heater's name."""
        return f"Convector Heater ({self._convector_heater_device.uuid[-4:]})"

    @property
    def type(self) -> str:
        """Retrieve the heater's type."""
        return self._convector_heater_device.model

    @property
    def operation_modes(self) -> list[HVACMode]:
        """Offer existing controls and reflect an active automatic programme.

        AUTO can be retained while already active, but activating a programme
        from another mode is left to the manufacturer's app.
        """
        modes = list(IOT_ELDOM_OPERATION_MODES.values())
        if self.current_operation == HVACMode.AUTO:
            modes.append(HVACMode.AUTO)
        return modes

    @property
    def max_temperature(self) -> float:
        """Retrieve the heater's maximum temperature."""
        return MAX_TEMP

    @property
    def min_temperature(self) -> float:
        """Retrieve the heater's minimum temperature."""
        return MIN_TEMP

    @property
    def temperature_step(self) -> float:
        """Retrieve the step in which the target temperature can be set."""
        return TEMPERATURE_STEP

    @property
    def current_temperature(self) -> float | None:
        """Retrieve the heater's current temperature."""
        if not self.available:
            return None
        return float(self._convector_heater_details.T) / 10

    @property
    def target_temperature(self) -> float | None:
        """Retrieve the heater's target temperature."""
        if not self.available:
            return None
        return float(self._convector_heater_details.TSet) / 10

    @property
    def day_energy_consumption(self) -> int | None:
        """Retrieve the heater's total day tariff energy consumption in Wh."""
        if not self.available:
            return None
        return int(self._convector_heater_details.TotPower1)

    @property
    def night_energy_consumption(self) -> int | None:
        """Retrieve the heater's total night tariff energy consumption in Wh."""
        if not self.available:
            return None
        return int(self._convector_heater_details.TotPower2)

    @property
    def current_operation(self) -> HVACMode | None:
        """Decode operating mode independently from flags such as sleep."""
        mode = self._base_operation
        return IOT_ELDOM_BASE_MODES[mode][0] if mode in IOT_ELDOM_BASE_MODES else None

    @property
    def _base_operation(self) -> int | None:
        """Mirror the app's Math.floor(Operation / 16) for valid byte values."""
        value = self.operation_code
        if value is None or not value.isascii() or not value.isdecimal():
            return None
        operation = int(value)
        return operation // 16 if 0 <= operation <= 255 else None

    @property
    def operation_name(self) -> str | None:
        """Distinguish weekly programming from timer and manual operation."""
        mode = self._base_operation
        return IOT_ELDOM_BASE_MODES[mode][1] if mode in IOT_ELDOM_BASE_MODES else None

    @property
    def operation_code(self) -> str | None:
        """Keep unrecognised manufacturer modes available for diagnostics."""
        if not self.available:
            return None
        return str(self._convector_heater_details.Operation)

    async def turn_on(self) -> None:
        """Turn the heater on."""
        await self.set_operation_mode(HVACMode.HEAT)

    async def turn_off(self) -> None:
        """Turn the heater off."""
        await self.set_operation_mode(HVACMode.OFF)

    async def set_operation_mode(self, operation_mode: HVACMode) -> None:
        """Set new target operation mode."""
        if operation_mode == HVACMode.AUTO:
            if self.current_operation == HVACMode.AUTO:
                return  # Retain the active programme without sending a command.
            raise ValueError("Activate the programme in the Eldom app")
        if operation_mode not in IOT_ELDOM_OPERATION_MODES.values():
            raise ValueError("Operation mode not supported")

        operation_mode_id = {v: k for k, v in IOT_ELDOM_OPERATION_MODES.items()}[
            operation_mode
        ]

        if self.available:
            self._convector_heater_details.Operation = operation_mode_id

        await self._iot_eldom_client.convector_heater.set_convector_heater_state(
            self._convector_heater_device, int(operation_mode_id)
        )

    async def set_temperature(self, temperature: float) -> None:
        """Set the temperature of the heater."""
        temperature = round(temperature / TEMPERATURE_STEP) * TEMPERATURE_STEP

        await self._iot_eldom_client.convector_heater.set_convector_heater_temperature(
            self._convector_heater_device, temperature
        )

        if self.available:
            self._convector_heater_details.TSet = str(int(temperature * 10))
