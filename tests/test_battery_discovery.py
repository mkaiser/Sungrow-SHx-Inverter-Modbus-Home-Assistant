"""Finding an SBR pack: 200 is only ever a pack, 2 may be a slave inverter.

The unit ids are what answers where (`battery.probe_units`), so each case is
a set of fake units answering, refusing or staying silent.
"""

from __future__ import annotations

from modbus_connection import IllegalDataAddressError, ModbusTimeoutError

from sungrow_modbus import diagnosis_document, pack_probe_states
from sungrow_modbus.battery import (
    INVERTER_TYPE,
    PACK_VOLTAGE,
    probe_units,
    search_units,
)

PACK_200 = diagnosis_document.PACK_PROBES[200]
PACK_2 = diagnosis_document.PACK_PROBES[2]
TYPE_2 = diagnosis_document.DEVICE_TYPE_PROBES[2]


class Unit:
    """A unit answering `words` by protocol address, refusing the rest."""

    def __init__(self, words: dict[int, int] | None, *, silent: bool = False):
        """Answer `words`; with `silent`, time out on everything."""
        self.words = words or {}
        self.silent = silent

    async def read_input_registers(self, address: int, count: int) -> list[int]:
        """Answer, refuse with 0x02, or time out."""
        if self.silent:
            raise ModbusTimeoutError("no answer")
        if address not in self.words:
            raise IllegalDataAddressError("illegal data address")
        return [self.words[address]] + [0] * (count - 1)


def _units(**by_id: Unit):
    silent = Unit(None, silent=True)
    return lambda unit_id: by_id.get(f"u{unit_id}", silent)


async def test_a_pack_on_its_own_lan_port_answers_at_200() -> None:
    units = _units(u200=Unit({PACK_VOLTAGE.address: 1990}))
    assert await probe_units(units) == 200


async def test_a_pack_behind_a_dongle_answers_at_2_and_names_no_device_type() -> None:
    units = _units(u2=Unit({PACK_VOLTAGE.address: 1990}))
    assert await probe_units(units) == 2


async def test_a_device_type_of_zero_is_still_a_pack() -> None:
    words = {PACK_VOLTAGE.address: 1990, INVERTER_TYPE.address: 0}
    assert await probe_units(_units(u2=Unit(words))) == 2


async def test_a_slave_inverter_at_2_is_not_a_pack() -> None:
    """It answers a device type code, which no pack does."""
    words = {PACK_VOLTAGE.address: 1990, INVERTER_TYPE.address: 0x0E0F}
    assert await probe_units(_units(u2=Unit(words))) is None


async def test_a_dongles_zero_voltage_is_no_pack() -> None:
    units = _units(u200=Unit({PACK_VOLTAGE.address: 0}), u2=Unit({}))
    assert await probe_units(units) is None


async def test_a_search_keeps_a_refusal_apart_from_a_silence() -> None:
    """The evidence a third-party pack is named by, and a lost read is not."""
    search = await search_units(_units(u200=Unit({})))

    assert search.unit is None
    assert pack_probe_states(search) == {PACK_200: "refused", PACK_2: "no answer"}


async def test_a_slave_inverter_at_2_is_published_as_one() -> None:
    words = {PACK_VOLTAGE.address: 1990, INVERTER_TYPE.address: 0x0E0F}
    search = await search_units(_units(u200=Unit({}), u2=Unit(words)))

    states = pack_probe_states(search)
    assert states == {PACK_200: "refused", PACK_2: "present", TYPE_2: "present"}
    assert diagnosis_document.no_sungrow_pack(states)
    assert diagnosis_document.battery_pack_unit(states) is None


async def test_a_pack_found_names_its_unit_and_asks_no_further() -> None:
    search = await search_units(_units(u200=Unit({PACK_VOLTAGE.address: 1990})))

    states = pack_probe_states(search)
    assert states == {PACK_200: "present"}
    assert diagnosis_document.battery_pack_unit(states) == 200


async def test_a_zero_voltage_is_neither_a_pack_nor_a_refusal() -> None:
    """A dongle's 0 decodes as a value; it must not read as a pack or as none."""
    search = await search_units(
        _units(u200=Unit({PACK_VOLTAGE.address: 0}), u2=Unit({}))
    )

    states = pack_probe_states(search)
    assert states == {PACK_200: "unavailable", PACK_2: "refused"}
    assert diagnosis_document.battery_pack_unit(states) is None
    assert not diagnosis_document.no_sungrow_pack(states)


def test_no_search_publishes_nothing() -> None:
    assert pack_probe_states(None) == {}
