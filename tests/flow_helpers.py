"""Config flow test helpers: mock houses, the search, a dongle's advert.

And one identified address, as the picker receives it.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from ipaddress import ip_address
from typing import Any
from unittest.mock import patch

from modbus_connection import ModbusConnectionError, ModbusTimeoutError
from modbus_connection.mock import MockModbusConnection, MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_NETWORK,
    CONF_UNIT_ID,
    DOMAIN,
    SECTION_ADVANCED,
    SECTION_CAPABILITY_TEST,
    SECTION_DIAGNOSIS,
    SECTION_EXTERNAL,
    SECTION_PERMISSIONS,
    SECTION_POLLING,
)
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .conftest import SERIAL, SH10RT_HOLDING_REGISTERS, SH10RT_INPUT_REGISTERS

#: The house this is all measured from. Two inverters, four endpoints: serial
#: A answers unit 1 at both of its addresses, and serial B answers unit **2**
#: at its own LAN port and unit 1 through its dongle -- because a cluster
#: slave's own device address is 2, and a dongle presents whatever is behind
#: it as unit 1 regardless.
SERIAL_A = "A123456789"


SERIAL_B = "A987654321"


def serial_words(serial: str) -> list[int]:
    """Encode a serial the way the inverter reports it at input 4989."""
    raw = serial.encode("ascii").ljust(20, b"\x00")
    return [int.from_bytes(raw[i : i + 2], "big") for i in range(0, 20, 2)]


def unit_for(serial: str) -> MockModbusUnit:
    """Return a mock inverter reporting that serial."""
    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(SH10RT_INPUT_REGISTERS)
    unit.holding = dict(SH10RT_HOLDING_REGISTERS)
    for offset, word in enumerate(serial_words(serial)):
        unit.input[4989 + offset] = word
    return unit


def patch_house(topology: dict[str, dict[int, str]]):
    """Patch the probe so each (host, unit) answers as that topology says."""

    class _Unit:
        def __init__(self, unit: MockModbusUnit) -> None:
            self._unit = unit

        async def __aenter__(self) -> MockModbusUnit:
            return self._unit

        async def __aexit__(self, *args: object) -> None:
            return None

    def temporary_unit(hass, params, unit_id):
        serial = topology.get(params.host, {}).get(unit_id)
        if serial is None:
            # Silent, which is what unit 1 does at a slave's own LAN port.
            raise ModbusTimeoutError("no answer")
        return _Unit(unit_for(serial))

    return patch(
        "custom_components.sungrow_modbus.config_flow_probes.async_get_temporary_unit",
        side_effect=temporary_unit,
    )


# No port: the form stopped asking for one. A sweep tries every port this
# project knows equipment answers on, which is a two-item list.
SEARCH_INPUT = {CONF_NETWORK: "192.168.1.0/24"}


def patch_probe(sungrow_unit: MockModbusUnit, only: set[str] | None = None):
    """Answer the identity probe for `only` hosts, and fail for the rest."""

    class _Unit:
        async def __aenter__(self) -> MockModbusUnit:
            return sungrow_unit

        async def __aexit__(self, *args: object) -> None:
            return None

    def temporary_unit(hass, params, unit_id):
        if only is not None and params.host not in only:
            raise ModbusConnectionError("nothing listening")
        return _Unit()

    return patch(
        "custom_components.sungrow_modbus.config_flow_probes.async_get_temporary_unit",
        side_effect=temporary_unit,
    )


async def open_search(hass: HomeAssistant, user_input: dict | None = None) -> dict:
    """Open the flow, choose Search, and submit the range."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    # The flow opens by asking what the entry is for; these
    # tests are about the ordinary one.
    assert result["type"] is FlowResultType.MENU
    assert set(result["menu_options"]) == {"search", "manual"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "search"}
    )
    assert result["step_id"] == "search"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input or SEARCH_INPUT
    )
    return await finish_sweep(hass, result)


