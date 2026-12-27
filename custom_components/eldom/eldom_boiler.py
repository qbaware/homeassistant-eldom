"""Eldom boiler objects."""

from abc import ABC, abstractmethod
import asyncio
import logging

from eldom.client import Client as EldomClient
from eldom.models import (
    ElectricBoilerDetails,
    FlatBoilerDetails,
    NaturelaBoilerDetails,
    SmartBoilerDetails,
)
from ioteldom.client import Client as IoTEldomClient
from ioteldom.models import (
    Device as IoTEldomDevice,
    FlatBoilerDetails as IoTFlatBoilerDetails,
)

from homeassistant.components.water_heater import (
    STATE_ECO,
    STATE_ELECTRIC,
    STATE_HIGH_DEMAND,
    STATE_PERFORMANCE,
)
from homeassistant.const import STATE_OFF


MAX_TEMP = 75
MIN_TEMP = 35

NATURELA_MAX_TEMP = 75
NATURELA_MIN_TEMP = 8

ELDOM_OPERATION_MODES = {
    0: STATE_OFF,
    1: STATE_ELECTRIC,  # Matches: "Heating"
    2: STATE_ECO,  # Matches: "Smart"
    3: STATE_HIGH_DEMAND,  # Matches: "Study"
}

IOT_ELDOM_OPERATION_MODES = {
    0: STATE_OFF,
    2: STATE_PERFORMANCE,  # Matches: "Powerful"
    4: STATE_HIGH_DEMAND,  # Matches: "Smart"
    6: STATE_ECO,  # Matches: "Eco"
    8: STATE_ELECTRIC,  # Matches: "Extra safe"
}

NATURELA_OPERATION_MODES = {
    0: STATE_OFF,
    1: STATE_ELECTRIC,  # Matches: "On"
    2: STATE_ECO,  # Matches: "Holiday"
}

# `setState` values for electric boilers, as sent by myeldom.com for WV08039EW
# (HW 13, SW 36). Bit 7 of `State` means the boiler is switched off.
E_BOILER_STATE_OFF = 128
E_BOILER_OPERATION_MODES = {
    E_BOILER_STATE_OFF: STATE_OFF,
    0: STATE_ELECTRIC,  # Matches: "On"
    1: STATE_ECO,  # Matches: "Smart"
    2: "timers",  # Matches: "Timers"
    3: "delayed_start",  # Matches: "Delayed Start"
}

E_BOILER_SMART_CONTROL_MODES = {
    0: "eco",
    1: "normal",
    2: "power",
}

_LOGGER = logging.getLogger(__name__)


class EldomBoiler(ABC):
    """A base class representation of an Eldom boiler."""

    @abstractmethod
    def id(self) -> int:
        """Retrieve the boiler's ID."""

    @abstractmethod
    def device_id(self) -> str:
        """Retrieve the boiler's device ID."""

    @abstractmethod
    def name(self) -> str:
        """Retrieve the boiler's name."""

    @abstractmethod
    def type(self) -> int:
        """Retrieve the boiler's type."""

    @abstractmethod
    def software_version(self) -> str:
        """Retrieve the boiler's software version."""

    @abstractmethod
    def hardware_version(self) -> str:
        """Retrieve the boiler's hardware version."""

    @abstractmethod
    def operation_modes(self) -> list[str]:
        """Retrieve the boiler's operation modes. Modes are: Off, Heating, Smart, or Study."""

    @abstractmethod
    def max_temperature(self) -> float:
        """Retrieve the boiler's maximum temperature."""

    @abstractmethod
    def min_temperature(self) -> float:
        """Retrieve the boiler's minimum temperature."""

    @abstractmethod
    def current_temperature(self) -> float:
        """Retrieve the boiler's current temperature."""

    @abstractmethod
    def target_temperature(self) -> float:
        """Retrieve the boiler's target temperature."""

    @abstractmethod
    def powerful_enabled(self) -> bool:
        """Retrieve the boiler's boost enabled status."""

    @abstractmethod
    def day_energy_consumption(self) -> float:
        """Retrieve the boiler's day energy consumption."""

    @abstractmethod
    def night_energy_consumption(self) -> float:
        """Retrieve the boiler's night energy consumption."""

    @abstractmethod
    def saved_energy(self) -> float:
        """Retrieve the boiler's saved energy."""

    @abstractmethod
    def current_operation(self) -> str:
        """Return current operation ie. Off, Heating, Smart, or Study."""

    @abstractmethod
    def heater_enabled(self) -> bool:
        """Retrieve whether the boiler's heater is enabled."""

    @abstractmethod
    def energy_usage_reset_date(self) -> str:
        """Retrieve the date when the energy usage was last reset."""

    @abstractmethod
    async def turn_on(self) -> None:
        """Turn the boiler on."""

    @abstractmethod
    async def turn_off(self) -> None:
        """Turn the boiler off."""

    @abstractmethod
    async def set_operation_mode(self, operation_mode: str) -> None:
        """Set the operation mode of the boiler."""

    @abstractmethod
    async def set_temperature(self, temperature: float) -> None:
        """Set the temperature of the boiler."""

    @abstractmethod
    async def enable_powerful_mode(self) -> None:
        """Enable the boiler's powerful mode."""

    @abstractmethod
    async def disable_powerful_mode(self) -> None:
        """Disable the boiler's powerful mode."""

    @abstractmethod
    async def reset_energy_usage(self) -> None:
        """Reset the energy usage of the boiler."""


