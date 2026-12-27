"""The capability test's restore, the part that is never optional."""

from __future__ import annotations

import asyncio
from typing import Any

from modbus_connection import (
    IllegalDataAddressError,
    IllegalDataValueError,
    ModbusConnectionError,
    ServerDeviceFailureError,
)
from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.addresses import field_address
from sungrow_modbus.capability_test import (
    MATCH,
    PROBES,
    CapabilityTest,
    Options,
    Snapshot,
    ledger,
)
from sungrow_modbus.capability_test.probes import (
    FORCED_STARTUP,
    FORCED_STARTUP_OFF,
    FORCED_STARTUP_ON,
)
from sungrow_modbus.capability_test.verdicts import SCALE_UNKNOWN
from sungrow_modbus.hybrid_inverter import export_scale

from .capability_run_helpers import (
    CHARGE_ADDRESS,
    CHARGE_POWER,
    EXPORT_LIMIT_ADDRESS,
    EXPORT_MODE_ADDRESS,
    charge_probe,
    firmware,
    preflighted,
    same,
    states_firmware,
)
from .conftest import SH10RT_HOLDING_REGISTERS, SH10RT_INPUT_REGISTERS, FakeClock

# -- the restore is the part that is never optional --------------------------


async def test_the_restore_runs_even_when_the_budget_is_gone(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A run that ran out of time must not be a house left changed.

    Every deadline in the module is consulted by a phase; none is consulted by
    the restore. This is the assertion that keeps it that way -- and it also
    pins that running out of time is recorded as a skip rather than reported as
    a pass.
    """
    full_unit.holding[CHARGE_ADDRESS] = 500
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    clock = FakeClock()
    run = CapabilityTest(inverter, clock=clock)
    effects = run._effects
    plan = run._plan_budget

    def no_time_at_all() -> None:
        # Every phase's deadline is the moment the run starts.
        plan()
        for phase in run._deadlines:
            run._deadlines[phase] = clock.monotonic()

    monkeypatch.setattr(run, "_plan_budget", no_time_at_all)

    async def leave_one_changed() -> list[Any]:
        # A step the budget cut off after its write: without this nothing
        # is left for the restore to do, and one that wrote nothing would pass.
        await run._write(charge_probe(), 400.0)
        return await effects()

    monkeypatch.setattr(run, "_effects", leave_one_changed)

    outcome = await run.async_run()

    assert any(row.verdict == "not run" for row in outcome.probes)
    row = next(row for row in outcome.restores if row.field == CHARGE_POWER)
    assert row.restored
    assert row.attempts >= 1
    assert outcome.not_restored == ()
    assert same(full_unit.holding, before)
    assert outcome.code == 3


async def test_one_register_that_will_not_go_back_does_not_take_the_rest_with_it(
    full_unit: MockModbusUnit,
) -> None:
    """The 2026-09-07 lesson, made into a test.

    That run lost its link during a restore and left one register at 210 W. The
    answer is not to try harder on the stubborn one: it is that its failure must
    not stop the others going back, and that the run must end in the code that
    means the house is still carrying something.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()
    # The register really is holding a probe value now, and really will not take
    # the write that would undo it. Both halves matter: a restore that finds the
    # original value already in place is finished without writing, so a test that
    # only failed the write would pass without exercising anything.
    await run._touch("battery_reserved_soc_for_backup")
    full_unit.holding[13099] = 7
    full_unit.fail_write(13099, ModbusConnectionError("the link went away"))

    restores = await run.async_restore()

    stubborn = next(
        row for row in restores if row.field == "battery_reserved_soc_for_backup"
    )
    assert not stubborn.restored
    assert stubborn.attempts == 5
    assert full_unit.holding[13099] == 7  # still wrong, and the run says so
    assert all(row.restored for row in restores if row.field != stubborn.field)
    assert run.code == 5


@pytest.fixture
def one_to_one() -> MockModbusUnit:
    """Return an SH10RT whose 13074 stores the word it is handed."""
    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(SH10RT_INPUT_REGISTERS)
    unit.holding = dict(SH10RT_HOLDING_REGISTERS)
    unit.input[5621] = 0  # export limit minimum
    unit.input[5622] = 1188  # export limit maximum, 10 W per count: 11880 W
    return unit


async def test_the_restore_puts_back_the_word_where_writes_are_not_multiplied(
    one_to_one: MockModbusUnit,
) -> None:
    """At fwitten's SH10RT-V112 on 2026-09-25, 13074 stored the word it was handed.

    A restore that wrote the *value* back through the write scale would send
    11880 W as 1188, read back 1180, and leave the slave capped at 1.2 kW.
    The snapshot holds the word, which is correct whatever the firmware's
    scale is.
    """
    unit = one_to_one
    unit.holding[13073] = 11880
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()
    await run._touch("export_power_limit")
    unit.holding[13073] = 60  # what a scaled write of 600 W left there

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == "export_power_limit")
    assert row.restored
    assert row.attempts == 1
    assert unit.holding[13073] == 11880


