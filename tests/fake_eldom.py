"""A fake of the Eldom servers, which answers the HTTP requests that `pyeldom` sends.

It keeps the state of the devices, so a command changes what the next status returns.
"""

from dataclasses import fields
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
import json
import re
from typing import Any

from eldom import models
from ioteldom.crypto import decrypt, encrypt
import jwt
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)
from yarl import URL

EMPTY_VALUES = {int: 0, float: 0.0, bool: False, str: ""}


def status(model: type, **values: Any) -> dict[str, Any]:
    """Create a `myeldom.com` status, with empty values for the fields not given."""
    return {f.name: EMPTY_VALUES.get(f.type) for f in fields(model)} | values


class FakeEldom:
    """The `myeldom.com` and `iot.myeldom.com` servers, with one device of each type."""

    def __init__(self, mocker: AiohttpClientMocker) -> None:
        """Answer all requests to the two servers."""
        # The commands that were received, as (path or device ID, payload).
        self.commands: list[tuple[str, dict[str, Any]]] = []
        # Paths and IoT device IDs that fail, with an HTTP status or an exception.
        self.failures: dict[str, HTTPStatus | Exception] = {}
        # Whether the IoT devices refuse all commands.
        self.refuse_commands = False

        self.devices = {
            "flatboiler": status(
                models.FlatBoilerDetails,
                DeviceID="flat-boiler",
                Type=7,
                State=2,
                SetTemp=60,
                STL_Temp=40,
                FT_Temp=50,
                EnergyD=12.0,
                EnergyDate="2026-01-01T00:00:00Z",
            ),
            "smartboiler": status(
                models.SmartBoilerDetails,
                DeviceID="smart-boiler",
                Type=5,
                State=1,
                SetTemp=55,
                WH_TempL=45,
                EnergyDate="2026-01-01T00:00:00Z",
            ),
            "boiler": status(
                models.NaturelaBoilerDetails,
                DeviceID="naturela-boiler",
                Type=1,
                State=1,
                ElSetTemp=50,
                TTop=50,
                TMiddle=40,
                TBottom=30,
                EnergyDate="2026-01-01T00:00:00Z",
            ),
            "eboiler": status(
                models.ElectricBoilerDetails,
                DeviceID="electric-boiler",
                Type=3,
                State=1,
                ElSetTemp=65,
                TBottom=61,
                TTop=63,
                SmartControl=1,
                EnergyD=5.0,
                EnergyDate="2026-01-01T00:00:00Z",
            ),
            "panelconvector": status(
                models.ConvectorHeaterDetails,
                DeviceID="convector",
                Type=4,
                State=1,
                SetTemp=22,
                AmbientTemp=19,
            ),
        }
        self.iot_devices = {
            "iot-convector": {
                "T": "195",
                "TSet": "210",
                "Status": "0",
                "Operation": "16",
                "TotPower1": "73480",
                "TotPower2": "36161",
                "Lock": "0",
            },
            "iot-boiler": {
                "Status": "0",
                "Tin": "74",
                "Tout": "72",
                "Heater": "0",
                "BoilerMode": "6",
                "Smart": "4",
                "EcoMode": "1",
                "EcoTout": "9",
                "EcoTin": "75",
                "ExtraSaveRate": "2",
                "Powerfull_Tset": "75",
                "RemainTime": "2",
                "ReadyTime": "0",
            },
        }

        for method in ("get", "post"):
            for host, handler in (
                ("myeldom.com", self._handle),
                ("iot.myeldom.com", self._handle_iot),
            ):
                url = re.compile(f"^https://{re.escape(host)}/")
                mocker.request(method, url, side_effect=handler)

    def _reply(
        self, method: str, url: URL, body: Any, failure_key: str
    ) -> AiohttpClientMockResponse:
        failure = self.failures.get(failure_key)
        if isinstance(failure, Exception):
            raise failure
        return AiohttpClientMockResponse(
            method, url, status=failure or HTTPStatus.OK, json=body
        )

    async def _handle(
        self, method: str, url: URL, payload: Any
    ) -> AiohttpClientMockResponse:
        """Answer a `myeldom.com` request."""
        body: Any = {}
        match url.path.strip("/").split("/"):
            case ["Account", "Login"]:
                pass
            case ["api", "device", "getmy"]:
                body = [
                    status(models.Device, id=number, deviceType=device["Type"])
                    for number, device in enumerate(self.devices.values(), 1)
                ]
            case ["api", kind, number] if number.isdecimal():
                body = {"objectJson": json.dumps(self.devices[kind])}
            case ["api", kind, command]:
                self.commands.append((f"{kind}/{command}", payload))
                device = self.devices[kind]
                if command == "setState":
                    device["State"] = payload["state"]
                elif command == "setTemperature":
                    field = "ElSetTemp" if kind == "eboiler" else "SetTemp"
                    device[field] = payload["temperature"]
                elif command == "setHeater":
                    device["Heater"] = payload["heater"]
                elif command == "save":
                    device["ElSetTemp"] = payload["elSetTemp"]
                    if "smartControl" in payload:
                        device["SmartControl"] = payload["smartControl"]
            case _:
                raise AssertionError(f"Unexpected request: {method} {url}")
        return self._reply(method, url, body, url.path)

    async def _handle_iot(
        self, method: str, url: URL, payload: Any
    ) -> AiohttpClientMockResponse:
        """Answer an `iot.myeldom.com` request."""
        match url.path:
            case "/api/authenticate":
                expires = datetime.now(UTC) + timedelta(days=1)
                token = jwt.encode({"exp": expires}, "a-key-used-only-in-the-tests-123")
                return self._reply(method, url, {"id_token": token}, url.path)
            case "/api/device-list":
                models_by_id = {"iot-convector": "HTRCNV", "iot-boiler": "BLR2T"}
                body = [
                    {
                        "uuid": device_id,
                        "model": model,
                        "fmodel": model,
                        "name": model,
                        "pairTok": device_id,
                    }
                    for device_id, model in models_by_id.items()
                ]
                return self._reply(method, url, body, url.path)
            case "/api/direct-req":
                encrypted = "Msg" in payload
                fields_ = decrypt(payload["Msg"]) if encrypted else payload
                reply = self._relay_to_iot_device(fields_)
                body = {"CID": "1", "Msg": encrypt(reply)} if encrypted else reply
                return self._reply(method, url, body, fields_["ID"])
        raise AssertionError(f"Unexpected request: {method} {url}")

    def _relay_to_iot_device(self, request: dict[str, str]) -> dict[str, str]:
        """Let an IoT device handle a request."""
        device_id, name = request["ID"], request["Req"]
        device = self.iot_devices[device_id]
        if name == "GetStatus":
            return {"ID": device_id, "Res": name} | device

        self.commands.append((device_id, request))
        if self.refuse_commands:
            return {"Res": name, "Code": "5", "Type": "ERROR", "Reason": "REFUSED"}

        if device_id == "iot-boiler":
            modes = ("Off", "Powerfull", "Smart", "Eco", "ExtraSave")
            device["BoilerMode"] = str(modes.index(name) * 2)
        elif name == "SetParams":
            device["TSet"] = str(int(float(request["TSet"]) * 10))
            device["Lock"] = request["Lock"]
        else:
            device["Operation"] = {"Off": "0", "On": "16"}[name]
        return {"Res": name, "Code": "0", "Type": "OK", "Reason": "SUCCESS"}
