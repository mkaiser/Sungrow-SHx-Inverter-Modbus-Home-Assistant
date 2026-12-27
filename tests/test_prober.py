"""A unit nobody answers on must not cost the units that do answer.

`Held` is the link measured at gerd's on 2026-12-20, a proxy in front of a
WiNet-S: 20 s after a question to a silent unit nothing gets through, and a
reader that gives up after 10 s loses the next question too.
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection import (
    IllegalDataAddressError,
    ModbusConnectionError,
    ModbusTimeoutError,
)
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import DOMAIN
from custom_components.sungrow_modbus.route import (
    ROUTE_DIRECT,
    ROUTE_MODULE,
    ROUTE_WINET,
    pack_units,
)
from homeassistant.core import HomeAssistant
from sungrow_modbus.addresses import DIRECT_ONLY_PROBE
from sungrow_modbus.battery import PACK_VOLTAGE, probe_units
from sungrow_modbus.device import LINK_BACK_ASKS
from sungrow_modbus.prober import Prober
from sungrow_modbus.wallbox import probe_units as wallbox_probe_units

from .conftest import SERIAL
from .test_battery_entities import ENTRY_DATA, PACK_WORDS
from .wallbox_helpers import WORDS as WALLBOX_WORDS

TIMEOUT = 10.0
HELD = 20.0


class Held:
    """The link, on a clock of its own: each question costs time."""

    def __init__(self, units: dict[int, dict[int, int]]) -> None:
        """Answer these units; any other one is silent and holds the link."""
        self.units = units
        self.now = 0.0
        self.until = 0.0
        self.asked: list[int] = []

    def __call__(self, unit_id: int) -> Held._Unit:
        """Return one unit."""
        return Held._Unit(self, unit_id)

    class _Unit:
        def __init__(self, link: Held, unit_id: int) -> None:
            self.link, self.unit_id = link, unit_id

        async def read_input_registers(self, address: int, count: int) -> list[int]:
            link = self.link
            link.asked.append(self.unit_id)
            if link.now < link.until:
                if link.until - link.now > TIMEOUT:
                    link.now += TIMEOUT
                    raise ModbusTimeoutError("no answer")
                link.now = link.until
                raise ModbusConnectionError("the connection was lost")
            if self.unit_id not in link.units:
                link.until = link.now + HELD
                link.now += TIMEOUT
                raise ModbusTimeoutError("no answer")
            words = link.units[self.unit_id]
            if address not in words:
                raise IllegalDataAddressError(message="refused")
            return [words.get(address + i, 0) for i in range(count)]


INVERTER = {4999: 0x0E0F}
PACK = {PACK_VOLTAGE.address: 1944}
WALLBOX = dict(WALLBOX_WORDS["input"])


async def test_the_pack_and_the_wallbox_are_found_past_a_silent_unit() -> None:
    link = Held({1: INVERTER, 2: PACK, 3: WALLBOX})
    prober = Prober(link, 1)

    # 200 first, as where the route is unknown.
    assert await probe_units(prober, pack_units(None)) == 2
    assert await wallbox_probe_units(prober) == 3


async def test_without_the_wait_both_are_lost() -> None:
    """What the wait is for: the same link, asked as before."""
    link = Held({1: INVERTER, 2: PACK, 3: WALLBOX})

    assert await probe_units(link, pack_units(None)) is None


async def test_through_a_module_the_pack_is_asked_where_it_is() -> None:
    link = Held({1: INVERTER, 2: PACK})

    assert await probe_units(Prober(link, 1), pack_units(ROUTE_WINET)) == 2
    assert 200 not in link.asked


@pytest.mark.parametrize(
    ("route", "first"),
    [(ROUTE_DIRECT, 200), (None, 200), (ROUTE_WINET, 2), (ROUTE_MODULE, 2)],
)
def test_both_units_are_asked_whatever_the_route(route, first) -> None:
    units = pack_units(route)
    assert units[0] == first
    assert set(units) == {2, 200}


async def test_a_refusal_waits_for_nothing() -> None:
    """The unit answered: the link is fine."""
    link = Held({1: INVERTER, 3: {}})
    with pytest.raises(IllegalDataAddressError):
        await Prober(link, 1)(3).read_input_registers(10740, 1)
    assert link.asked == [3]


async def test_an_endpoint_that_went_away_costs_the_wait_once() -> None:
    link = Held({})
    prober = Prober(link, 1)
    for unit_id in (200, 2, 3):
        with pytest.raises((ModbusTimeoutError, ModbusConnectionError)):
            await prober(unit_id).read_input_registers(10740, 1)
    assert link.asked.count(1) == LINK_BACK_ASKS


async def test_setup_reads_the_route_before_any_silent_unit(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Read after one, 6100 got no answer and the connection stayed unknown."""
    asked: list[tuple[int, int]] = []

    class Seen:
        def __init__(self, unit_id: int) -> None:
            self.unit_id = unit_id

        async def read_input_registers(self, address: int, count: int) -> list[int]:
            asked.append((self.unit_id, address))
            if self.unit_id == 1:
                return await sungrow_unit.read_input_registers(address, count)
            if self.unit_id == 2 and address in PACK_WORDS:
                return [PACK_WORDS.get(address + i, 0) for i in range(count)]
            raise ModbusTimeoutError("no answer")

        def __getattr__(self, name: str):
            return getattr(sungrow_unit, name)

    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        side_effect=lambda _h, _e, _p, unit_id: Seen(unit_id),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    route = next(
        i
        for i, (_u, address) in enumerate(asked)
        if address == DIRECT_ONLY_PROBE.address
    )
    other = next(i for i, (unit_id, _a) in enumerate(asked) if unit_id != 1)
    assert route < other