@pytest.mark.parametrize(
    ("house", "multiplies", "factor"),
    [("fwitten", False, 1), ("bar12", True, 10)],
)
async def test_the_run_writes_the_export_limit_at_the_factor_the_device_states(
    house: str, multiplies: bool, factor: int
) -> None:
    """A probe written at the wrong factor is a finding about the run.

    Divided by ten everywhere, fwitten's 1:1 pair refused the probe on
    2026-09-25 -- a tenth of it was below the minimum -- and leg B recorded a
    refusal of a value nobody asked for. Asked first, both firmwares store
    the watts the probe chose, and leg B checks the register rather than the
    run's arithmetic.
    """
    from modbus_connection.mock import MockModbusConnection

    from .conftest import SH10RT_HOLDING_REGISTERS, SH10RT_INPUT_REGISTERS

    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(SH10RT_INPUT_REGISTERS)
    unit.holding = dict(SH10RT_HOLDING_REGISTERS)
    unit.input[5621] = 0  # export limit minimum
    unit.input[5622] = 1188  # export limit maximum, 10 W per count: 11880 W
    unit.holding[EXPORT_LIMIT_ADDRESS] = 11880
    unit.holding[EXPORT_MODE_ADDRESS] = 0xAA
    firmware(unit, multiplies=multiplies)
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()

    rows = await run._readback()

    row = next(row for row in rows if row.field == "export_power_limit")
    assert row.verdict == MATCH, (house, row)
    assert row.raw_word == row.expected_raw
    scale = run.conditions["export_write_scale"]
    assert scale["write_units_per_count"] == factor
    assert not scale["left_changed"]
    assert unit.holding[EXPORT_LIMIT_ADDRESS] == 11880


async def _held_at_zero(*, multiplies: bool, known: bool) -> tuple[Any, Any, Any]:
    """Run the readback at a house holding 0 W with feed-in limitation on."""
    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(SH10RT_INPUT_REGISTERS)
    unit.holding = dict(SH10RT_HOLDING_REGISTERS)
    unit.input[5621] = 0
    unit.input[5622] = 1000
    unit.holding[EXPORT_LIMIT_ADDRESS] = 0
    unit.holding[EXPORT_MODE_ADDRESS] = 0xAA
    if known:
        states_firmware(unit)
    firmware(unit, multiplies=multiplies)
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()
    rows = await run._readback()
    return unit, run, next(row for row in rows if row.field == "export_power_limit")


@pytest.mark.parametrize("multiplies", [False, True])
async def test_an_export_scale_nobody_measured_is_never_guessed(
    *, multiplies: bool
) -> None:
    """At 0 W the scale probe has no word to ask with, and the run does not guess.

    BiergitKraft's SH10T held 0 W on 2026-11-21: the probe declined, the run
    wrote 90 for 900 W, read 90 back through its WiNet-S2 and exited 4, a
    "wrong slope" implicating the device. On a firmware nobody measured the
    limit is not written at all, and the run says so.
    """
    unit, run, row = await _held_at_zero(multiplies=multiplies, known=False)

    assert run.export_write_scale is None
    assert row.written is None
    assert SCALE_UNKNOWN in (row.detail or "")
    assert run.conditions["export_write_scale"]["written_at"] is None
    assert any("no measured one" in note for note in run.unestablished)
    assert 4 not in run._codes
    assert unit.holding[EXPORT_LIMIT_ADDRESS] == 0


async def test_a_probe_that_declines_writes_at_the_factor_of_its_firmware() -> None:
    """The reference firmware multiplies: known from the table, not from a guess."""
    unit, run, row = await _held_at_zero(multiplies=True, known=True)

    assert run.export_write_scale == 10
    assert run.snapshot.export_write_scale == 10
    scale = run.conditions["export_write_scale"]
    assert scale["write_units_per_count"] is None
    assert scale["written_at"] == 10
    assert row.verdict == MATCH, row
    assert any("measured on this firmware" in note for note in run.unestablished)
    assert unit.holding[EXPORT_LIMIT_ADDRESS] == 0


