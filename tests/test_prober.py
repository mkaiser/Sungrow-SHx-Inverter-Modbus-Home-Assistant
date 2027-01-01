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
    ServerDeviceBusyError,
    ServerDeviceFailureError,
)
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import DOMAIN
from homeassistant.core import HomeAssistant
from sungrow_modbus.addresses import DIRECT_ONLY_PROBE
from sungrow_modbus.battery import INVERTER_TYPE, PACK_UNITS, PACK_VOLTAGE, probe_units
from sungrow_modbus.device import LINK_BACK_ASKS
from sungrow_modbus.prober import Prober
from sungrow_modbus.sweep import async_sweep

from .conftest import SERIAL
from .flow_helpers import ENTRY_DATA
from .test_battery_entities import PACK_WORDS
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

    # 200 first, as where the route is unknown.
    found = await async_sweep(Prober(link, 1), module=False)
    assert (found.pack, found.wallbox) == (2, 3)


async def test_without_the_wait_both_are_lost() -> None:
    """What the wait is for: the same link, asked as before."""
    link = Held({1: INVERTER, 2: PACK, 3: WALLBOX})

    assert await probe_units(link, PACK_UNITS) is None


async def test_through_a_module_the_pack_is_asked_where_it_is() -> None:
    link = Held({1: INVERTER, 2: PACK})

    assert (await async_sweep(Prober(link, 1), module=True)).packs == (2,)
    assert 200 not in link.asked


@pytest.mark.parametrize(("module", "unit"), [(False, 200), (True, 2)])
async def test_both_pack_units_are_asked_whatever_the_route(module, unit) -> None:
    """200 first on the cable; through a module last, where none answered nearer."""
    link = Held({1: INVERTER, unit: PACK})
    assert (await async_sweep(Prober(link, 1), module=module)).pack == unit

    link = Held({1: INVERTER})
    await async_sweep(Prober(link, 1), module=module)
    assert {2, 200} <= set(link.asked)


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


class LosesOne(Held):
    """The same link, where one unit loses its first question and no more."""

    def __init__(self, units: dict[int, dict[int, int]], flaky: int) -> None:
        """Answer these units, `flaky` only from its second question on."""
        super().__init__(units)
        self.flaky = flaky
        self.kept = units[flaky]

    def __call__(self, unit_id: int) -> Held._Unit:
        """Return one unit."""
        unit = super().__call__(unit_id)
        if unit_id != self.flaky:
            return unit
        link, read = self, unit.read_input_registers

        async def read_input_registers(address: int, count: int) -> list[int]:
            there = {**link.units, unit_id: link.kept}
            if unit_id not in link.asked:
                there.pop(unit_id)
            link.units = there
            return await read(address, count)

        unit.read_input_registers = read_input_registers  # type: ignore[method-assign]
        return unit


async def test_a_unit_that_loses_one_read_is_asked_once_more_and_found() -> None:
    """A busy dongle loses one read; that is not a pack that is not there."""
    link = LosesOne({1: INVERTER, 200: PACK}, flaky=200)
    prober = Prober(link, 1)

    unit = prober(200)
    assert await unit.read_input_registers(PACK_VOLTAGE.address, 1) == [1944]
    assert link.asked.count(200) == 2
    assert 200 not in prober.silent


async def test_the_one_more_ask_waits_for_the_link_and_then_pauses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A short retry is not a retry: the pause is the contention backoff's."""
    from sungrow_modbus import prober as prober_module

    monkeypatch.setattr(prober_module, "RETRY_PAUSE", 7.5)
    slept: list[float] = []

    async def sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(prober_module.asyncio, "sleep", sleep)
    link = LosesOne({1: INVERTER, 200: PACK}, flaky=200)
    await Prober(link, 1)(200).read_input_registers(PACK_VOLTAGE.address, 1)

    assert 7.5 in slept
    # The inverter answered between the two asks of the pack.
    first, second = (i for i, unit in enumerate(link.asked) if unit == 200)
    assert 1 in link.asked[first:second]


async def test_a_unit_that_stays_silent_is_asked_twice_and_no_more() -> None:
    link = Held({1: INVERTER})
    prober = Prober(link, 1)

    for _ in range(3):
        with pytest.raises((ModbusTimeoutError, ModbusConnectionError)):
            await prober(200).read_input_registers(PACK_VOLTAGE.address, 1)
    assert link.asked.count(200) == 4
    assert 200 in prober.silent


async def test_a_unit_that_answered_before_is_not_asked_twice() -> None:
    """Its lost read is the link's, and the poll asks again anyway."""
    link = Held({1: INVERTER, 200: PACK})
    prober = Prober(link, 1)
    unit = prober(200)
    await unit.read_input_registers(PACK_VOLTAGE.address, 1)

    link.units = {1: INVERTER}
    with pytest.raises((ModbusTimeoutError, ModbusConnectionError)):
        await unit.read_input_registers(PACK_VOLTAGE.address, 1)
    assert link.asked.count(200) == 2