class FlatEldomBoiler(EldomBoiler):
    """An Eldom flat boiler representation object."""

    def __init__(
        self,
        id: int,
        flat_boiler_details: FlatBoilerDetails,
        eldom_client: EldomClient,
    ) -> None:
        """Initialize the flat boiler."""
        self._id = id
        self._flat_boiler_details = flat_boiler_details
        self._eldom_client = eldom_client

    @property
    def id(self) -> int:
        """Retrieve the boiler's ID."""
        return self._id

    @property
    def device_id(self) -> str:
        """Retrieve the boiler's device ID."""
        return self._flat_boiler_details.DeviceID

    @property
    def name(self) -> str:
        """Retrieve the boiler's name."""
        return f"Flat Boiler ({self._flat_boiler_details.DeviceID[-4:]})"

    @property
    def type(self) -> int:
        """Retrieve the boiler's type."""
        return self._flat_boiler_details.Type

    @property
    def software_version(self) -> str:
        """Retrieve the boiler's software version."""
        return self._flat_boiler_details.SoftwareVersion

    @property
    def hardware_version(self) -> str:
        """Retrieve the boiler's hardware version."""
        return self._flat_boiler_details.HardwareVersion

    @property
    def operation_modes(self) -> list[str]:
        """Retrieve the boiler's operation modes. Modes are: Off, Heating, Smart, or Study."""
        return list(ELDOM_OPERATION_MODES.values())

    @property
    def max_temperature(self) -> float:
        """Retrieve the boiler's maximum temperature."""
        return MAX_TEMP

    @property
    def min_temperature(self) -> float:
        """Retrieve the boiler's minimum temperature."""
        return MIN_TEMP

    @property
    def current_temperature(self) -> float:
        """Retrieve the boiler's current temperature."""
        return (self.chamber1_temperature + self.chamber2_temperature) / 2

    @property
    def chamber1_temperature(self) -> float:
        """Retrieve the first chamber temperature (STL_Temp)."""
        return self._flat_boiler_details.STL_Temp

    @property
    def chamber2_temperature(self) -> float:
        """Retrieve the second chamber temperature (FT_Temp)."""
        return self._flat_boiler_details.FT_Temp

    @property
    def target_temperature(self) -> float:
        """Retrieve the boiler's target temperature."""
        return self._flat_boiler_details.SetTemp

    @property
    def powerful_enabled(self) -> bool:
        """Retrieve whether the boiler's powerful mode is enabled."""
        return self._flat_boiler_details.HasBoost

    @property
    def day_energy_consumption(self) -> float:
        """Retrieve the boiler's day energy consumption."""
        return self._flat_boiler_details.EnergyD

    @property
    def night_energy_consumption(self) -> float:
        """Retrieve the boiler's night energy consumption."""
        return self._flat_boiler_details.EnergyN

    @property
    def saved_energy(self) -> float:
        """Retrieve the boiler's saved energy."""
        return self._flat_boiler_details.SavedEnergy

    @property
    def current_operation(self) -> str:
        """Return current operation ie. Off, Heating, Smart, or Study."""
        return ELDOM_OPERATION_MODES.get(self._flat_boiler_details.State, "Unknown")

    @property
    def heater_enabled(self) -> bool:
        """Retrieve whether the boiler's heater is enabled."""
        return self._flat_boiler_details.PowerFlag != 0

    @property
    def energy_usage_reset_date(self) -> str:
        """Retrieve the date when the energy usage was last reset."""
        return self._flat_boiler_details.EnergyDate

    async def turn_on(self) -> None:
        """Turn the boiler on."""
        await self.set_operation_mode(STATE_ECO)

    async def turn_off(self) -> None:
        """Turn the boiler off."""
        await self.set_operation_mode(STATE_OFF)

    async def set_operation_mode(self, operation_mode: str) -> None:
        """Set new target operation mode."""
        if operation_mode not in ELDOM_OPERATION_MODES.values():
            raise ValueError("Operation mode not supported")

        operation_mode_id = {v: k for k, v in ELDOM_OPERATION_MODES.items()}[
            operation_mode
        ]

        self._flat_boiler_details.State = operation_mode_id

        await self._eldom_client.flat_boiler.set_flat_boiler_state(
            self.device_id, operation_mode_id
        )

    async def set_temperature(self, temperature: float) -> None:
        """Set the temperature of the boiler."""
        self._flat_boiler_details.SetTemp = temperature

        await self._eldom_client.flat_boiler.set_flat_boiler_temperature(
            self.device_id, temperature
        )

    async def enable_powerful_mode(self) -> None:
        """Enable the boiler's powerful mode."""
        required_mode_enabled = self.current_operation in (
            ELDOM_OPERATION_MODES[1],
            ELDOM_OPERATION_MODES[2],
        )
        if not required_mode_enabled:
            _LOGGER.warning(
                "Powerful mode can only be turned on when in Eco or Electric mode"
            )
            return

        self._flat_boiler_details.HasBoost = True

        await self._eldom_client.flat_boiler.set_flat_boiler_powerful_mode_on(
            self.device_id
        )

    async def disable_powerful_mode(self) -> None:
        """Disable the boiler's powerful mode."""
        previous_mode = self.current_operation
        await self.turn_off()
        await asyncio.sleep(1)
        await self.set_operation_mode(previous_mode)

    async def reset_energy_usage(self) -> None:
        """Reset the energy usage of the boiler."""
        self._flat_boiler_details.EnergyD = 0.0
        self._flat_boiler_details.EnergyN = 0.0
        self._flat_boiler_details.SavedEnergy = 0

        await self._eldom_client.flat_boiler.reset_flat_boiler_energy_usage(
            self.device_id
        )


