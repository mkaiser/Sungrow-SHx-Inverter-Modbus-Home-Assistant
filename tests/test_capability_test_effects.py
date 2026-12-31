"""The charge ceiling and the export the capability test makes for itself."""

from __future__ import annotations

import itertools
from typing import Any

from modbus_connection import ModbusConnectionError, ServerDeviceFailureError
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import (
    CONFIRMED,
    DROPPED,
    EFFECT_FLOOR_W,
    EXPORT_MODE,
    FORCE_DISCHARGE,
    FORCED_EFFECT_W,
    INCONCLUSIVE,
    MIN_EXPORT_W,
    MODE_ON,
    NO_EFFECT,
    REFUSED,
    CapabilityTest,
    Options,
    Sample,
)
from sungrow_modbus.capability_test.coverage import (
    EXPORT_DISCHARGE,
    EXPORT_PV,
    NO_DISCHARGE_CHECK,
    NO_PV_CHECK,
)
from sungrow_modbus.capability_test.probes import FORCE_STOP
from sungrow_modbus.capability_test.thresholds import CEILING_RECOVERY

from .capability_run_helpers import (
    CHARGE_ADDRESS,
    CHARGE_POWER,
    EXPORT_LIMIT_ADDRESS,
    EXPORT_MODE_ADDRESS,
    charge_probe,
    runner,
    same,
    scripted,
)
from .conftest import FakeClock

# -- the charge ceiling, which stops a charge rather than commanding one -----


async def test_lowering_the_ceiling_under_a_charging_battery_stops_it(
    full_unit: MockModbusUnit,
) -> None:
    """The only safe behavioural test of a state-of-charge limit.

    Safe because of its direction: it stops a charge. The mirror-image test on
    `battery_min_soc` would raise the floor above where the battery sits, which
    on a hybrid permitted to charge from the grid is an instruction to buy
    electricity -- so the guards refuse it and it is deliberately not written.
    """
    full_unit.input[13022] = 800  # 80.0 %, with room above the register's 50 % floor
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    await run._preflight()
    scripted(run, [-2000.0] * 11, [0.0] * 10, [-2000.0] * 10)

    results = await run._soc_ceiling_effect()

    assert [row.verdict for row in results] == [CONFIRMED]
    assert results[0].commanded == pytest.approx(78.0)
    # Once reported as "62.4 W", in a table otherwise full of real watts.
    assert results[0].commanded_unit == "%"


async def _ceiling_run(unit: MockModbusUnit, *windows: list[float]) -> tuple:
    """Run the ceiling check over scripted samples; its result and how long it took."""
    unit.input[13022] = 800
    await SungrowInverter(unit).async_update()
    run = runner(unit)
    await run._preflight()
    scripted(run, *windows)
    started = run.clock.monotonic()
    [result] = await run._soc_ceiling_effect()
    return run, result, run.clock.monotonic() - started


async def test_a_charge_that_comes_back_a_minute_later_is_waited_for(
    full_unit: MockModbusUnit,
) -> None:
    """An MG6RL's 514 W stopped, and came back after the window after (#786)."""
    _run, result, _took = await _ceiling_run(
        full_unit, [-514.0] * 11, [0.0] * 10, [0.0] * 30, [-514.0] * 11
    )
    assert result.verdict == CONFIRMED
    assert result.after == 514.0


async def test_a_charge_that_never_comes_back_is_not_a_stop(
    full_unit: MockModbusUnit,
) -> None:
    """The wait ends, and the ceiling was put back before it began."""
    run, result, took = await _ceiling_run(full_unit, [-514.0] * 11, [0.0] * 200)
    assert result.verdict == INCONCLUSIVE
    assert CEILING_RECOVERY < took < CEILING_RECOVERY + 90
    assert full_unit.holding[13057] == run.snapshot.raw["battery_max_soc"]


async def test_nothing_is_waited_for_where_the_charge_carried_on(
    full_unit: MockModbusUnit,
) -> None:
    _run, result, took = await _ceiling_run(full_unit, [-2000.0] * 40)
    assert result.verdict == NO_EFFECT
    assert took < CEILING_RECOVERY