async def finish_sweep(hass: HomeAssistant, result: dict) -> dict:
    """Let the progress step run to completion and return what follows.

    The sweep happens behind a progress bar now, which is a step of its own:
    it yields immediately and Home Assistant resumes the flow when the task
    ends. A test that stopped at the first result would be asserting on the
    spinner.
    """
    while result["type"] is FlowResultType.SHOW_PROGRESS:
        await hass.async_block_till_done()
        result = await hass.config_entries.flow.async_configure(result["flow_id"])
    return result


DONGLE_HOST = "192.168.1.60"


def dongle_advert(serial: str = SERIAL, inverter: bool = True) -> ZeroconfServiceInfo:
    properties = {"board": "SUNGROW;1;WiNet-S;B123456789;1;", "ethinfo": ""}
    if inverter:
        properties["inverter"] = f"1;3598;{serial};1;516;SH10RT;1;4;"
    return ZeroconfServiceInfo(
        ip_address=ip_address(DONGLE_HOST),
        ip_addresses=[ip_address(DONGLE_HOST)],
        port=80,
        hostname="SUNGROWB123456789.local.",
        type="_http._tcp.local.",
        name="WiNet-WebServer._http._tcp.local.",
        properties=properties,
    )


#: Home Assistant's own address, where a proxy add-on listens.
PROXY = "192.168.60.125"


CABLE = "192.168.60.26"


def identified_address(
    host: str, *, direct: bool | None, mac: str | None = "AC:19:9F"
) -> dict:
    """One identified address, as `_async_identify` builds it."""
    return {
        "mac_prefix": mac,
        CONF_HOST: host,
        CONF_PORT: 502,
        CONF_UNIT_ID: 1,
        "serial": SERIAL_A,
        "model": "SH10RT",
        "kind": {},
        "hostname": None,
        "direct": direct,
        "battery": True,
        "label": "",
    }


ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}


async def setup_inverter_entry(
    hass: HomeAssistant,
    unit: Any = None,
    *,
    units: Callable[..., Any] | None = None,
    data: Mapping[str, Any] | None = None,
    options: Mapping[str, Any] | None = None,
    unique_id: str = SERIAL,
    title: str = "SH10RT",
    check: bool = True,
) -> MockConfigEntry:
    """Add an entry and set it up on a mock unit.

    `unit` answers every unit id; `units` is called per unit id instead, for a
    house with more than one. `data` goes over `ENTRY_DATA`. The mock serves
    the setup alone: a reload after it needs a patch of the test's own.
    `check=False` is for a setup the test expects to fail or retry.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, **(data or {})},
        options=dict(options or {}),
        unique_id=unique_id,
        title=title,
    )
    entry.add_to_hass(hass)
    served = {"side_effect": units} if units is not None else {"return_value": unit}
    with patch("custom_components.sungrow_modbus.entry_setup.async_get_unit", **served):
        done = await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert done or not check
    return entry


class TemporaryUnit:
    """What `async_get_temporary_unit` returns: a unit, in a context manager."""

    def __init__(self, unit: MockModbusUnit) -> None:
        """Keep the unit to hand out."""
        self._unit = unit

    async def __aenter__(self) -> MockModbusUnit:
        """Hand out the unit."""
        return self._unit

    async def __aexit__(self, *args: object) -> None:
        """Close nothing: the unit is the test's."""
        return


def options_submission(**fields: Any) -> dict[str, Any]:
    """Build a full options page submission: every section, then `fields`.

    The options page is one form of sections, and the frontend submits all of
    them; a field inside a section falls back to the default the form was
    built with. `fields` replaces whole sections, or adds a top-level field.
    """
    return {
        SECTION_POLLING: {},
        SECTION_PERMISSIONS: {},
        SECTION_EXTERNAL: {},
        SECTION_ADVANCED: {},
        SECTION_DIAGNOSIS: {},
        SECTION_CAPABILITY_TEST: {},
        **fields,
    }