class SmartEldomBoiler(EldomBoiler):
    """An Eldom smart boiler representation object."""

    def __init__(
        self,
        id: int,
        smart_boiler_details: SmartBoilerDetails,
        eldom_client: EldomClient,
    ) -> None:
        """Initialize the smart boiler."""
        self._id = id
        self._smart_boiler_details = smart_boiler_details
        self._eldom_client = eldom_client

    @property
    def id(self) -> int:
        """Retrieve the boiler's ID."""
        return self._id

    @property
    def device_id(self) -> str:
        """Retrieve the boiler's device ID."""
        return self._smart_boiler_details.DeviceID

    @property
    def name(self) -> str:
        """Retrieve the boiler's name."""
        return f"Smart Boiler ({self._smart_boiler_details.DeviceID[-4:]})"

    @property
    def type(self) -> int:
        """Retrieve the boiler's type."""
        return self._smart_boiler_details.Type

    @property
    def software_version(self) -> str:
        """Retrieve the boiler's software version."""
        return self._smart_boiler_details.SoftwareVersion

    @property
    def hardware_version(self) -> str:
        """Retrieve the boiler's hardware version."""
        return self._smart_boiler_details.HardwareVersion

    @property
    def operation_modes(self) -> list[str]:
        """Retrieve the boiler's operation modes. Modes are: Off, Heating, Smart, or Study."""
        return list(ELDOM_OPERATION_MODES.values())

    @property
    def max_temperature(self) -> float:
        """Retrieve the boiler's maximum temperature."""
        return MAX_TEMP

    @property
    def min_temperature(self) -> float:
        """Retrieve the boiler's minimum temperature."""
        return MIN_TEMP

    @property
    def current_temperature(self) -> float:
        """Retrieve the boiler's current temperature."""
        return self._smart_boiler_details.WH_TempL

    @property
    def target_temperature(self) -> float:
        """Retrieve the boiler's target temperature."""
        return self._smart_boiler_details.SetTemp

    @property
    def powerful_enabled(self) -> bool:
        """Retrieve whether the boiler's powerful mode is enabled."""
        return self._smart_boiler_details.BoostHeating

    @property
    def day_energy_consumption(self) -> float:
        """Retrieve the boiler's day energy consumption."""
        return self._smart_boiler_details.EnergyD

    @property
    def night_energy_consumption(self) -> float:
        """Retrieve the boiler's night energy consumption."""
        return self._smart_boiler_details.EnergyN

    @property
    def saved_energy(self) -> float:
        """Retrieve the boiler's saved energy."""
        return self._smart_boiler_details.SavedEnergy

    @property
    def current_operation(self) -> str:
        """Return current operation ie. Off, Heating, Smart, or Study."""
        return ELDOM_OPERATION_MODES.get(self._smart_boiler_details.State, "Unknown")

    @property
    def heater_enabled(self) -> bool:
        """Retrieve whether the boiler's heater is enabled."""
        return self._smart_boiler_details.Heater

    @property
    def energy_usage_reset_date(self) -> str:
        """Retrieve the date when the energy usage was last reset."""
        return self._smart_boiler_details.EnergyDate

    async def turn_on(self) -> None:
        """Turn the boiler on."""
        await self.set_operation_mode(STATE_ECO)

    async def turn_off(self) -> None:
        """Turn the boiler off."""
        await self.set_operation_mode(STATE_OFF)

    async def set_operation_mode(self, operation_mode: str) -> None:
        """Set new target operation mode."""
        if operation_mode not in ELDOM_OPERATION_MODES.values():
            raise ValueError("Operation mode not supported")

        operation_mode_id = {v: k for k, v in ELDOM_OPERATION_MODES.items()}[
            operation_mode
        ]

        self._smart_boiler_details.State = operation_mode_id

        await self._eldom_client.smart_boiler.set_smart_boiler_state(
            self.device_id, operation_mode_id
        )

    async def set_temperature(self, temperature: float) -> None:
        """Set the temperature of the boiler."""
        self._smart_boiler_details.SetTemp = temperature

        await self._eldom_client.smart_boiler.set_smart_boiler_temperature(
            self.device_id, temperature
        )

    async def enable_powerful_mode(self) -> None:
        """Enable the boiler's powerful mode."""
        required_mode_enabled = self.current_operation in (ELDOM_OPERATION_MODES[2],)
        if not required_mode_enabled:
            _LOGGER.warning("Powerful mode can only be turned on when in Eco mode")
            return

        self._smart_boiler_details.BoostHeating = True

        await self._eldom_client.smart_boiler.set_smart_boiler_powerful_mode_on(
            self.device_id
        )

    async def disable_powerful_mode(self) -> None:
        """Disable the boiler's powerful mode."""
        previous_mode = self.current_operation
        await self.turn_off()
        await asyncio.sleep(1)
        await self.set_operation_mode(previous_mode)

    async def reset_energy_usage(self) -> None:
        """Reset the energy usage of the boiler."""
        self._smart_boiler_details.EnergyD = 0.0
        self._smart_boiler_details.EnergyN = 0.0
        self._smart_boiler_details.SavedEnergy = 0

        await self._eldom_client.smart_boiler.reset_smart_boiler_energy_usage(
            self.device_id
        )