async def test_a_battery_that_is_not_charging_has_nothing_to_stop(
    full_unit: MockModbusUnit,
) -> None:
    """Self-skips and says so, rather than reporting a confident nothing."""
    full_unit.input[13022] = 800
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    await run._preflight()
    scripted(run, [0.0] * 40)

    assert await run._soc_ceiling_effect() == []
    assert any("was not charging" in note for note in run.unestablished)


async def test_the_ceiling_check_refuses_a_battery_too_low_to_test(
    full_unit: MockModbusUnit,
) -> None:
    """`battery_max_soc` cannot go below 50 %, so there has to be room.

    Without this the target would be clamped up to the bound and the check
    would set the ceiling *above* the state of charge -- measuring nothing
    while looking like it measured something.
    """
    full_unit.input[13022] = 520  # 52.0 %
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    await run._preflight()

    assert await run._soc_ceiling_effect() == []
    assert any("too low" in note for note in run.unestablished)


async def test_a_charge_that_carries_on_is_reported_as_no_effect(
    full_unit: MockModbusUnit,
) -> None:
    """The finding this check exists to be able to make."""
    full_unit.input[13022] = 800
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    await run._preflight()
    scripted(run, [-2000.0] * 11, [-2000.0] * 10, [-2000.0] * 10)

    results = await run._soc_ceiling_effect()

    assert results[0].verdict == NO_EFFECT
    assert "carried on" in results[0].detail
    assert run.code == 3


async def test_a_refused_write_records_which_exception_came_back(
    full_unit: MockModbusUnit,
) -> None:
    """A refusal is not a finding until you know which exception it was.

    A `battery_min_soc` write was refused on 2026-09-15 and accepted on
    2026-09-19, and the first reading had been written up as a firmware limit.
    It could not be checked afterwards because the run recorded only that the
    write was refused -- not whether the device had said *out of range*, which
    is a fact about the register, or *busy*, which on a link the YAML package
    was also polling is a fact about the afternoon.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    full_unit.fail_write(
        CHARGE_ADDRESS, ServerDeviceFailureError(message="exception 0x04: out of range")
    )

    result = await run._probe_once(charge_probe(), 700.0, (10.0, 10000.0))

    assert result.verdict == REFUSED
    assert "0x04" in result.detail
    assert "out of range" in run.refusals[CHARGE_POWER]


async def test_a_write_that_loses_the_link_is_not_a_refusal(
    full_unit: MockModbusUnit,
) -> None:
    """A lost connection is not the device's answer, and must not rank as one.

    At mkaiser's SH10RT on 2026-11-08 the writes of 13073 and 33213 lost the
    connection, and the discharge window check reported "refused with an
    exception"; a refusal is folded as established, a drop is not.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    full_unit.fail_write(
        CHARGE_ADDRESS,
        ModbusConnectionError("Connection lost before response was received"),
    )

    result = await run._probe_once(charge_probe(), 700.0, (10.0, 10000.0))

    assert result.verdict == DROPPED
    assert "Connection lost" in run.refusals[CHARGE_POWER]