class Busy(Held):
    """The same link, where some units answer busy to their first questions.

    What a WiNet-S shared with other clients does: 0x04 (`ServerDeviceFailureError`)
    to about half of the reads it answers alone at gerd's, or 0x06.
    """

    def __init__(
        self,
        units: dict[int, dict[int, int]],
        busy: dict[int, int],
        error: type[Exception] = ServerDeviceFailureError,
    ) -> None:
        """Answer these units; each in `busy` answers busy that many times first."""
        super().__init__(units)
        self.busy = dict(busy)
        self.error = error

    def __call__(self, unit_id: int) -> Held._Unit:
        """Return one unit."""
        unit = super().__call__(unit_id)
        link, read = self, unit.read_input_registers

        async def read_input_registers(address: int, count: int) -> list[int]:
            if link.busy.get(unit_id, 0) > 0:
                link.busy[unit_id] -= 1
                link.asked.append(unit_id)
                raise link.error(message="busy")
            return await read(address, count)

        unit.read_input_registers = read_input_registers  # type: ignore[method-assign]
        return unit


@pytest.mark.parametrize("error", [ServerDeviceFailureError, ServerDeviceBusyError])
async def test_a_busy_answer_is_asked_once_more_after_the_link_and_the_pause(
    monkeypatch: pytest.MonkeyPatch, error: type[Exception]
) -> None:
    """0x04 and 0x06 say "ask me later", so the prober asks later."""
    from sungrow_modbus import prober as prober_module

    monkeypatch.setattr(prober_module, "RETRY_PAUSE", 7.5)
    slept: list[float] = []

    async def sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(prober_module.asyncio, "sleep", sleep)
    link = Busy({1: INVERTER, 2: PACK}, {2: 1}, error)
    prober = Prober(link, 1)

    assert await prober(2).read_input_registers(PACK_VOLTAGE.address, 1) == [1944]
    assert slept == [7.5]
    first, second = (i for i, unit in enumerate(link.asked) if unit == 2)
    assert 1 in link.asked[first:second]
    assert prober.has_answered(2)
    assert 2 not in prober.busy


async def test_a_unit_busy_twice_is_busy_neither_there_nor_silent() -> None:
    """Never recorded as not there, and no reason to walk on past it either."""
    link = Busy({1: INVERTER, 2: PACK}, {2: 2})
    prober = Prober(link, 1)

    with pytest.raises(ServerDeviceFailureError):
        await prober(2).read_input_registers(PACK_VOLTAGE.address, 1)
    assert link.asked.count(2) == 2
    assert prober.busy == {2}
    assert not prober.has_answered(2)
    assert 2 not in prober.silent


async def test_a_busy_unit_costs_one_pause_and_no_more() -> None:
    """Each probe after the first asks it once: a busy WiNet-S is asked, not held."""
    link = Busy({1: INVERTER}, {3: 5})
    prober = Prober(link, 1)

    for _ in range(3):
        with pytest.raises(ServerDeviceFailureError):
            await prober(3).read_input_registers(PACK_VOLTAGE.address, 1)
    assert link.asked.count(3) == 4
    assert link.asked.count(1) == 1


async def test_busy_then_no_answer_is_busy_not_silent() -> None:
    """It answered, if only busy: a silent unit is kept and never asked again."""
    link = Busy({1: INVERTER}, {3: 1})
    prober = Prober(link, 1)

    with pytest.raises((ModbusTimeoutError, ModbusConnectionError)):
        await prober(3).read_input_registers(PACK_VOLTAGE.address, 1)
    assert prober.busy == {3}
    assert 3 not in prober.silent


async def test_a_pack_whose_type_code_is_answered_busy_is_found_on_the_second_ask() -> (
    None
):
    """The voltage answered, the type code 0x04: no pack was the answer before."""
    pack = {PACK_VOLTAGE.address: 1944}
    link = Busy({1: INVERTER, 2: pack}, {})
    prober = Prober(link, 1)
    unit = prober(2)
    assert await unit.read_input_registers(PACK_VOLTAGE.address, 1) == [1944]

    link.busy[2] = 1
    with pytest.raises(IllegalDataAddressError):
        await unit.read_input_registers(INVERTER_TYPE.address, 1)
    assert 2 not in prober.busy

    # Through the pack's own probe, the type code alone answered busy once.
    link = Busy({1: INVERTER, 2: pack}, {})
    original = link.__call__
    seen: set[int] = set()

    def busy_type_code_once(unit_id: int) -> Held._Unit:
        unit = original(unit_id)
        read = unit.read_input_registers

        async def read_input_registers(address: int, count: int) -> list[int]:
            if unit_id == 2 and address == INVERTER_TYPE.address and 2 not in seen:
                seen.add(2)
                raise ServerDeviceFailureError(message="busy")
            return await read(address, count)

        unit.read_input_registers = read_input_registers  # type: ignore[method-assign]
        return unit

    assert await probe_units(Prober(busy_type_code_once, 1), (2,)) == 2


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