class NaturelaEldomBoiler(EldomBoiler):
    """An Eldom Naturela boiler representation object."""

    def __init__(
        self,
        id: int,
        naturela_boiler_details: NaturelaBoilerDetails,
        eldom_client: EldomClient,
    ) -> None:
        """Initialize the Naturela boiler."""
        self._id = id
        self._naturela_boiler_details = naturela_boiler_details
        self._eldom_client = eldom_client

    @property
    def id(self) -> int:
        """Retrieve the boiler's ID."""
        return self._id

    @property
    def device_id(self) -> str:
        """Retrieve the boiler's device ID."""
        return self._naturela_boiler_details.DeviceID

    @property
    def name(self) -> str:
        """Retrieve the boiler's name."""
        return f"Naturela Boiler ({self._naturela_boiler_details.DeviceID[-4:]})"

    @property
    def type(self) -> int:
        """Retrieve the boiler's type."""
        return self._naturela_boiler_details.Type

    @property
    def software_version(self) -> str:
        """Retrieve the boiler's software version."""
        return self._naturela_boiler_details.SoftwareVersion

    @property
    def hardware_version(self) -> str:
        """Retrieve the boiler's hardware version."""
        return self._naturela_boiler_details.HardwareVersion

    @property
    def operation_modes(self) -> list[str]:
        """Retrieve the boiler's operation modes. Modes are: Off, On, or Holiday."""
        return list(NATURELA_OPERATION_MODES.values())

    @property
    def max_temperature(self) -> float:
        """Retrieve the boiler's maximum temperature."""
        return NATURELA_MAX_TEMP

    @property
    def min_temperature(self) -> float:
        """Retrieve the boiler's minimum temperature."""
        return NATURELA_MIN_TEMP

    @property
    def current_temperature(self) -> float:
        """Retrieve the boiler's current temperature."""
        # Calculate the average of the three temperature zones
        t_top = self._naturela_boiler_details.TTop
        t_middle = self._naturela_boiler_details.TMiddle
        t_bottom = self._naturela_boiler_details.TBottom
        return (t_top + t_middle + t_bottom) / 3

    @property
    def target_temperature(self) -> float:
        """Retrieve the boiler's target temperature."""
        return self._naturela_boiler_details.ElSetTemp

    @property
    def powerful_enabled(self) -> bool:
        """Retrieve whether the boiler's powerful mode is enabled."""
        return self._naturela_boiler_details.Heater

    @property
    def day_energy_consumption(self) -> float:
        """Retrieve the boiler's day energy consumption."""
        return self._naturela_boiler_details.EnergyD

    @property
    def night_energy_consumption(self) -> float:
        """Retrieve the boiler's night energy consumption."""
        return self._naturela_boiler_details.EnergyN

    @property
    def saved_energy(self) -> float:
        """Retrieve the boiler's saved energy."""
        # Naturela boilers don't track saved energy
        return 0

    @property
    def current_operation(self) -> str:
        """Return current operation ie. Off, On, or Holiday."""
        return NATURELA_OPERATION_MODES.get(
            self._naturela_boiler_details.State, "Unknown"
        )

    @property
    def heater_enabled(self) -> bool:
        """Retrieve whether the boiler's heater is enabled."""
        return self._naturela_boiler_details.Heater

    @property
    def energy_usage_reset_date(self) -> str:
        """Retrieve the date when the energy usage was last reset."""
        return self._naturela_boiler_details.EnergyDate

    @property
    def solar_temperature(self) -> int:
        """Retrieve the solar collector temperature."""
        return self._naturela_boiler_details.TSolar

    @property
    def boiler_temperature(self) -> int:
        """Retrieve the boiler intake temperature."""
        return self._naturela_boiler_details.TBoiler

    @property
    def top_temperature(self) -> int:
        """Retrieve the top zone temperature of the tank."""
        return self._naturela_boiler_details.TTop

    @property
    def middle_temperature(self) -> int:
        """Retrieve the middle zone temperature of the tank."""
        return self._naturela_boiler_details.TMiddle

    @property
    def bottom_temperature(self) -> int:
        """Retrieve the bottom zone temperature of the tank."""
        return self._naturela_boiler_details.TBottom

    @property
    def heater_on_temperature(self) -> int:
        """Retrieve the temperature threshold at which the electric heater activates."""
        return self._naturela_boiler_details.HeaterOnTemp

    async def turn_on(self) -> None:
        """Turn the boiler on."""
        await self.set_operation_mode(STATE_ELECTRIC)

    async def turn_off(self) -> None:
        """Turn the boiler off."""
        await self.set_operation_mode(STATE_OFF)

    async def set_operation_mode(self, operation_mode: str) -> None:
        """Set new target operation mode."""
        if operation_mode not in NATURELA_OPERATION_MODES.values():
            raise ValueError("Operation mode not supported")

        operation_mode_id = {v: k for k, v in NATURELA_OPERATION_MODES.items()}[
            operation_mode
        ]

        self._naturela_boiler_details.State = operation_mode_id

        await self._eldom_client.naturela_boiler.set_naturela_boiler_state(
            self.device_id, operation_mode_id
        )

    async def set_temperature(self, temperature: float) -> None:
        """Set the temperature of the boiler."""
        self._naturela_boiler_details.ElSetTemp = temperature
        await self._eldom_client.naturela_boiler.set_naturela_boiler_temperature(
            self._id, temperature
        )

    async def enable_powerful_mode(self) -> None:
        """Enable the boiler's powerful mode."""
        if self.current_operation == STATE_OFF:
            _LOGGER.warning(
                "Powerful mode can only be turned on when the boiler is not off"
            )
            return

        self._naturela_boiler_details.Heater = True

        await self._eldom_client.naturela_boiler.set_naturela_boiler_powerful_mode_on(
            self.device_id
        )

    async def disable_powerful_mode(self) -> None:
        """Disable the boiler's powerful mode."""
        previous_mode = self.current_operation
        await self.turn_off()
        await asyncio.sleep(1)
        await self.set_operation_mode(previous_mode)

    async def reset_energy_usage(self) -> None:
        """Reset the energy usage of the boiler."""
        await self._eldom_client.naturela_boiler.reset_naturela_boiler_energy_usage(
            self.device_id
        )