async def test_a_refused_behavioural_write_is_an_answer_only_over_a_cable(
    full_unit: MockModbusUnit,
) -> None:
    """0x04 over a confirmed cable settles the check; through a dongle it does not.

    A busy WiNet-S answers 0x04 to writes it would take, so there the check
    stays "could not tell" and auto repeat's three tries end the wait.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    full_unit.fail_write(
        CHARGE_ADDRESS, ServerDeviceFailureError(message="exception 0x04: out of range")
    )
    probe = charge_probe()
    verdicts = {}
    for direct in (True, False, None):
        run = runner(full_unit)
        run.direct = direct
        scripted(run, [3000.0] * 12)

        async def apply(run: CapabilityTest = run) -> str | None:
            return await run._write(probe, 700.0)

        async def undo() -> None:
            return None

        result = await run._bracket(
            "capped",
            run._charging,
            "battery charge power",
            700.0,
            apply,
            undo,
            setpoint=False,
        )
        verdicts[direct] = result.verdict

    assert verdicts == {True: REFUSED, False: INCONCLUSIVE, None: INCONCLUSIVE}


async def test_a_refused_behavioural_write_names_the_exception_too(
    full_unit: MockModbusUnit,
) -> None:
    """The same gap as the readback path had, one path over.

    The export limit's first refusal on hardware came back as "the write
    refused with an exception", which settles nothing: 0x04 would say the value
    is out of range and 0x06 would say the inverter is busy, and only the first
    is a fact about the register. Fixing the readback path and not this one
    left exactly the question the fix existed to answer.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    scripted(run, [3000.0] * 12)
    full_unit.fail_write(
        CHARGE_ADDRESS, ServerDeviceFailureError(message="exception 0x04: out of range")
    )
    probe = charge_probe()

    async def apply() -> str | None:
        return await run._write(probe, 700.0)

    async def undo() -> None:
        return None

    result = await run._bracket(
        "capped",
        run._charging,
        "battery charge power",
        700.0,
        apply,
        undo,
        setpoint=False,
    )

    assert "0x04" in result.detail
    assert "out of range" in result.detail