async def test_a_probe_that_could_not_ask_writes_at_the_factor_of_its_firmware(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A lost link during the question is no reason to guess, or to give up."""
    full_unit.holding[EXPORT_LIMIT_ADDRESS] = 5000
    full_unit.holding[EXPORT_MODE_ADDRESS] = 0xAA
    run = await preflighted(full_unit)

    async def lost(*_args: Any, **_kwargs: Any) -> export_scale.Result:
        raise ModbusConnectionError("lost")

    monkeypatch.setattr(export_scale, "async_probe", lost)

    rows = await run._readback()

    scale = run.conditions["export_write_scale"]
    assert scale["write_units_per_count"] is None
    assert scale["written_at"] == 10
    assert "lost" in scale["reason"]
    row = next(row for row in rows if row.field == "export_power_limit")
    assert row.verdict == MATCH, row
    assert full_unit.holding[EXPORT_LIMIT_ADDRESS] == 5000


@pytest.mark.parametrize("leave", [False, True])
async def test_with_limitation_off_the_readback_alone_writes_the_word_as_handed(
    *, leave: bool
) -> None:
    """A firmware nobody measured that stores a write while limitation is off.

    Every firmware measured to multiply ignores a write then, so the word as
    handed is the one safe thing to send -- for this register's readback and
    for nothing after it. With leave to switch the limitation on, the probe
    can ask instead.
    """
    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(SH10RT_INPUT_REGISTERS)
    unit.holding = dict(SH10RT_HOLDING_REGISTERS)
    unit.input[5621] = 0
    unit.input[5622] = 1000
    unit.holding[EXPORT_LIMIT_ADDRESS] = 5000
    unit.holding[EXPORT_MODE_ADDRESS] = 0x55
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter, options=Options(enable_export_limit=leave), clock=FakeClock()
    )
    await run._preflight()
    sent: list[int] = []
    unit.on_write(
        lambda event: (
            sent.append(event.values[0])
            if event.address == EXPORT_LIMIT_ADDRESS
            else None
        )
    )

    rows = await run._readback()

    row = next(row for row in rows if row.field == "export_power_limit")
    scale = run.conditions["export_write_scale"]
    assert row.verdict == MATCH, row
    assert row.written in sent
    assert unit.holding[EXPORT_LIMIT_ADDRESS] == 5000
    if leave:
        # Switched on for the question, the probe could ask: a measurement.
        assert scale["write_units_per_count"] == 1
        assert run.export_write_scale == 1
        return
    assert scale["write_units_per_count"] is None
    assert scale["written_at"] == 1
    assert scale["written_while_off"] is True
    assert any("as handed for its readback alone" in n for n in run.unestablished)
    # Gone again: no later check may write at it.
    assert run.export_write_scale is None
    assert run.snapshot.export_write_scale is None
    assert run._export_limit_unsafe() is not None


async def test_a_simulator_is_written_one_to_one_and_reports_no_finding() -> None:
    """A simulator stores the word as handed, so it is written as one.

    Its seed holds an export limit of 1 W in bounds 0-10000 W, where the scale
    probe declines to ask. Divided by ten, the run read the simulator's own
    arithmetic back as a wrong slope and exited 4 -- a finding from a device
    that can produce none.
    """
    from modbus_connection.mock import MockModbusConnection

    from .conftest import SH10RT_HOLDING_REGISTERS, SH10RT_INPUT_REGISTERS

    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(SH10RT_INPUT_REGISTERS)
    unit.holding = dict(SH10RT_HOLDING_REGISTERS)
    unit.input[5621] = 0
    unit.input[5622] = 1000
    unit.holding[EXPORT_LIMIT_ADDRESS] = 1
    unit.holding[EXPORT_MODE_ADDRESS] = 0xAA
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, options=Options(simulated=True), clock=FakeClock())
    await run._preflight()

    rows = await run._readback()

    row = next(row for row in rows if row.field == "export_power_limit")
    assert row.verdict == MATCH, row
    assert run.export_write_scale == 1


async def test_the_restore_still_puts_back_the_word_on_a_firmware_that_multiplies(
    full_unit: MockModbusUnit,
) -> None:
    """The other firmware, where the raw word is multiplied too.

    So the scaled write is the one that lands, and the check is against the
    snapshot's word either way.
    """
    full_unit.holding[13073] = 5000
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()
    await run._touch("export_power_limit")
    full_unit.holding[13073] = 600

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == "export_power_limit")
    assert row.restored
    assert full_unit.holding[13073] == 5000
    assert run.code != 5


def _stale(unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch) -> None:
    """Make holding reads answer a frozen cache while writes reach the register.

    What a WiNet-S does after forwarding a write: the write lands, and the
    dongle goes on reporting the old word.
    """
    cache = dict(unit.holding)

    async def read_holding_registers(address: int, count: int) -> list[int]:
        return [cache.get(address + offset, 0) for offset in range(count)]

    monkeypatch.setattr(unit, "read_holding_registers", read_holding_registers)


async def test_a_dongle_s_stale_readback_does_not_skip_the_restore(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """At gerd on 2026-11-03 a WiNet-S run left a forced-charging window changed.

    The restore read first, the dongle's cache still showed the original, and
    the write back was skipped as "already holding its original value". So
    through a dongle the snapshot's word is always written.
    """
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    run.direct = False
    _stale(full_unit, monkeypatch)
    await run._write(charge_probe(), 400.0)  # lands; the cache goes on saying 500
    assert full_unit.holding[CHARGE_ADDRESS] == 40

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert row.restored
    assert row.attempts == 1
    assert "WiNet-S" in (row.detail or "")
    assert full_unit.holding[CHARGE_ADDRESS] == 500
    assert run.code != 5


async def test_a_dongle_that_refuses_the_restore_is_not_believed(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stale cache showing the original is no excuse: refused is not restored.

    The run's own write was refused too, and still counts as touched: at gerd
    a window write refused with 0x04 through the dongle had landed.
    """
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    run.direct = False
    _stale(full_unit, monkeypatch)
    full_unit.fail_write(CHARGE_ADDRESS, IllegalDataValueError(message="refused"))
    await run._write(charge_probe(), 400.0)

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert not row.restored
    assert run.code == 5
    # And it says what is not known, and which read settles it.
    assert "not known" in (row.detail or "")
    assert "own port" in (row.detail or "")


async def test_a_dongle_restores_the_export_limit_at_its_measured_factor(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With nothing read back, a raw word taken and multiplied would go unseen.

    So where `export_scale` measured a factor, 13074 goes out at that factor
    alone. The mock multiplies as the firmware does: the snapshot's word 500
    would store 5000 W, and only the word 50 puts back 500 W.
    """
    full_unit.holding[13073] = 500
    run = await preflighted(full_unit)
    run.direct = False
    run.export_write_scale = 10
    _stale(full_unit, monkeypatch)
    export = next(row for row in PROBES if row.field == "export_power_limit")
    await run._write(export, 600.0)
    assert full_unit.holding[13073] == 600

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == "export_power_limit")
    assert row.restored
    assert full_unit.holding[13073] == 500


async def test_a_dongle_restore_leaves_alone_what_the_run_never_wrote(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A register the run never wrote is not written back through a dongle.

    At gerd on 2026-11-01 the dongle's snapshot held a window the cable had
    already put back: its cache was hours old. Writing every snapshot word
    would have put that stale window in place of the real one, so a register
    this run never wrote is not written at all.
    """
    full_unit.holding[CHARGE_ADDRESS] = 450  # what the dongle last saw
    run = await preflighted(full_unit)
    run.direct = False
    _stale(full_unit, monkeypatch)
    full_unit.holding[CHARGE_ADDRESS] = 500  # set over another path since

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert row.restored
    assert row.attempts == 0
    assert "never written" in (row.detail or "")
    assert full_unit.holding[CHARGE_ADDRESS] == 500


async def test_a_cable_restore_leaves_alone_and_names_what_someone_else_changed(
    full_unit: MockModbusUnit,
) -> None:
    """An automation's change during a run is not undone, and the report says so.

    At peter-sm on 2026-12-21 a run that wrote no charging window put the
    window's end hour back over what most likely was the owner's automation.
    """
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    run.direct = True
    full_unit.holding[CHARGE_ADDRESS] = 40

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert full_unit.holding[CHARGE_ADDRESS] == 40
    assert row.changed_elsewhere
    assert row.restored
    assert (row.original, row.readback, row.attempts) == (5000, 400, 0)
    said = [note for note in run.unestablished if note.startswith(CHARGE_POWER)]
    assert len(said) == 1
    assert "changed from 5000 to 400 during the test" in said[0]
    # A remark on the run, not the reason a check is missing.
    assert ledger.note_checks(said[0]) == ()
    assert run.code != 5
    assert [r.field for r in restores if r.changed_elsewhere] == [CHARGE_POWER]


async def test_a_cable_restore_puts_back_what_the_run_wrote_whoever_changed_it_since(
    full_unit: MockModbusUnit,
) -> None:
    """A field the run wrote goes back, whatever it reads by then."""
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    run.direct = True
    assert await run._write(charge_probe(), 4000.0) is None
    full_unit.holding[CHARGE_ADDRESS] = 40

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert row.restored
    assert not row.changed_elsewhere
    assert full_unit.holding[CHARGE_ADDRESS] == 500


async def test_a_lost_read_is_not_somebody_else_s_change(
    full_unit: MockModbusUnit,
) -> None:
    """A field the run never wrote and cannot read is neither named nor written."""
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    run.direct = True
    full_unit.fail_read(CHARGE_ADDRESS, ModbusConnectionError("Connection lost"))
    written: list[int] = []
    full_unit.on_write(lambda event: written.append(event.address))

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert row.restored
    assert not row.changed_elsewhere
    assert row.readback is None
    assert "could not be read" in (row.detail or "")
    assert CHARGE_ADDRESS not in written


async def test_a_dongle_restore_leaves_alone_what_was_only_sent_its_own_word(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every write refused, and every word the run sent the register's own.

    Omar's SH10T (P041) through a WiNet-S: the charge window's first write is
    the days, 1, which the register already held; 33209 refused it with 0x04,
    then refused the restore's five writes of 1, and the run ended in exit 5
    with a repair that could never clear. Landed or not, a register given
    back its own word is unchanged, so there is nothing to put back.
    """
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    run.direct = False
    _stale(full_unit, monkeypatch)
    full_unit.fail_write(
        CHARGE_ADDRESS, ServerDeviceFailureError(message="exception 0x04")
    )
    assert await run._write(charge_probe(), 5000.0) is not None

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert CHARGE_POWER in (run.snapshot.touched or [])
    assert CHARGE_POWER not in (run.snapshot.moved or [])
    assert row.restored
    assert row.attempts == 0
    assert "only its own word" in (row.detail or "")
    assert run.code != 5


async def test_a_dongle_restore_still_writes_what_was_sent_another_word(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its own word first and another after: moved, and put back as before."""
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    run.direct = False
    _stale(full_unit, monkeypatch)
    await run._write(charge_probe(), 5000.0)
    await run._write(charge_probe(), 4000.0)
    assert full_unit.holding[CHARGE_ADDRESS] == 400

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert CHARGE_POWER in (run.snapshot.moved or [])
    assert row.restored
    assert row.attempts == 1
    assert full_unit.holding[CHARGE_ADDRESS] == 500


async def test_any_write_to_the_export_limit_counts_as_moving_it(
    full_unit: MockModbusUnit,
) -> None:
    """A multiplying firmware stores even 13074's own word ten times over."""
    full_unit.holding[13073] = 500
    run = await preflighted(full_unit)
    export = next(row for row in PROBES if row.field == "export_power_limit")
    await run._write_word(export, 500)
    assert "export_power_limit" in (run.snapshot.moved or [])


async def test_a_field_is_recorded_as_moved_before_its_write_goes_out(
    full_unit: MockModbusUnit,
) -> None:
    """`moved` is flushed before the write, as `touched` is."""
    flushed: list[list[str]] = []

    async def on_snapshot(snapshot: Snapshot) -> None:
        flushed.append(list(snapshot.moved or []))

    seen_at_write: list[bool] = []
    full_unit.on_write(
        lambda event: (
            seen_at_write.append(CHARGE_POWER in flushed[-1])
            if event.address == CHARGE_ADDRESS
            else None
        )
    )
    full_unit.holding[CHARGE_ADDRESS] = 500
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock(), on_snapshot=on_snapshot)
    await run._preflight()

    await run._write(charge_probe(), 4000.0)

    assert seen_at_write == [True]


async def test_a_field_is_recorded_as_touched_before_its_write_goes_out(
    full_unit: MockModbusUnit,
) -> None:
    """The snapshot learns of a write before the write goes out.

    A write that lands and a process that dies before saying so would leave
    a register changed that the snapshot does not know was touched.
    """
    flushed: list[list[str]] = []

    async def on_snapshot(snapshot: Snapshot) -> None:
        flushed.append(list(snapshot.touched or []))

    seen_at_write: list[bool] = []
    full_unit.on_write(
        lambda event: (
            seen_at_write.append(CHARGE_POWER in flushed[-1])
            if event.address == CHARGE_ADDRESS
            else None
        )
    )
    full_unit.holding[CHARGE_ADDRESS] = 500
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock(), on_snapshot=on_snapshot)
    await run._preflight()
    # Preflight writes only own words back, to the controls it found out of
    # bounds: touched, like any write, and never moved.
    assert run.snapshot.moved == []
    run.snapshot.touched = []

    await run._write(charge_probe(), 400.0)

    assert seen_at_write == [True]
    assert run.snapshot.touched == [CHARGE_POWER]


async def test_a_store_that_fails_during_the_restore_does_not_stop_it(
    full_unit: MockModbusUnit,
) -> None:
    """Before the restore a failed save stops the write; in it, it must not.

    A write to 13074 counts as moving it, its own word included, so a restore
    of one that was touched and not moved saves that first. A store failing
    there left every field after it changed.
    """
    failing = [False]

    async def on_snapshot(_snapshot: Snapshot) -> None:
        if failing[0]:
            raise OSError("the store is full")

    full_unit.holding[CHARGE_ADDRESS] = 500
    full_unit.holding[33047] = 500
    full_unit.holding[EXPORT_LIMIT_ADDRESS] = 5000
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock(), on_snapshot=on_snapshot)
    await run._preflight()
    run.direct = True
    # What the run's writes left, so the restore has to write all three.
    run.snapshot.touched = [
        "export_power_limit",
        CHARGE_POWER,
        "battery_max_discharge_power",
    ]
    run.snapshot.moved = []
    full_unit.holding[CHARGE_ADDRESS] = 400
    full_unit.holding[33047] = 400
    full_unit.holding[EXPORT_LIMIT_ADDRESS] = 600
    failing[0] = True

    restores = await run.async_restore()

    # The save was tried and failed: without it this proves nothing.
    assert "export_power_limit" in run.snapshot.moved
    assert full_unit.holding[EXPORT_LIMIT_ADDRESS] == 5000

    assert full_unit.holding[CHARGE_ADDRESS] == 500
    assert full_unit.holding[33047] == 500
    assert all(row.restored for row in restores)
    assert run.last_restores == restores