class EEldomBoiler(EldomBoiler):
    """An Eldom electric boiler (device type 3) representation object."""

    def __init__(
        self,
        id: int,
        device_name: str | None,
        e_boiler_details: ElectricBoilerDetails,
        eldom_client: EldomClient,
    ) -> None:
        """Initialize the electric boiler."""
        self._id = id
        self._device_name = device_name
        self._e_boiler_details = e_boiler_details
        self._eldom_client = eldom_client

    @property
    def id(self) -> int:
        """Retrieve the boiler's ID."""
        return self._id

    @property
    def device_id(self) -> str:
        """Retrieve the boiler's device ID."""
        return self._e_boiler_details.DeviceID

    @property
    def name(self) -> str:
        """Retrieve the boiler's name."""
        if self._device_name:
            return f"Boiler {self._device_name}"
        return f"Electric Boiler ({self._e_boiler_details.DeviceID[-4:]})"

    @property
    def type(self) -> int:
        """Retrieve the boiler's type."""
        return self._e_boiler_details.Type

    @property
    def software_version(self) -> str:
        """Retrieve the boiler's software version."""
        return self._e_boiler_details.SoftwareVersion

    @property
    def hardware_version(self) -> str:
        """Retrieve the boiler's hardware version."""
        return self._e_boiler_details.HardwareVersion

    @property
    def operation_modes(self) -> list[str]:
        """Retrieve the boiler's operation modes."""
        return list(E_BOILER_OPERATION_MODES.values())

    @property
    def max_temperature(self) -> float:
        """Retrieve the boiler's maximum temperature."""
        return MAX_TEMP

    @property
    def min_temperature(self) -> float:
        """Retrieve the boiler's minimum temperature."""
        return MIN_TEMP

    @property
    def current_temperature(self) -> float:
        """Retrieve the boiler's current temperature."""
        return self._e_boiler_details.TBottom

    @property
    def target_temperature(self) -> float:
        """Retrieve the boiler's target temperature."""
        return self._e_boiler_details.ElSetTemp

    @property
    def powerful_enabled(self) -> bool:
        """Retrieve whether the heating element is on (Boost)."""
        return self._e_boiler_details.Heater

    @property
    def smart_control_mode(self) -> str:
        """Retrieve the "Smart control" mode: eco, normal or power."""
        return E_BOILER_SMART_CONTROL_MODES.get(
            self._e_boiler_details.SmartControl, "eco"
        )

    @property
    def day_energy_consumption(self) -> float:
        """Retrieve the boiler's day energy consumption."""
        return self._e_boiler_details.EnergyD

    @property
    def night_energy_consumption(self) -> float:
        """Retrieve the boiler's night energy consumption."""
        return self._e_boiler_details.EnergyN

    @property
    def saved_energy(self) -> float:
        """Electric boilers don't track saved energy."""
        return 0

    @property
    def current_operation(self) -> str:
        """Return current operation mode."""
        state = self._e_boiler_details.State
        if state & E_BOILER_STATE_OFF:
            return STATE_OFF
        return E_BOILER_OPERATION_MODES.get(state, "Unknown")

    @property
    def heater_enabled(self) -> bool:
        """Retrieve whether the boiler's heater is enabled."""
        return self._e_boiler_details.Heater

    @property
    def energy_usage_reset_date(self) -> str:
        """Retrieve the date when the energy usage was last reset."""
        return self._e_boiler_details.EnergyDate

    async def turn_on(self) -> None:
        """Turn the boiler on."""
        await self.set_operation_mode(STATE_ELECTRIC)

    async def turn_off(self) -> None:
        """Turn the boiler off."""
        await self.set_operation_mode(STATE_OFF)

    async def set_operation_mode(self, operation_mode: str) -> None:
        """Set new target operation mode."""
        if operation_mode not in E_BOILER_OPERATION_MODES.values():
            raise ValueError("Operation mode not supported")

        state = {v: k for k, v in E_BOILER_OPERATION_MODES.items()}[operation_mode]
        self._e_boiler_details.State = state
        await self._eldom_client.electric_boiler.set_electric_boiler_state(
            self.device_id, state
        )

    async def set_temperature(self, temperature: float) -> None:
        """Set the temperature of the boiler."""
        self._e_boiler_details.ElSetTemp = temperature
        await self._eldom_client.electric_boiler.set_electric_boiler_temperature(
            self.device_id, temperature
        )

    async def enable_powerful_mode(self) -> None:
        """Turn on the heating element right away (Boost)."""
        if self.current_operation == STATE_OFF:
            _LOGGER.warning("Boost can only be turned on when the boiler is not off")
            return

        self._e_boiler_details.Heater = True
        await self._eldom_client.electric_boiler.set_electric_boiler_powerful_mode_on(self.device_id)

    async def disable_powerful_mode(self) -> None:
        """Stop Boost by cycling off and restoring the previous mode."""
        previous_mode = self.current_operation
        await self.turn_off()
        await asyncio.sleep(1)
        await self.set_operation_mode(previous_mode)

    async def set_smart_control_mode(self, mode: str) -> None:
        """Set the "Smart control" mode: eco, normal or power."""
        value = {v: k for k, v in E_BOILER_SMART_CONTROL_MODES.items()}[mode]
        self._e_boiler_details.SmartControl = value
        await self._eldom_client.electric_boiler.set_electric_boiler_smart_control(self._id, value)

    async def reset_energy_usage(self) -> None:
        """Energy reset is not supported for electric boilers yet."""