async def test_the_reported_exception_is_the_one_from_the_failed_write(
    full_unit: MockModbusUnit,
) -> None:
    """Not the one from putting the old value back afterwards.

    `undo` writes too, and on a register that refuses writes it fails as
    readily as `apply` does. Reading the refusal after calling it reported the
    restore's exception while claiming to describe the attempt -- measured on
    hardware, where the export limit's refusal came back naming the *original*
    value rather than the cap under test.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    scripted(run, [3000.0] * 12)
    probe = charge_probe()

    async def apply() -> str | None:
        full_unit.fail_write(
            CHARGE_ADDRESS,
            ServerDeviceFailureError(message="0x04 while setting the cap"),
        )
        return await run._write(probe, 700.0)

    async def undo() -> None:
        full_unit.fail_write(
            CHARGE_ADDRESS,
            ServerDeviceFailureError(message="0x04 while putting it back"),
        )
        await run._write(probe, 5000.0)

    result = await run._bracket(
        "capped",
        run._charging,
        "battery charge power",
        700.0,
        apply,
        undo,
        setpoint=False,
    )

    assert "setting the cap" in result.detail
    assert "putting it back" not in result.detail


async def test_restart_only_writes_no_control(full_unit: MockModbusUnit) -> None:
    """Timing a reboot does not need nine register writes first.

    A house lending its inverter for the one measurement this project still
    lacks should not have to accept the other twenty as the price -- and doing
    fewer writes before deliberately stopping somebody's inverter is the safer
    order regardless.
    """

    def obey(event: Any) -> None:
        if event.address == 12999:
            full_unit.input[12999] = 0x0008 if event.values[0] == 0xCE else 0x0000

    full_unit.on_write(obey)
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, restart_only=True),
        clock=FakeClock(),
    )

    outcome = await run.async_run()

    assert outcome.probes == ()
    assert outcome.effects == ()
    assert outcome.restart is not None
    assert outcome.restart.running_after is not None
    # Every control untouched; only the start/stop register was written.
    assert same(
        {a: v for a, v in full_unit.holding.items() if a != 12999},
        {a: v for a, v in before.items() if a != 12999},
    )
    assert any("only the restart" in note for note in outcome.unestablished)


async def test_a_slowly_booting_inverter_is_waited_for_not_shouted_at(
    full_unit: MockModbusUnit,
) -> None:
    """`Starting` is progress, and the first version could not see it.

    0x0020 contains neither "stop" nor "running", so it fell between both sets:
    the wait could not tell a booting inverter from a silent one. Measured on
    the reference SH10RT, which sat in it for minutes while the procedure
    re-sent the start command ten times, gave up inside 180 seconds, and told
    its owner to start the inverter by hand. It was already starting.
    """
    sends: list[int] = []

    def obey(event: Any) -> None:
        if event.address == 12999:
            sends.append(event.values[0])

    full_unit.on_write(obey)
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)

    # Starting for a long time -- far longer than the old per-attempt
    # allowance -- and then running, the way the reference inverter behaved.
    polls = iter([0x0020] * 90 + [0x0040])

    async def booting() -> int:
        return next(polls, 0x0040)

    run._running_word = booting  # type: ignore[method-assign]

    assert await run.async_ensure_running() is True

    # One start command, not ten: `Starting` must never provoke another.
    assert sends.count(0xCF) == 1


async def test_a_long_boot_shows_a_heartbeat(full_unit: MockModbusUnit) -> None:
    """Minutes of `Starting` print nothing else, so the run says it is alive.

    One `on_wait` per `WAIT_TICK`: 90 polls two seconds apart is 180 s of
    booting, eighteen ticks -- not one per poll, and not none.
    """
    from sungrow_modbus.capability_test import RESTART_POLL, WAIT_TICK

    ticks: list[float] = []
    clock = FakeClock()
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=clock, on_wait=lambda: ticks.append(clock.now))
    polls = iter([0x0020] * 90 + [0x0040])

    async def booting() -> int:
        return next(polls, 0x0040)

    run._running_word = booting  # type: ignore[method-assign]

    assert await run.async_ensure_running() is True
    assert len(ticks) == int(90 * RESTART_POLL / WAIT_TICK)
    assert all(b - a >= WAIT_TICK for a, b in itertools.pairwise(ticks))


def test_the_restart_waits_are_at_least_five_minutes() -> None:
    """No restart wait expires on a healthy inverter.

    A stop is seen in about 2 s and generation within 20, but a link that
    drops while the inverter switches costs 10 s per request, and a wait that
    expires on a healthy inverter reports a fault that is not there.
    """
    from sungrow_modbus.capability_test import (
        RESTART_GENERATING_DEADLINE,
        RESTART_RUNNING_DEADLINE,
        RESTART_STOP_DEADLINE,
    )

    assert (
        min(
            RESTART_STOP_DEADLINE, RESTART_RUNNING_DEADLINE, RESTART_GENERATING_DEADLINE
        )
        >= 300
    )


def test_the_running_deadline_outlasts_a_measured_boot() -> None:
    """The slowest measured restart, with room: 530 s, in the dark.

    180 seconds was the guess that broke, against four minutes measured in
    daylight; in the dark two inverters took over six, a third nearly nine. The
    cost of waiting too long is a slow diagnostic. The cost of waiting too
    little is telling somebody their inverter is dead while it boots.
    """
    from sungrow_modbus.capability_test import RESTART_RUNNING_DEADLINE

    slowest_measured = 530
    assert 1.5 * slowest_measured <= RESTART_RUNNING_DEADLINE


def test_starting_is_neither_running_nor_stopped() -> None:
    """The gap the state fell into, named so it cannot reopen."""
    from sungrow_modbus.capability_test import (
        RUNNING_STATES_STOPPED,
        is_running,
        is_starting,
    )

    assert is_starting(0x0020)
    assert not is_running(0x0020)
    assert 0x0020 not in RUNNING_STATES_STOPPED
    # And the two real states stay unambiguous.
    assert is_running(0x0040) and not is_starting(0x0040)
    assert not is_running(0x0008) and not is_starting(0x0008)


# -- making the house export, rather than waiting for it --------------------


async def test_a_house_that_is_not_exporting_is_made_to(
    full_unit: MockModbusUnit,
) -> None:
    """The lever that turns a lucky-afternoon check into one that runs.

    A battery soaks up the surplus while the sun is up and there is none after
    dark, so most houses never export on their own -- which left a register
    carrying a real factor-10 error measurable only when the weather obliged.
    Discharging more than the house is using sends the difference to the grid
    by definition.
    """
    full_unit.input[13022] = 800  # 80 %, well clear of the floor
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    await run._preflight()
    sample = Sample(at=0.0, pv=0.0, battery=0.0, export=0.0, load=400.0, soc=80.0)

    commanded = await run._force_export(sample)

    assert commanded is not None
    # House load plus enough to clear the threshold a cap must bind against.
    assert commanded > 400 + MIN_EXPORT_W
    assert run.snapshot.values["battery_forced_charge_discharge_cmd_raw"] is not None


@pytest.mark.parametrize("exporting", [7400.0, 0.0])
async def test_an_export_cap_the_inverter_will_not_set_low_enough_is_not_tried(
    full_unit: MockModbusUnit, exporting: float
) -> None:
    """Measured on fwitten's master: 13074's minimum is 11880 W.

    It exported 7.4 kW, so the clamped cap sat above the export, and a minute
    went on a check that could only report "nothing measurable". Now said
    before anything is written -- and before a battery is discharged to make
    an export the cap would still sit above.
    """
    from sungrow_modbus.capability_test import MODE_ON

    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit, enable_export_limit=True)
    await run._preflight()
    run.export_write_scale = 10  # what the readback leaves on this firmware
    assert any(row.field == "export_power_limit" for row in run.plan)
    run.snapshot.bounds["export_power_limit"] = (11880.0, 24990.0)
    run.snapshot.values[EXPORT_MODE.field] = MODE_ON

    async def sample() -> Sample:
        return Sample(0.0, 9000.0, 0.0, exporting, 1600.0, 80.0)

    async def no_discharge(_sample: Sample) -> float | None:
        raise AssertionError("discharged for a cap that cannot bind")

    writes: list[int] = []
    full_unit.on_write(lambda event: writes.append(event.address))
    run._sample = sample  # type: ignore[method-assign]
    run._force_export = no_discharge  # type: ignore[method-assign]

    assert await run._export_effect() == []
    assert not writes
    assert any(
        note.startswith("no export limit check") and "11880 W" in note
        for note in run.unestablished
    )


async def test_it_refuses_to_spend_a_battery_that_has_nothing_to_spend(
    full_unit: MockModbusUnit,
) -> None:
    """Discharging somebody's battery to make a test condition has a cost.

    Small, but not nothing -- so it is only reached when the house is not
    exporting anyway, and never below the floor its owner set.
    """
    full_unit.input[13022] = 120  # 12.0 % state of charge
    full_unit.holding[13058] = 100  # battery_min_soc = 10.0 %, the owner's floor
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    await run._preflight()
    sample = Sample(at=0.0, pv=0.0, battery=0.0, export=0.0, load=400.0, soc=12.0)

    assert await run._force_export(sample) is None
    assert any("nothing to spend" in note for note in run.unestablished)


async def test_it_refuses_a_discharge_the_battery_cannot_deliver(
    full_unit: MockModbusUnit,
) -> None:
    """A house using more than the pack is rated for cannot be made to export.

    The refusal is stated as the arithmetic rather than as "too big", because
    the interesting case is the near miss: a pack that could cover the house but
    not the house *plus* enough export for a cap to bind against. The note names
    all three figures so a reader can see which one was short.
    """
    full_unit.input[13022] = 800
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    await run._preflight()
    huge = Sample(at=0.0, pv=0.0, battery=0.0, export=0.0, load=99_000.0, soc=80.0)

    assert await run._force_export(huge) is None
    assert any("where a cap needs" in note for note in run.unestablished)


async def test_a_clamped_discharge_is_a_yes_and_a_decade_is_still_a_no(
    full_unit: MockModbusUnit,
) -> None:
    """The pack saying "not quite that much" must not abandon the check.

    Measured at bar12: 3158 W asked, 3150 W accepted, and the whole export
    limit check was dropped over 8 W. The ceiling is read once at preflight and
    the pack's real limit drifts under it -- the same house read 10000 W in the
    afternoon and 3200 W at 99.8 % that night -- so a clamp is the normal case
    near a full battery, not an anomaly.

    The second half is the part that matters: the tolerance must not be able to
    swallow the error the whole procedure exists to find. A decade short is
    about 90 % short, and is refused.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    await run._preflight()
    address = 13051  # register 13052

    def clamp_to(word: int) -> None:
        def hook(event: Any) -> None:
            if event.address == address:
                full_unit.holding[address] = word

        full_unit.on_write(hook)

    # A pack that gives 3150 of the 3158 asked for.
    clamp_to(3150)
    assert await run._forced(FORCE_DISCHARGE, 3158.0, allow_clamp=True) is None
    assert run.accepted_forced_w == 3150.0
    assert any("clamped" in note for note in run.unestablished)

    # A decade short is not a clamp, and is refused even when clamps are allowed.
    clamp_to(316)
    assert await run._forced(FORCE_DISCHARGE, 3158.0, allow_clamp=True) is not None