async def test_a_restore_on_its_own_measures_the_transport_first(
    full_unit: MockModbusUnit,
) -> None:
    """A restore with no preflight behind it asks whether this is a dongle.

    `--restore` and the repair flow have had no preflight, and the default
    for `direct` is a cable. Through a dongle that default would read the
    cache first, which is the defect this guards against.
    """
    full_unit.fail_read(
        6099, IllegalDataAddressError(message="exception 0x02"), register_type="input"
    )
    full_unit.holding[CHARGE_ADDRESS] = 40
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    saved = Snapshot.from_dict(
        {
            "taken_at": 0.0,
            "values": {CHARGE_POWER: 5000.0},
            "raw": {CHARGE_POWER: 500},
            "touched": [],
        }
    )

    restores = await run.async_restore(saved)

    assert run.direct is False
    assert restores[0].attempts == 0
    assert full_unit.holding[CHARGE_ADDRESS] == 40


@pytest.mark.parametrize(
    ("left", "owned"),
    [((50, 500), (600, 1000)), ((600, 1000), (50, 500))],
    ids=["up", "down"],
)
async def test_the_state_of_charge_pair_never_crosses_on_its_way_back(
    full_unit: MockModbusUnit, left: tuple[int, int], owned: tuple[int, int]
) -> None:
    """Both limits moved past each other: the wrong one first is refused.

    The inverter takes no minimum above its maximum, so the order the pair goes
    back in decides whether it goes back at all.
    """
    low, high = (
        next(row.spec_register - 1 for row in PROBES if row.field == name)
        for name in ("battery_min_soc", "battery_max_soc")
    )
    full_unit.holding.update({low: owned[0], high: owned[1]})
    run = await preflighted(full_unit)
    await run._touch("battery_min_soc")
    await run._touch("battery_max_soc")
    full_unit.holding.update({low: left[0], high: left[1]})
    await run._refresh("fast_holding")
    plain = full_unit.write_register
    refused: list[int] = []

    async def write_register(address: int, value: int) -> None:
        held = {**full_unit.holding, address: value}
        if held[low] >= held[high]:
            refused.append(address)
            raise ServerDeviceFailureError(message="exception 0x04")
        await plain(address, value)

    full_unit.write_register = write_register  # type: ignore[method-assign]

    restores = await run.async_restore()

    assert all(row.restored for row in restores)
    assert (full_unit.holding[low], full_unit.holding[high]) == owned
    assert refused == []


@pytest.mark.parametrize("missing", ["touched", "moved"])
async def test_a_dongle_puts_back_everything_an_old_snapshot_names(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    """A snapshot saved before the change log was kept cannot leave a field out."""
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    run.direct = False
    run.snapshot.touched = [CHARGE_POWER]
    run.snapshot.moved = []
    setattr(run.snapshot, missing, None)
    if missing == "touched":
        run.snapshot.moved = None
    full_unit.holding[CHARGE_ADDRESS] = 40

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert row.restored
    assert row.attempts == 1
    assert full_unit.holding[CHARGE_ADDRESS] == 500


@pytest.mark.parametrize("touched", [["renamed_since"], None])
async def test_a_field_this_version_does_not_know_is_not_restored(
    full_unit: MockModbusUnit, touched: list[str] | None
) -> None:
    """A leftover saved before a field was renamed must not read as put back."""
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    run.snapshot.values["renamed_since"] = 7
    run.snapshot.touched = touched
    run.snapshot.moved = None

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == "renamed_since")
    assert not row.restored
    assert row.original == 7
    assert "unknown to this version" in (row.detail or "")
    assert run.code == 5
    # The fields it does know still go back.
    assert next(r for r in restores if r.field == CHARGE_POWER).restored


async def test_an_unknown_field_the_run_never_wrote_is_only_named(
    full_unit: MockModbusUnit,
) -> None:
    run = await preflighted(full_unit)
    run.snapshot.values["renamed_since"] = 7
    run.snapshot.touched = [CHARGE_POWER]

    restores = await run.async_restore()

    assert all(row.field != "renamed_since" for row in restores)
    assert all(row.restored for row in restores)
    assert any("renamed_since" in note for note in run.unestablished)


