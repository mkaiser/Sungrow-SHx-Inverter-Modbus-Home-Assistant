"""A dongle's lone 0 against its block's word: which the capability test puts back.

Through a WiNet-S or S2 a read answers by its first register: one starting on
33208 can get the dongle's own copy, one starting below it the inverter's word.
An MG6RL's WiNet-S2 read 33208 as 85 in a block and with its neighbours, 0
alone (#786, 2027-01-01); at gerd and bar12 the cable held the block's word at
every register where the two differed. The maintainer's decision (T-357
(WiNet-S2 forced-charging read)): only there -- a dongle, the lone read 0, the
block and the neighbours agreeing -- the block's word is the snapshot's, and the
restore confirms it by the blocks. Every other disagreement is still two
answers and never written.
"""

from __future__ import annotations

from modbus_connection import IllegalDataAddressError, ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import CapabilityTest, Options, Snapshot
from sungrow_modbus.capability_test.probes import CHARGE_ENABLE
from sungrow_modbus.capability_test.verdicts import NO_SNAPSHOT, TWO_ANSWERS
from sungrow_modbus.dump import BLOCK

from .conftest import FakeClock

#: Protocol addresses, one below the registers.
CLOCK = 4999  # holding 5000-5005
BATTERY_POWER = 5213  # input 5214-5215
SOC = 13022  # input 13023, 0.1 %
MAX_SOC = 13057  # holding 13058, 0.1 %
ENABLE = 33207  # holding 33208, forced charging: 0xAA on, 0x55 off
SCHEDULE = range(33206, 33219)  # holding 33207-33219, the component's block
FIELD = CHARGE_ENABLE.field
OFF, ON = 0x55, 0xAA


class Dongle:
    """Answer reads as a WiNet-S does by their first register.

    A read of 33208 alone gets `alone` (the dongle's copy, or an exception);
    the component's block (from 33207) gets `neighbours` where set; the dump's
    block (32 registers from below) gets `block` where set. Every read is
    logged, so a test can see which read a restore took.
    """

    def __init__(self, unit: MockModbusUnit) -> None:
        """Wrap `unit`'s holding reads."""
        self.unit = unit
        self.through = unit.read_holding_registers
        self.alone: int | Exception = 0
        self.neighbours: int | None = None
        self.block: int | Exception | None = None
        self.reads: list[tuple[int, int]] = []
        unit.read_holding_registers = self.read  # type: ignore[method-assign]

    async def read(self, address: int, count: int) -> list[int]:
        """Answer one holding read."""
        self.reads.append((address, count))
        words = list(await self.through(address, count))
        if not address <= ENABLE < address + count:
            return words
        if address == ENABLE and count == 1:
            if isinstance(self.alone, Exception):
                raise self.alone
            return [self.alone]
        if count == BLOCK:
            if isinstance(self.block, Exception):
                raise self.block
            if self.block is not None:
                words[ENABLE - address] = self.block
        elif self.neighbours is not None:
            words[ENABLE - address] = self.neighbours
        return words


@pytest.fixture
def house(sungrow_unit: MockModbusUnit) -> MockModbusUnit:
    """Return an SH10RT at 50 %, 14:00, forced charging off (85)."""
    unit = sungrow_unit
    unit.holding.update(
        dict(zip(range(CLOCK, CLOCK + 6), (2026, 10, 31, 14, 0, 0), strict=True))
    )
    unit.input[SOC] = 500
    unit.holding[MAX_SOC] = 1000
    unit.input[BATTERY_POWER] = 0
    unit.input[BATTERY_POWER + 1] = 0
    unit.holding.update(dict.fromkeys(SCHEDULE, 0))
    unit.holding[ENABLE] = OFF
    unit.holding[ENABLE + 1] = 1
    return unit


async def _run(unit: MockModbusUnit, transport: bool | None = False) -> CapabilityTest:
    """Return a run past its preflight, on the transport given."""
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter, options=Options(charge_window=True), clock=FakeClock()
    )

    async def detect() -> bool | None:
        return transport

    run._detect_transport = detect  # type: ignore[method-assign]
    run._plan_budget()
    await run._preflight()
    return run


def _row(restores, field: str = FIELD):  # type: ignore[no-untyped-def]
    return next(row for row in restores if row.field == field)


# -- the measured case ----------------------------------------------------------


async def test_the_block_word_is_taken_written_restored_and_read_back_in_blocks(
    house: MockModbusUnit,
) -> None:
    """85 in the block and with its neighbours, 0 alone, through a dongle."""
    dongle = Dongle(house)
    run = await _run(house)

    assert run.snapshot.raw[FIELD] == OFF
    assert run.snapshot.values[FIELD] == OFF
    assert run.snapshot.from_block == [FIELD]
    assert run.conditions["words_from_block"] == {FIELD: {"alone": 0, "block": OFF}}
    assert FIELD not in run.snapshot.unreadable

    assert await run._write(CHARGE_ENABLE, ON) is None
    assert house.holding[ENABLE] == ON
    dongle.reads.clear()

    restores = await run.async_restore()

    assert house.holding[ENABLE] == OFF
    row = _row(restores)
    assert row.restored
    assert "read back in its blocks" in (row.detail or "")
    assert run.code != 5
    # Confirmed by reads starting below 33208, never by the lone read.
    assert (ENABLE, 1) not in dongle.reads
    assert any(start < ENABLE and count == BLOCK for start, count in dongle.reads)
    assert (SCHEDULE.start, len(SCHEDULE)) in dongle.reads


async def test_a_block_that_does_not_show_the_word_is_not_a_restore(
    house: MockModbusUnit,
) -> None:
    """The write taken is no evidence for this word: the blocks have to show it."""
    dongle = Dongle(house)
    run = await _run(house)
    await run._write(CHARGE_ENABLE, ON)
    dongle.block = ON  # the dump's block stuck on the test's word

    restores = await run.async_restore()

    row = _row(restores)
    assert not row.restored
    assert "blocks" in (row.detail or "")
    assert run.code == 5


async def test_a_block_read_back_that_times_out_is_not_a_match(
    house: MockModbusUnit,
) -> None:
    """A lost read shows nothing; None never reads as the word."""
    dongle = Dongle(house)
    run = await _run(house)
    await run._write(CHARGE_ENABLE, ON)
    dongle.block = ModbusTimeoutError("lost")

    restores = await run.async_restore()

    assert house.holding[ENABLE] == OFF  # written, but not seen
    assert not _row(restores).restored
    assert run.code == 5


async def test_a_repair_confirms_a_block_word_by_the_blocks(
    house: MockModbusUnit,
) -> None:
    """A repair restores with no preflight: the snapshot carries `from_block`."""
    dongle = Dongle(house)
    run = await _run(house)
    await run._write(CHARGE_ENABLE, ON)
    saved = Snapshot.from_dict(run.snapshot.to_dict())
    assert saved.from_block == [FIELD]

    house.fail_read(
        6099, IllegalDataAddressError(message="a WiNet-S"), register_type="input"
    )
    inverter = SungrowInverter(house)
    await inverter.async_update()
    repair = CapabilityTest(inverter, clock=FakeClock())
    dongle.reads.clear()
    restores = await repair.async_restore(saved)

    assert repair.direct is False
    assert house.holding[ENABLE] == OFF
    assert _row(restores).restored
    assert (ENABLE, 1) not in dongle.reads


# -- every other disagreement is still two answers --------------------------------


async def test_a_lone_read_that_is_not_zero_is_still_two_answers(
    house: MockModbusUnit,
) -> None:
    dongle = Dongle(house)
    dongle.alone = ON
    run = await _run(house)

    assert run.snapshot.unreadable[FIELD] == TWO_ANSWERS
    assert FIELD not in run.snapshot.raw
    assert run.snapshot.from_block == []


async def test_block_and_neighbours_apart_is_still_two_answers(
    house: MockModbusUnit,
) -> None:
    dongle = Dongle(house)
    dongle.neighbours = ON
    run = await _run(house)

    assert run.snapshot.unreadable[FIELD] == TWO_ANSWERS
    assert FIELD not in run.snapshot.raw
    assert run.snapshot.from_block == []


async def test_an_unsettled_transport_is_still_two_answers(
    house: MockModbusUnit,
) -> None:
    """Not known to be a dongle: the framing is a dongle's, so no word is taken."""
    Dongle(house)
    run = await _run(house, transport=None)

    assert run.snapshot.unreadable[FIELD] == TWO_ANSWERS
    assert FIELD not in run.snapshot.raw
    assert run.snapshot.from_block == []


async def test_over_a_cable_the_block_word_is_never_taken(
    house: MockModbusUnit,
) -> None:
    """A cable reads the register: nothing is compared, and no block word taken."""
    Dongle(house)
    run = await _run(house, transport=True)

    assert run.snapshot.from_block == []
    assert "words_from_block" not in run.conditions
    assert run.snapshot.raw.get(FIELD) != OFF


async def test_a_lone_read_that_times_out_is_not_a_zero(
    house: MockModbusUnit,
) -> None:
    """A timeout is no answer: the control is unread, never taken from its block."""
    dongle = Dongle(house)
    dongle.alone = ModbusTimeoutError("lost")
    run = await _run(house)

    assert run.snapshot.unreadable[FIELD] == NO_SNAPSHOT
    assert FIELD not in run.snapshot.raw
    assert run.snapshot.from_block == []