async def _exporting_by_discharge(full_unit: MockModbusUnit) -> CapabilityTest:
    """Return a run in a house that exports only while its battery is forced to."""
    ems, command, power = 13049, 13050, 13051
    full_unit.input[13022] = 800
    full_unit.holding[EXPORT_MODE_ADDRESS] = MODE_ON
    full_unit.holding[EXPORT_LIMIT_ADDRESS] = 10000
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit, enable_export_limit=True)
    await run._preflight()
    run.export_write_scale = 10  # what the readback leaves on this firmware
    held = {at: full_unit.holding.get(at, 0) for at in (ems, command, power)}
    run.held = held  # type: ignore[attr-defined]

    async def sample() -> Sample:
        forced = full_unit.holding.get(command) == FORCE_DISCHARGE
        export = float(full_unit.holding[power]) - 400.0 if forced else 0.0
        if forced:
            export = min(export, full_unit.holding[EXPORT_LIMIT_ADDRESS] * 1.0)
        return Sample(run.clock.monotonic(), 0.0, export, export, 400.0, 80.0)

    run._sample = sample  # type: ignore[method-assign]
    return run


async def test_an_export_made_by_discharging_is_capped_and_released(
    full_unit: MockModbusUnit,
) -> None:
    """The whole check on a house that exports nothing by itself."""
    run = await _exporting_by_discharge(full_unit)

    (result,) = await run._export_effect()

    assert result.verdict == CONFIRMED
    assert "export was made by discharging" in result.detail
    assert {at: full_unit.holding[at] for at in run.held if at != 13050} == {
        at: word for at, word in run.held.items() if at != 13050
    }
    assert full_unit.holding[13050] == FORCE_STOP


