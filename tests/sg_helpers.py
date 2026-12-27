"""An SG string inverter's words and entry, as protocol V1.1.53 describes them."""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection import IllegalDataAddressError
from modbus_connection.mock import MockModbusConnection, MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_KIND,
    CONF_MODE,
    CONF_UNIT_ID,
    DOMAIN,
    KIND_STRING_INVERTER,
    MODE_DEVICES,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant

from .conftest import SERIAL, encode_string

ENTRY_DATA = {
    CONF_HOST: "127.0.0.1",
    CONF_PORT: 5020,
    CONF_UNIT_ID: 1,
    CONF_KIND: KIND_STRING_INVERTER,
}


#: An SG5.0RS at midday, by protocol address: two trackers, one phase.
SG_INPUT: dict[int, int] = {
    **dict(enumerate(encode_string("ARM_TEST_V1", 15), start=4953)),
    **dict(enumerate(encode_string("DSP_TEST_V1", 15), start=4968)),
    **dict(enumerate(encode_string(SERIAL, 10), start=4989)),
    4999: 0x2606,  # SG5.0RS
    5000: 50,  # 5.0 kW
    5001: 0,  # single phase
    5002: 123,
    5003: 4567,
    5004: 0,
    5007: 412,
    5010: 3601,  # MPPT1 360.1 V
    5011: 52,
    5012: 3550,  # MPPT2
    5013: 48,
    5014: 0xFFFF,  # no MPPT3
    5015: 0xFFFF,
    5016: 1890,
    5017: 0,
    5018: 2301,  # phase A
    5019: 0xFFFF,  # no phase B or C
    5020: 0xFFFF,
    5021: 80,
    5022: 0xFFFF,
    5023: 0xFFFF,
    5030: 1850,
    5031: 0,
    5034: 999,
    5035: 500,
    5037: 0x0000,
}


def sg_unit(words: dict[int, int] = SG_INPUT) -> MockModbusUnit:
    """Return an SG answering its realtime and identity blocks, refusing the rest.

    Refused, as an RS refuses the meter block the source calls undocumented
    on it: a block that refuses gets no entities, and a refusal is an answer.
    """
    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(words)
    unit.holding = {}
    real = unit.read_input_registers

    async def answer(address: int, count: int) -> list[int]:
        unmapped = any(a not in words for a in range(address, address + count))
        if unmapped and not 4949 <= address < 5038:
            raise IllegalDataAddressError(message="illegal data address")
        return list(await real(address, count))

    async def refuse(address: int, count: int) -> list[int]:
        raise IllegalDataAddressError(message="illegal data address")

    unit.read_input_registers = answer  # type: ignore[method-assign]
    unit.read_holding_registers = refuse  # type: ignore[method-assign]
    return unit


async def setup_sg(
    hass: HomeAssistant, mode: str = MODE_DEVICES, words: dict[int, int] = SG_INPUT
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, CONF_MODE: mode},
        unique_id=SERIAL,
        title="SG5.0RS",
    )
    entry.add_to_hass(hass)
    unit = sg_unit(words)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry
