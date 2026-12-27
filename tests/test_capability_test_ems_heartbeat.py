"""The capability test's EMS heartbeat check: register 13080 ends a charge.

The mock house here does what the maintainer's SH10RT did on 2026-12-08 and
2026-12-14 (P020): entering External EMS starts a countdown at 20 s, a word
written to 13080 restarts it, and at 0 the inverter leaves External EMS and
clears the charge command and its power. What is tested is the procedure: when
it runs, how it judges the moment the charge ended, and what it puts back.
"""

from __future__ import annotations

from typing import Any

from modbus_connection import ModbusConnectionError, ServerDeviceFailureError
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import (
    CONFIRMED,
    NO_EFFECT,
    REFUSED,
    CapabilityTest,
    Options,
)
from sungrow_modbus.capability_test.probes import EMS_HEARTBEAT
from sungrow_modbus.capability_test.records import Sample
from sungrow_modbus.capability_test.verdicts import INCONCLUSIVE, SKIPPED

from .conftest import FakeClock

#: Protocol addresses, one below the registers.
BATTERY_POWER = 5213  # input 5214-5215, int32 low word first
SOC = 13022  # input 13023, 0.1 %
EMS_MODE = 13049  # holding 13050
FORCED_CMD = 13050  # holding 13051
FORCED_W = 13051  # holding 13052
HEARTBEAT = 13079  # holding 13080, s


class House:
    """A house whose inverter counts its heartbeat down on the test's clock."""

    def __init__(
        self,
        unit: MockModbusUnit,
        *,
        holds_the_word: bool = True,
        counts: bool = True,
        full_after: float | None = None,
        pv_charge: int = 0,
    ) -> None:
        """Make `unit` a running hybrid at 50 % in self-consumption."""
        self.unit = unit
        self.clock = FakeClock()
        self.holds_the_word = holds_the_word
        self.counts = counts
        self.full_after = full_after
        self.pv_charge = pv_charge
        self.until: float | None = None
        self.began = 0.0
        self.writes: list[tuple[int, int]] = []
        self.refuses: BaseException | None = None
        unit.input[SOC] = 500
        # BDC rated power 5 kW, so the forced charge power resolves.
        unit.input[5621] = 0
        unit.input[5622] = 1000
        unit.input[5627] = 50
        unit.holding.update({EMS_MODE: 0, FORCED_CMD: 0xCC, FORCED_W: 0, HEARTBEAT: 0})
        plain_write, plain_read = unit.write_register, unit.read_input_registers

        async def write_register(address: int, value: int) -> None:
            self._count()
            if address == HEARTBEAT and self.refuses is not None:
                raise self.refuses
            self.writes.append((address, value))
            now = self.clock.monotonic()
            if address == HEARTBEAT:
                if unit.holding[EMS_MODE] in (3, 4) and self.holds_the_word:
                    self.until = now + value
                return
            await plain_write(address, value)
            if address == EMS_MODE:
                self.until = now + 20 if value in (3, 4) else None
                self.began = now
            self._flow()

        async def read_input_registers(address: int, count: int) -> list[int]:
            self._count()
            return await plain_read(address, count)

        unit.write_register = write_register  # type: ignore[method-assign]
        unit.read_input_registers = read_input_registers  # type: ignore[method-assign]
        self._flow()

    def _age(self) -> float:
        return self.clock.monotonic() - self.began

    def _count(self) -> None:
        if self.counts and self.until is not None:
            left = self.until - self.clock.monotonic()
            if left <= 0:
                self.until = None
                self.unit.holding.update({EMS_MODE: 0, FORCED_CMD: 0xCC, FORCED_W: 0})
                left = 0
            self.unit.holding[HEARTBEAT] = int(left)
        self._flow()

    def _flow(self) -> None:
        held = self.unit.holding
        forced = held[EMS_MODE] in (2, 3) and held[FORCED_CMD] == 0xAA
        if forced and self.full_after is not None and self._age() > self.full_after:
            forced = False
        word = -(held[FORCED_W] if forced else self.pv_charge) & 0xFFFFFFFF
        self.unit.input[BATTERY_POWER] = word & 0xFFFF
        self.unit.input[BATTERY_POWER + 1] = word >> 16

    async def run(
        self, *, direct: bool | None = None, **options: Any
    ) -> CapabilityTest:
        """Read the house and return a run past its preflight."""
        inverter = SungrowInverter(self.unit)
        await inverter.async_update()
        run = CapabilityTest(inverter, options=Options(**options), clock=self.clock)
        run._plan_budget()
        await run._preflight()
        if direct is not None:
            run.direct = direct
        # The preflight writes some controls their own word (`_refuses_its_own`).
        self.writes.clear()
        return run

    def as_found(self) -> bool:
        """Whether the three registers are back where the run found them."""
        held = self.unit.holding
        return (held[EMS_MODE], held[FORCED_CMD], held[FORCED_W]) == (0, 0xCC, 0)


async def test_without_leave_nothing_is_written(sungrow_unit: MockModbusUnit) -> None:
    house = House(sungrow_unit)
    run = await house.run()

    assert await run._ems_heartbeat_effect() == []
    assert house.writes == []


@pytest.mark.parametrize("direct", [True, False, None])
async def test_a_charge_ended_by_the_word_written_is_confirmed(
    sungrow_unit: MockModbusUnit, direct: bool | None
) -> None:
    house = House(sungrow_unit)
    run = await house.run(ems_heartbeat=True)
    run.direct = direct

    [result] = await run._ems_heartbeat_effect()

    assert result.verdict == CONFIRMED, result.detail
    assert (result.commanded, result.commanded_unit) == (40, "s")
    assert (result.before, result.during, result.after) == (0, 1250, 0)
    assert (HEARTBEAT, 40) in house.writes
    assert "ended by itself between 38 and 40 s" in str(result.detail)
    # Only a cable's reading of the mode is the register's own.
    assert ("set its EMS mode to 0" in str(result.detail)) is (direct is True)
    assert all(row.restored for row in await run.async_restore())
    assert house.as_found()
    # 13080 is never put back: what writing its 0 does was never measured.
    assert [word for at, word in house.writes if at == HEARTBEAT] == [40]


async def test_the_charge_runs_under_external_ems_power_first(
    sungrow_unit: MockModbusUnit,
) -> None:
    house = House(sungrow_unit)
    run = await house.run(ems_heartbeat=True)

    await run._ems_heartbeat_effect()

    assert house.writes[:4] == [
        (FORCED_W, 1250),
        (EMS_MODE, 3),
        (FORCED_CMD, 0xAA),
        (HEARTBEAT, 40),
    ]


async def test_a_charge_ended_at_the_inverters_own_20_s_is_no_effect(
    sungrow_unit: MockModbusUnit,
) -> None:
    """The word was taken and not held: the case 40 s was chosen to show."""
    house = House(sungrow_unit, holds_the_word=False)
    run = await house.run(ems_heartbeat=True)

    [result] = await run._ems_heartbeat_effect()

    assert result.verdict == NO_EFFECT
    assert "own 20 s" in str(result.detail)


async def test_a_charge_nothing_ends_is_stopped_by_the_check(
    sungrow_unit: MockModbusUnit,
) -> None:
    house = House(sungrow_unit, counts=False)
    run = await house.run(ems_heartbeat=True)

    [result] = await run._ems_heartbeat_effect()

    assert result.verdict == NO_EFFECT
    assert "still charging" in str(result.detail)
    assert house.as_found()


async def test_a_charge_the_pack_ended_is_not_the_heartbeat(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Still in External EMS when the charge ended: something else ended it."""
    house = House(sungrow_unit, counts=False, full_after=35)
    run = await house.run(ems_heartbeat=True, direct=True)

    [result] = await run._ems_heartbeat_effect()

    assert result.verdict == INCONCLUSIVE
    assert "still in External EMS" in str(result.detail)


@pytest.mark.parametrize(
    ("low", "high", "holds"),
    [
        # Lost from before 20 s until after 40 s: either could have ended it.
        (14, 45, True),
        # The default's end, hidden until 34 s.
        (14, 34, False),
        # Lost for good, part way and from the start.
        (14, 500, True),
        (0, 500, True),
    ],
)
async def test_lost_reads_settle_nothing(
    sungrow_unit: MockModbusUnit, low: float, high: float, holds: bool
) -> None:
    house = House(sungrow_unit, holds_the_word=holds)
    run = await house.run(ems_heartbeat=True)
    read = run._sample

    async def sample() -> Sample:
        seen = await read()
        charging = any(at == HEARTBEAT for at, _ in house.writes)
        lost = charging and low <= house._age() < high
        return seen._replace(battery=None) if lost else seen

    run._sample = sample  # type: ignore[method-assign]

    [result] = await run._ems_heartbeat_effect()

    assert result.verdict == INCONCLUSIVE, result.detail
    assert house.as_found()


@pytest.mark.parametrize(
    ("error", "direct", "verdict"),
    [
        (ServerDeviceFailureError(message="0x04"), True, REFUSED),
        # A busy WiNet-S answers 0x04 to writes it would take.
        (ServerDeviceFailureError(message="0x04"), False, INCONCLUSIVE),
        (ModbusConnectionError("connection lost"), True, INCONCLUSIVE),
    ],
)
async def test_a_write_that_fails_ends_the_charge_at_once(
    sungrow_unit: MockModbusUnit,
    error: BaseException,
    direct: bool,
    verdict: str,
) -> None:
    house = House(sungrow_unit)
    run = await house.run(ems_heartbeat=True, direct=direct)
    house.refuses = error

    [result] = await run._ems_heartbeat_effect()

    assert result.verdict == verdict
    assert house.as_found()


async def test_a_dry_run_writes_nothing(sungrow_unit: MockModbusUnit) -> None:
    house = House(sungrow_unit)
    run = await house.run(ems_heartbeat=True, dry_run=True)

    [result] = await run._ems_heartbeat_effect()

    assert result.verdict == SKIPPED
    assert house.writes == []


@pytest.mark.parametrize("mode", [3, 4])
async def test_another_controllers_heartbeat_is_left_alone(
    sungrow_unit: MockModbusUnit, mode: int
) -> None:
    house = House(sungrow_unit, counts=False)
    sungrow_unit.holding[EMS_MODE] = mode
    run = await house.run(ems_heartbeat=True)

    assert await run._ems_heartbeat_effect() == []
    assert house.writes == []
    assert any("another controller" in note for note in run.unestablished)


async def test_a_battery_already_charging_is_not_measured(
    sungrow_unit: MockModbusUnit,
) -> None:
    house = House(sungrow_unit, pv_charge=2000)
    run = await house.run(ems_heartbeat=True)

    assert await run._ems_heartbeat_effect() == []
    assert house.writes == []
    assert any("charging already" in note for note in run.unestablished)


async def test_a_full_battery_is_not_charged(sungrow_unit: MockModbusUnit) -> None:
    house = House(sungrow_unit)
    sungrow_unit.input[SOC] = 950
    run = await house.run(ems_heartbeat=True)

    assert await run._ems_heartbeat_effect() == []
    assert house.writes == []


async def test_the_heartbeat_is_never_in_a_snapshot(
    sungrow_unit: MockModbusUnit,
) -> None:
    """A restore would write its 0, and what that does was never measured."""
    house = House(sungrow_unit)
    run = await house.run(ems_heartbeat=True)

    assert EMS_HEARTBEAT.field not in run.snapshot.values
    assert EMS_HEARTBEAT.field not in run.snapshot.raw