class IoTEldomBoiler(ABC):
    """A base class representation of an IoT Eldom boiler."""

    @abstractmethod
    def id(self) -> int:
        """Retrieve the boiler's ID."""

    @abstractmethod
    def device_id(self) -> str:
        """Retrieve the boiler's device ID."""

    @abstractmethod
    def name(self) -> str:
        """Retrieve the boiler's name."""

    @abstractmethod
    def type(self) -> int:
        """Retrieve the boiler's type."""

    @abstractmethod
    def operation_modes(self) -> list[str]:
        """Retrieve the boiler's operation modes. Modes are: Off, Heating, Smart, or Study."""

    @abstractmethod
    def current_operation(self) -> str:
        """Return current operation ie. Off, Heating, Smart, or Study."""

    @abstractmethod
    def current_temperature(self) -> float:
        """Retrieve the boiler's current temperature."""

    @abstractmethod
    async def turn_on(self) -> None:
        """Turn the boiler on."""

    @abstractmethod
    async def turn_off(self) -> None:
        """Turn the boiler off."""

    @abstractmethod
    async def set_operation_mode(self, operation_mode: str) -> None:
        """Set the operation mode of the boiler."""


class FlatIoTEldomBoiler(IoTEldomBoiler):
    """An IoT Eldom flat boiler representation object."""

    def __init__(
        self,
        device: IoTEldomDevice,
        flat_boiler_details: IoTFlatBoilerDetails | None,
        eldom_client: IoTEldomClient,
    ) -> None:
        """Initialize the flat boiler."""
        self._device = device
        self._flat_boiler_details = flat_boiler_details
        self._eldom_client = eldom_client

    @property
    def available(self) -> bool:
        """Return False if the boiler did not respond to the last status request."""
        return self._flat_boiler_details is not None

    @property
    def id(self) -> int:
        """Retrieve the boiler's ID."""
        return self._device.uuid

    @property
    def device_id(self) -> str:
        """Retrieve the boiler's device ID."""
        return self._device.uuid

    @property
    def name(self) -> str:
        """Retrieve the boiler's name."""
        return f"Flat Boiler ({self._device.uuid[-4:]})"

    @property
    def type(self) -> int:
        """Retrieve the boiler's type."""
        return self._device.model

    @property
    def operation_modes(self) -> list[str]:
        """Retrieve the boiler's operation modes."""
        return list(IOT_ELDOM_OPERATION_MODES.values())

    @property
    def current_operation(self) -> str | None:
        """Return current operation ie. Off, Heating, Smart, or Study."""
        if not self.available:
            return None
        return IOT_ELDOM_OPERATION_MODES.get(
            int(self._flat_boiler_details.BoilerMode), "Unknown"
        )

    @property
    def current_temperature(self) -> float | None:
        """Retrieve the boiler's current temperature."""
        if not self.available:
            return None
        # This calculates the average between the two chambers' temperatures
        return (float(self._flat_boiler_details.Tin) + float(self._flat_boiler_details.Tout)) / 2

    @property
    def chamber1_temperature(self) -> float | None:
        """Retrieve the first chamber temperature (Tout)."""
        if not self.available:
            return None
        return float(self._flat_boiler_details.Tout)

    @property
    def chamber2_temperature(self) -> float | None:
        """Retrieve the second chamber temperature (Tin)."""
        if not self.available:
            return None
        return float(self._flat_boiler_details.Tin)

    @property
    def heater_enabled(self) -> bool | None:
        """Retrieve whether the boiler's heater is currently active."""
        if not self.available:
            return None
        return str(self._flat_boiler_details.Heater) != "0"

    async def turn_on(self) -> None:
        """Turn the boiler on."""
        await self.set_operation_mode(STATE_ECO)

    async def turn_off(self) -> None:
        """Turn the boiler off."""
        await self.set_operation_mode(STATE_OFF)

    async def set_operation_mode(self, operation_mode: str) -> None:
        """Set new target operation mode."""
        if operation_mode not in IOT_ELDOM_OPERATION_MODES.values():
            raise ValueError("Operation mode not supported")

        operation_mode_id = {v: k for k, v in IOT_ELDOM_OPERATION_MODES.items()}[
            operation_mode
        ]

        if self.available:
            self._flat_boiler_details.BoilerMode = str(operation_mode_id)

        await self._eldom_client.flat_boiler.set_flat_boiler_state(
            self._device, operation_mode_id
        )