async def _exporting_from_pv(
    full_unit: MockModbusUnit, export: float, battery: float = 0.0, **options: Any
) -> CapabilityTest:
    """Return a run in a house that exports `export` W, `battery` W of it stored."""
    full_unit.input[13022] = 800
    full_unit.holding[EXPORT_MODE_ADDRESS] = MODE_ON
    full_unit.holding[EXPORT_LIMIT_ADDRESS] = 10000
    await SungrowInverter(full_unit).async_update()
    run = runner(full_unit, enable_export_limit=True, **options)
    await run._preflight()
    run.export_write_scale = 10  # what the readback leaves on this firmware

    async def sample() -> Sample:
        held = min(export, full_unit.holding[EXPORT_LIMIT_ADDRESS] * 1.0)
        return Sample(run.clock.monotonic(), 6000.0, battery, held, 400.0, 80.0)

    run._sample = sample  # type: ignore[method-assign]
    return run


async def test_pv_export_and_a_discharge_are_two_checks(
    full_unit: MockModbusUnit,
) -> None:
    """One run answers one of them, and says what the other waits for."""
    run = await _exporting_from_pv(full_unit, 5000.0)

    (result,) = await run._export_effect()

    assert (result.check, result.verdict) == (EXPORT_PV, CONFIRMED)
    assert "discharging" not in str(result.detail)
    assert full_unit.holding.get(13050) != FORCE_DISCHARGE
    assert any(note.startswith(NO_DISCHARGE_CHECK) for note in run.unestablished)

    run = await _exporting_by_discharge(full_unit)
    (result,) = await run._export_effect()

    assert (result.check, result.verdict) == (EXPORT_DISCHARGE, CONFIRMED)
    assert any(note.startswith(NO_PV_CHECK) for note in run.unestablished)


async def test_an_export_the_battery_gives_is_not_pv_export(
    full_unit: MockModbusUnit,
) -> None:
    run = await _exporting_from_pv(full_unit, 5000.0, battery=4500.0)

    (result,) = await run._export_effect()

    assert result.check == EXPORT_DISCHARGE


async def test_a_settled_discharge_check_discharges_nothing(
    full_unit: MockModbusUnit,
) -> None:
    """What is left is the one on PV, and it waits for a sunny hour."""
    run = await _exporting_from_pv(full_unit, 300.0, skip=frozenset({EXPORT_DISCHARGE}))
    writes: list[int] = []
    full_unit.on_write(lambda event: writes.append(event.address))

    assert await run._export_effect() == []
    assert not writes
    assert [n for n in run.unestablished if n.startswith(NO_PV_CHECK)]


async def test_the_discharge_is_released_even_when_the_check_fails(
    full_unit: MockModbusUnit,
) -> None:
    """A forced discharge left running would be the worst thing here.

    It is held across all three windows on purpose: released between them,
    the "after" reading would measure the discharge stopping rather than the
    limit lifting.
    """
    run = await _exporting_by_discharge(full_unit)
    seen: list[int] = []

    async def fails(*_args: Any, **_kwargs: Any) -> Any:
        seen.append(full_unit.holding[13050])
        raise RuntimeError("the windows failed")

    run._bracket = fails  # type: ignore[method-assign]

    with pytest.raises(RuntimeError, match="the windows failed"):
        await run._export_effect()

    assert seen == [FORCE_DISCHARGE]
    assert full_unit.holding[13050] == FORCE_STOP
    assert full_unit.holding[13049] == run.held[13049]


@pytest.mark.parametrize("exporting", [2000.0, 2500.0, 5000.0, 8000.0, 11000.0])
def test_the_cap_is_stated_rather_than_derived(exporting: float) -> None:
    """The cap is `FORCED_EFFECT_W`, whatever the house is doing.

    It was a tenth of the room, which made this check an independent second
    detector of the decade error: a device applying ten times the value still
    curtailed, and the `during` window caught it. That reason has expired --
    the limit is written at the factor measured on the device now
    (`export_scale`), confirmed on three houses -- and keeping it would curtail
    every honest house tenfold to catch something leg B already guards at
    commit time.
    """
    from sungrow_modbus.capability_test import export_cap

    cap = export_cap()

    assert cap == FORCED_EFFECT_W
    # It still has to bind, or the window measures nothing.
    assert cap < exporting
    assert cap + EFFECT_FLOOR_W <= exporting


def test_what_the_stated_cap_gives_up_is_named_precisely() -> None:
    """The one case leg C stops catching on 13074, stated so it stays a decision.

    Not "a device that decuples" -- that is the expected device and the library
    compensates for it. Nor a device that does *not* decuple: it gets 125 W
    where 1250 was asked, which binds harder and still reads as a decade.

    The lost case is a build whose compensation is broken or removed, against a
    firmware that decuples anyway. The cap then lands at 12500 W, binds on
    nothing, and reads `NO_EFFECT` -- the same answer an ignored write gives.
    Leg B sees it from the raw word and `tests/test_write_safety.py` fails on it at
    commit time, which is why this is affordable.
    """
    from sungrow_modbus.capability_test import export_cap

    exporting = 6000.0
    cap = export_cap()

    # Compensation working, firmware decuples: lands on the asked-for figure.
    assert cap == FORCED_EFFECT_W
    assert cap < exporting, "binds, so the window measures something"

    # Compensation working, firmware does NOT decuple: a tenth, binds harder,
    # and a tenth of the commanded figure is what `classify_ratio` calls a decade.
    assert cap / 10 < cap

    # Compensation broken, firmware decuples: this is the case given up.
    assert cap * 10 > exporting, "no longer binds, hence NO_EFFECT not EFFECT_SCALED"


def test_the_threshold_leaves_room_for_the_cap_to_bind() -> None:
    """The floor is what the cap needs under it, not what a decade needed."""
    from sungrow_modbus.capability_test import MIN_EXPORT_W, export_cap

    assert MIN_EXPORT_W > FORCED_EFFECT_W + EFFECT_FLOOR_W
    # At exactly the threshold the cap still bites by more than the floor.
    cap = export_cap()
    assert cap + EFFECT_FLOOR_W <= MIN_EXPORT_W