async def test_a_dongle_s_cache_does_not_keep_forced_startup_on(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """13017 holds 0 from the factory and goes back as off, never read as back.

    The dongle still answers the 0 it held before the run wrote 0xAA; taken for
    the register, it left the forced startup on.
    """
    where = field_address(FORCED_STARTUP.field).address
    full_unit.holding[where] = 0
    run = await preflighted(full_unit)
    run.direct = False
    run.snapshot.values[FORCED_STARTUP.field] = 0
    run.snapshot.raw[FORCED_STARTUP.field] = 0
    _stale(full_unit, monkeypatch)
    await run._write_word(FORCED_STARTUP, FORCED_STARTUP_ON)
    assert full_unit.holding[where] == FORCED_STARTUP_ON

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == FORCED_STARTUP.field)
    assert row.restored
    assert full_unit.holding[where] == FORCED_STARTUP_OFF


async def test_an_export_limit_saved_without_its_factor_gets_its_word_back(
    one_to_one: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Through a dongle, where the firmware stores the word it is handed.

    Scaled, 5000 W would go out as 500 and cap the house at a tenth, unseen.
    """
    one_to_one.holding[EXPORT_LIMIT_ADDRESS] = 5000
    run = await preflighted(one_to_one)
    run.direct = False
    run.export_write_scale = None
    run.snapshot.touched = run.snapshot.moved = None
    _stale(one_to_one, monkeypatch)
    one_to_one.holding[EXPORT_LIMIT_ADDRESS] = 600

    await run.async_restore()

    assert one_to_one.holding[EXPORT_LIMIT_ADDRESS] == 5000


@pytest.mark.parametrize(("lost", "restored"), [(False, True), (True, False)])
async def test_a_snapshot_without_words_is_checked_by_its_value(
    full_unit: MockModbusUnit, lost: bool, restored: bool
) -> None:
    """Only a read that answered says the value is back, and a wrong one does not."""
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    run.snapshot.raw.clear()
    run.snapshot.values = {CHARGE_POWER: 5000.0}
    await run._touch(CHARGE_POWER)
    full_unit.holding[CHARGE_ADDRESS] = 40
    if lost:
        # Taken and not stored: the register keeps the test's value.
        async def write_register(address: int, value: int) -> None:
            return None

        full_unit.write_register = write_register  # type: ignore[method-assign]

    restores = await run.async_restore()

    assert [row.restored for row in restores] == [restored]
    assert full_unit.holding[CHARGE_ADDRESS] == (40 if lost else 500)
    assert (run.code == 5) is lost


def test_a_snapshot_keeps_what_was_touched_and_an_old_one_means_everything() -> None:
    """`None` is a snapshot saved before `touched` was kept: put everything back."""
    snapshot = Snapshot(taken_at=1.0, touched=[CHARGE_POWER])
    assert Snapshot.from_dict(snapshot.to_dict()).touched == [CHARGE_POWER]
    assert Snapshot.from_dict({"taken_at": 1.0}).touched is None


def test_a_narrowed_snapshot_holds_only_what_may_still_be_changed() -> None:
    """The repair's change log: a field never sent another word is not in it."""
    snapshot = Snapshot(
        taken_at=1.0,
        values={CHARGE_POWER: 5000.0, "backup_mode_raw": 85},
        raw={CHARGE_POWER: 500, "backup_mode_raw": 85},
        touched=[CHARGE_POWER, "backup_mode_raw"],
        moved=[CHARGE_POWER],
    )
    narrowed = snapshot.narrowed()
    assert list(narrowed.values) == [CHARGE_POWER]
    assert list(narrowed.raw) == [CHARGE_POWER]
    assert narrowed.touched == [CHARGE_POWER]
    # The original is untouched, and an old snapshot is returned whole.
    assert "backup_mode_raw" in snapshot.values
    snapshot.moved = None
    assert set(snapshot.narrowed().values) == {CHARGE_POWER, "backup_mode_raw"}


def test_a_snapshot_keeps_what_was_moved_and_an_old_one_means_every_touched() -> None:
    """`None` is a snapshot saved before `moved` was kept: every touched field moved."""
    snapshot = Snapshot(taken_at=1.0, touched=[CHARGE_POWER], moved=[CHARGE_POWER])
    assert Snapshot.from_dict(snapshot.to_dict()).moved == [CHARGE_POWER]
    assert Snapshot.from_dict({"taken_at": 1.0, "touched": []}).moved is None


async def test_a_cancelled_run_still_puts_everything_back(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Home Assistant cancels a background task on unload and on shutdown.

    A restore interrupted halfway is the one outcome this module exists to
    prevent, so the cancellation has to pass through the restore rather than
    around it.
    """
    full_unit.holding[CHARGE_ADDRESS] = 500
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    run = CapabilityTest(inverter, clock=FakeClock())

    async def cancel_midway() -> list[Any]:
        # Cancelled with a setting changed: otherwise the registers compare
        # equal with or without a restore.
        await run._write(charge_probe(), 400.0)
        assert full_unit.holding[CHARGE_ADDRESS] == 40
        raise asyncio.CancelledError

    monkeypatch.setattr(run, "_readback", cancel_midway)

    with pytest.raises(asyncio.CancelledError):
        await run.async_run()

    assert same(full_unit.holding, before)
    assert run.last_restores
    row = next(row for row in run.last_restores if row.field == CHARGE_POWER)
    assert row.restored
    assert row.attempts >= 1


async def test_the_restore_outlasts_any_number_of_cancellations(
    full_unit: MockModbusUnit,
) -> None:
    """Unload, shutdown, a repeated stop: none of them may cut a restore short.

    A shield that absorbed three gave way on the fourth.
    """
    from sungrow_modbus.shield import shielded

    finished = asyncio.Event()
    release = asyncio.Event()

    async def restore() -> str:
        await release.wait()
        finished.set()
        return "back"

    outer = asyncio.ensure_future(shielded(restore(), "test"))
    for _ in range(10):
        await asyncio.sleep(0)
        outer.cancel()
        await asyncio.sleep(0)
        assert not outer.done()
    release.set()
    with pytest.raises(asyncio.CancelledError):
        await outer
    assert finished.is_set()


async def test_a_write_the_store_stopped_marks_nothing_as_changed(
    full_unit: MockModbusUnit,
) -> None:
    """The write never goes out, so the restore owes that field nothing."""
    failing = [False]

    async def on_snapshot(_snapshot: Snapshot) -> None:
        if failing[0]:
            raise OSError("the store is full")

    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock(), on_snapshot=on_snapshot)
    await run._preflight()
    assert run.snapshot.touched is not None
    assert run.snapshot.moved is not None
    before = (list(run.snapshot.touched), list(run.snapshot.moved))
    failing[0] = True

    with pytest.raises(OSError, match="store is full"):
        await run._touch("a_field", 1)

    assert (run.snapshot.touched, run.snapshot.moved) == before
