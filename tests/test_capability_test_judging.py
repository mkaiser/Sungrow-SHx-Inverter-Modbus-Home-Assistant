"""Whether the capability test detects what it is there to detect.

The engine against a stub that lies in a chosen way, and leg C's windows over a
sky that will not sit still.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import (
    CLAMPED,
    CONFIRMED,
    DEVICE,
    EFFECT_SCALED,
    INCONCLUSIVE,
    LIBRARY,
    MATCH,
    NO_EFFECT,
    SCALED,
    CapabilityTest,
)
from sungrow_modbus.capability_test.probes import FORCED_CMD, Probe
from sungrow_modbus.capability_test.records import EffectResult
from sungrow_modbus.capability_test.verdicts import STALE_READBACK, UNCHANGED, UNCURABLE

from .capability_run_helpers import (
    CHARGE_ADDRESS,
    CHARGE_POWER,
    charge_probe,
    runner,
    scripted,
)


async def test_a_device_that_stores_ten_times_is_caught_and_blamed(
    sungrow_unit: MockModbusUnit,
) -> None:
    """The firmware-side decade error, which leg B is the only way to see.

    Here the library encodes correctly -- 700 W at 10 W per count is 70 -- and
    the device stores 700. The readback through the library would report 7000 W,
    but the point is that the *register* holds ten times what the specification
    says it should, and that the run says the device is the one doing it.
    """

    def exaggerate(event: Any) -> None:
        if event.address == CHARGE_ADDRESS:
            sungrow_unit.holding[event.address] = event.values[0] * 10

    sungrow_unit.on_write(exaggerate)
    run = runner(sungrow_unit)

    result = await run._probe_once(charge_probe(), 700.0, (10.0, 10000.0))

    assert result.verdict == SCALED
    assert result.ratio == pytest.approx(10.0)
    assert result.expected_raw == 70
    assert result.raw_word == 700
    assert result.implicates == DEVICE
    assert run.code == 4


async def test_a_library_whose_factor_is_wrong_is_caught_and_blamed(
    sungrow_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The map-side decade error, which a readback through the map cannot see.

    `encode` and `decode` share the factor, so with the factor tampered with the
    library still reads back exactly what it wrote -- 700 W in, 700 W out, and
    every existing test still passes. Only the raw word betrays it, and only
    because the specification column refused to be derived from the map.
    """
    inverter = SungrowInverter(sungrow_unit)
    field = (
        inverter.component("battery_power_limits").resolved_fields[CHARGE_POWER].field
    )
    monkeypatch.setattr(field, "scale", 1.0)
    run = runner(sungrow_unit)

    result = await run._probe_once(charge_probe(), 700.0, (10.0, 10000.0))

    assert result.verdict == SCALED
    assert result.ratio == pytest.approx(10.0)
    assert result.raw_word == 700
    assert result.expected_raw == 70
    assert result.implicates == LIBRARY
    assert result.library_read == 700  # and this is why one leg is not enough


async def test_a_clamped_register_is_not_reported_as_a_match(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Two points, because one cannot tell a right scale from a clamp.

    A device that answers the same word whatever it is given reads back
    correctly on any single probe that happens to land on the clamp. The slope
    between two points is zero, which no scale error can imitate.
    """

    def clamp(event: Any) -> None:
        if event.address == CHARGE_ADDRESS:
            sungrow_unit.holding[event.address] = 70

    sungrow_unit.on_write(clamp)
    run = runner(sungrow_unit)
    probe = charge_probe()

    first = await run._probe_once(probe, 700.0, (10.0, 10000.0))
    assert first.verdict == MATCH  # a single point is fooled

    withslope = await run._slope(probe, first, (10.0, 10000.0), [700.0])
    assert withslope.verdict == CLAMPED
    assert withslope.slope == pytest.approx(0.0)
    assert run.code == 3, "a clamp is no scale error"


@pytest.mark.parametrize("direct", [False, None])
async def test_a_second_point_answered_from_the_cache_is_no_clamp(
    sungrow_unit: MockModbusUnit, direct: bool | None
) -> None:
    """A WiNet-S that still answers the first point's word has shown one point.

    Ten times the word the second point wrote, it read as a factor-10 scale
    error and then as a clamp, and the run ended with exit 4.
    """

    def stale(event: Any) -> None:
        if event.address == CHARGE_ADDRESS:
            sungrow_unit.holding[event.address] = 70

    sungrow_unit.on_write(stale)
    run = runner(sungrow_unit)
    run.direct = direct
    probe = charge_probe()

    first = await run._probe_once(probe, 700.0, (10.0, 10000.0))
    withslope = await run._slope(probe, first, (10.0, 10000.0), [700.0])

    assert withslope.verdict == MATCH
    assert withslope.slope is None
    assert withslope.detail is not None
    assert STALE_READBACK in withslope.detail
    assert run.code == 0


@pytest.mark.parametrize(
    ("direct", "verdict"), [(True, UNCHANGED), (False, INCONCLUSIVE)]
)
async def test_an_old_value_is_evidence_only_over_a_cable(
    sungrow_unit: MockModbusUnit, direct: bool, verdict: str
) -> None:
    """Through a WiNet-S, "kept its old value" is the dongle's cache talking.

    A dongle answers with the word it held before it forwarded the write, so
    a register that took the write reads back exactly like one that did not.
    At gerd's, battery_max_charge_power, battery_max_discharge_power and
    battery_max_soc were counted as not supported on this alone, while the
    same runs watched the inverter obey battery_max_soc. Over a cable the old
    word is the register's own, and it is a refusal.
    """

    def keep(event: Any) -> None:
        if event.address == CHARGE_ADDRESS:
            sungrow_unit.holding[event.address] = 500

    sungrow_unit.on_write(keep)
    run = runner(sungrow_unit)
    run.direct = direct

    result = await run._probe_once(charge_probe(), 700.0, (10.0, 10000.0))

    assert result.verdict == verdict
    assert result.raw_word == 500
    if direct:
        assert run.code == 3
    else:
        assert result.detail == STALE_READBACK
        assert UNCURABLE in STALE_READBACK, "auto repeat must not wait for it"
        assert run.code == 0


async def test_a_correct_device_matches_on_both_legs(
    sungrow_unit: MockModbusUnit,
) -> None:
    """The case the others are measured against."""
    run = runner(sungrow_unit)
    probe = charge_probe()

    result = await run._probe_once(probe, 700.0, (10.0, 10000.0))

    assert result.verdict == MATCH
    assert result.raw_word == result.expected_raw == 70
    assert result.library_read == 700
    withslope = await run._slope(probe, result, (10.0, 10000.0), [700.0])
    assert withslope.verdict == MATCH
    assert withslope.slope == pytest.approx(0.1)
    assert run.code == 0


async def _bracket(
    run: CapabilityTest, commanded: float | None, *, setpoint: bool
) -> Any:
    async def apply() -> None:
        return None

    async def undo() -> None:
        return None

    return await run._bracket(
        "check",
        lambda sample: sample.battery,
        "battery power",
        commanded,
        apply,
        undo,
        setpoint=setpoint,
    )


async def test_a_clean_step_is_confirmed(sungrow_unit: MockModbusUnit) -> None:
    """The case everything else is measured against."""
    run = runner(sungrow_unit)
    scripted(run, [200.0] * 10, [800.0] * 10, [200.0] * 10)

    result = await _bracket(run, 800.0, setpoint=True)

    assert result.verdict == CONFIRMED
    assert result.before == 200.0
    assert result.during == 800.0


async def test_a_drifting_sky_is_inconclusive_and_never_a_failure(
    sungrow_unit: MockModbusUnit,
) -> None:
    """The whole answer to a fluctuating input, in one assertion.

    Before and after are two estimates of the same undisturbed house. When they
    disagree the run has no opinion: a cloud that arrived mid-measurement is a
    reason to claim nothing, and blaming the inverter for it would put a
    weather report into a bug tracker.
    """
    run = runner(sungrow_unit)
    scripted(run, [200.0] * 10, [800.0] * 10, [2000.0] * 10)

    result = await _bracket(run, 800.0, setpoint=True)

    assert result.verdict == INCONCLUSIVE
    assert result.drift == pytest.approx(1800.0)
    assert "drift" in (result.detail or "")
    assert run.code == 3


@pytest.mark.parametrize(
    ("before", "during", "after", "commanded"),
    [
        (-537.0, 758.0, -245.0, 1000.0),  # an MG6RL still settling, #786
        (-1754.5, 1251.5, -2200.0, 1250.0),  # SH10RT-V112, P023
        (-5226.0, 1253.0, 0.0, 1250.0),  # SH60RS, P066
    ],
)
async def test_a_landing_clear_of_both_neighbours_is_judged_ahead_of_drift(
    sungrow_unit: MockModbusUnit,
    before: float,
    during: float,
    after: float,
    commanded: float,
) -> None:
    """The battery turned round onto the command; where it went after is no matter."""
    run = runner(sungrow_unit)
    scripted(run, [before] * 10, [during] * 10, [after] * 10)

    result = await _bracket(run, commanded, setpoint=True)

    assert result.verdict == CONFIRMED
    assert result.ratio == pytest.approx(during / commanded)
    assert run.code == 0


@pytest.mark.parametrize(
    ("before", "during", "after"),
    [
        (-516.5, 1280.0, 1280.0),  # stayed there: the command, or the house?
        (971.5, 1250.0, 794.0),  # 278 W above, too little to stand on its own
        (-1280.0, 125.0, 137.0),  # moved, but not onto the command
        (1278.0, 1250.0, 905.0),  # there already
    ],
)
async def test_a_landing_not_clear_of_both_still_answers_to_drift(
    sungrow_unit: MockModbusUnit, before: float, during: float, after: float
) -> None:
    """Published runs again: none of these shows the command did it."""
    run = runner(sungrow_unit)
    scripted(run, [before] * 10, [during] * 10, [after] * 10)

    result = await _bracket(run, 1250.0, setpoint=True)

    assert result.verdict == INCONCLUSIVE
    assert "drift" in (result.detail or "")


async def test_a_landing_that_swings_as_far_as_it_rose_is_drift(
    sungrow_unit: MockModbusUnit,
) -> None:
    """A median on the command proves nothing while the samples are all over."""
    run = runner(sungrow_unit)
    scripted(run, [0.0] * 10, [600.0, 1250.0, 1900.0] * 3 + [1250.0], [400.0] * 10)

    result = await _bracket(run, 1250.0, setpoint=True)

    assert result.verdict == INCONCLUSIVE


async def test_an_input_already_unstable_is_rejected_before_the_write(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Rejecting cheaply beats rejecting after the write.

    A window this noisy cannot carry a verdict however carefully the rest is
    measured, and finding that out first costs one window and no change to
    anybody's house.
    """
    run = runner(sungrow_unit)
    scripted(run, [200.0, 4000.0] * 5, [800.0] * 10, [200.0] * 10)

    result = await _bracket(run, 800.0, setpoint=True)

    assert result.verdict == INCONCLUSIVE
    assert result.detail == "the input was already unstable"
    assert result.during is None  # nothing was written


async def test_a_device_acting_on_a_decade_is_the_finding_only_this_leg_can_make(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Commanded 800 W, drew 80.

    Leg B cannot see this: the register holds exactly what the specification
    says it should. Only watching the inverter obey can tell that its idea of
    what the number means is a decade away from everyone else's.
    """
    run = runner(sungrow_unit)
    scripted(run, [4000.0] * 10, [80.0] * 10, [4000.0] * 10)

    result = await _bracket(run, 800.0, setpoint=True)

    assert result.verdict == EFFECT_SCALED
    assert result.ratio == pytest.approx(0.1)
    assert run.code == 4


@pytest.mark.parametrize(("measured", "scaled"), [(174.5, False), (125.0, True)])
async def test_a_decade_is_judged_as_tightly_as_the_command(
    sungrow_unit: MockModbusUnit, measured: float, scaled: bool
) -> None:
    """174.5 W of a 1250 W discharge is 0.14 of it, not a tenth.

    bigz2012's SH10RS on P073, its AC side full of PV: a discharge held back
    was judged a scale fault while the window took 35 % around a decade. A
    true tenth, 125 W, stays the finding.
    """
    run = runner(sungrow_unit)
    scripted(run, [1000.0] * 10, [measured] * 10, [1000.0] * 10)

    result = await _bracket(run, 1250.0, setpoint=True)

    assert (result.verdict == EFFECT_SCALED) is scaled
    assert (run.code == 4) is scaled


async def test_the_right_magnitude_in_the_wrong_direction_is_named(
    sungrow_unit: MockModbusUnit,
) -> None:
    """A sign error reported as a sign error, not as a confusing failure."""
    run = runner(sungrow_unit)
    scripted(run, [0.0] * 10, [-800.0] * 10, [0.0] * 10)

    result = await _bracket(run, 800.0, setpoint=True)

    assert result.verdict == "right magnitude, wrong direction"
    assert run.code == 4


@pytest.mark.parametrize(
    "held_at", [12.0, 150.0, -1250.0], ids=["idle", "a tenth", "the other way"]
)
async def test_a_decade_or_a_sign_needs_something_to_have_moved(
    sungrow_unit: MockModbusUnit, held_at: float
) -> None:
    """A battery that stayed where it was did not act on the command at all.

    Idling, charging a tenth from the PV surplus, or discharging the command's
    size into the night's load, under a forced charge the inverter ignored:
    each read as a finding, which outranks every later confirmation.
    """
    run = runner(sungrow_unit)
    scripted(run, [held_at] * 10, [held_at + 2.0] * 10, [held_at - 1.0] * 10)

    result = await _bracket(run, 1250.0, setpoint=True)

    assert result.verdict == NO_EFFECT
    assert run.code == 3


async def test_nothing_happening_is_reported_as_nothing_happening(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Distinct from inconclusive: the house held still and did not react."""
    run = runner(sungrow_unit)
    scripted(run, [1000.0] * 10, [1000.0] * 10, [1000.0] * 10)

    result = await _bracket(run, None, setpoint=False)

    assert result.verdict == NO_EFFECT


async def test_a_battery_already_charging_past_the_command_is_not_measured(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Charging 5244 W before a 1250 W forced charge, and still after (T-094).

    Nothing moved because nothing had to: the answer is "could not tell",
    which is asked again, never `NO_EFFECT`, which is not.
    """
    run = runner(sungrow_unit)
    scripted(run, [5244.0] * 10, [5303.0] * 10, [5339.0] * 10)

    result = await _bracket(run, 1250.0, setpoint=True)

    assert result.verdict == INCONCLUSIVE
    assert result.detail == "it was already at the commanded power"
    assert run.code == 3


async def test_a_battery_already_near_the_command_that_stays_is_not_measured(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Charging 537 W from PV under a 700 W forced charge, and still 537 W (#786).

    Within the tolerance of the command before it was given, and nothing moved:
    that says nothing about the command, so it is asked again.
    """
    run = runner(sungrow_unit)
    scripted(run, [537.0] * 10, [537.0] * 10, [537.0] * 10)

    result = await _bracket(run, 700.0, setpoint=True)

    assert result.verdict == INCONCLUSIVE
    assert result.detail == "it was already at the commanded power"


async def test_a_battery_already_charging_brought_to_the_command_confirms(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Already charging, but the command set the rate: that is obedience."""
    run = runner(sungrow_unit)
    scripted(run, [5244.0] * 10, [1250.0] * 10, [5244.0] * 10)

    result = await _bracket(run, 1250.0, setpoint=True)

    assert result.verdict == CONFIRMED


async def test_a_battery_already_charging_that_jumps_a_decade_is_still_found(
    sungrow_unit: MockModbusUnit,
) -> None:
    """A clear move to ten times the command stays the decade finding."""
    run = runner(sungrow_unit)
    scripted(run, [1300.0] * 10, [12500.0] * 10, [1300.0] * 10)

    result = await _bracket(run, 1250.0, setpoint=True)

    assert result.verdict == EFFECT_SCALED


async def test_one_spike_does_not_move_the_verdict(
    sungrow_unit: MockModbusUnit,
) -> None:
    """The median's whole job, asserted where a mean would have failed.

    The during window here averages 1120 W around a true 800 W. A mean-based
    check would call an obedient inverter disobedient, on one sample.
    """
    spiky = [800.0] * 9 + [4000.0]
    assert sum(spiky) / len(spiky) == pytest.approx(1120.0)
    run = runner(sungrow_unit)
    scripted(run, [200.0] * 10, spiky, [200.0] * 10)

    result = await _bracket(run, 800.0, setpoint=True)

    assert result.verdict == CONFIRMED


async def _forced_charge(run: CapabilityTest) -> EffectResult:
    """Run the forced charge check alone, and return its row."""
    run.conditions["soc_percent"] = 17.2
    run.options = replace(run.options, skip=frozenset({"forced discharge"}))
    results = await run._forced_effects()
    assert [row.check for row in results] == ["forced charge"]
    return results[0]


async def test_a_battery_slow_to_turn_round_is_waited_for(
    full_unit: MockModbusUnit,
) -> None:
    """Discharging 120 W, then 0 W for half a minute, then the charge (T-235).

    An SH25T stood at 0 W from 8 to 28 s after the command, and that window
    read as nothing measurable, which is never asked again.
    """
    await SungrowInverter(full_unit).async_update()
    run = runner(full_unit)
    await run._preflight()
    scripted(run, [120.0] * 10, [0.0] * 15, [-1250.0] * 11, [120.0] * 10)

    result = await _forced_charge(run)

    assert result.verdict == CONFIRMED
    assert result.during == pytest.approx(1250.0)


async def test_a_forced_charge_that_stood_and_did_nothing_names_its_words(
    full_unit: MockModbusUnit,
) -> None:
    """The whole wait passes with the command in place: that is an answer."""
    await SungrowInverter(full_unit).async_update()
    run = runner(full_unit)
    await run._preflight()
    scripted(run, [0.0] * 80)

    result = await _forced_charge(run)

    assert result.verdict == NO_EFFECT
    assert "13050 read 2, 13051 read 170, 13000 read 0" in result.detail


async def test_a_forced_charge_whose_command_could_not_be_read_is_asked_again(
    full_unit: MockModbusUnit,
) -> None:
    """A read-back that failed is no evidence the command stood (T-235)."""
    await SungrowInverter(full_unit).async_update()
    run = runner(full_unit)
    await run._preflight()
    scripted(run, [0.0] * 80)
    raw = run._raw

    async def lost(probe: Probe) -> int | None:
        return None if probe is FORCED_CMD else await raw(probe)

    run._raw = lost  # type: ignore[method-assign]

    result = await _forced_charge(run)

    assert result.verdict == INCONCLUSIVE
    assert "13051 read nothing" in result.detail


@pytest.mark.parametrize(
    ("word", "said"),
    [(0x0020, "was Starting"), (0x0008, "was Standby"), (None, "could not be read")],
)
async def test_a_forced_charge_on_an_inverter_not_running_is_asked_again(
    full_unit: MockModbusUnit, word: int | None, said: str
) -> None:
    """The command stood, but the inverter had left running meanwhile (T-241).

    An SH10RT-V112 tested minutes after a firmware update held 0 W and was in
    Starting at the end, and that read as an answer, never asked again.
    """
    await SungrowInverter(full_unit).async_update()
    run = runner(full_unit)
    await run._preflight()
    scripted(run, [0.0] * 80)

    async def state() -> int | None:
        return word

    run._running_word = state  # type: ignore[method-assign]

    result = await _forced_charge(run)

    assert result.verdict == INCONCLUSIVE
    assert said in result.detail


async def test_a_forced_charge_that_worked_does_not_ask_for_the_state(
    full_unit: MockModbusUnit,
) -> None:
    """Power at the command is the answer, whatever 13000 says."""
    await SungrowInverter(full_unit).async_update()
    run = runner(full_unit)
    await run._preflight()
    scripted(run, [120.0] * 10, [-1250.0] * 11, [120.0] * 10)

    async def state() -> int | None:
        return None

    run._running_word = state  # type: ignore[method-assign]

    result = await _forced_charge(run)

    assert result.verdict == CONFIRMED


async def test_a_forced_charge_whose_command_was_lost_is_asked_again(
    full_unit: MockModbusUnit,
) -> None:
    """Forced mode with the command at stop holds a battery at 0 W as well."""
    await SungrowInverter(full_unit).async_update()
    run = runner(full_unit)
    await run._preflight()
    scripted(run, [120.0] * 10, [0.0] * 60, [120.0] * 10)
    write = run._write

    async def lossy(probe: Probe, value: float) -> str | None:
        return None if probe is FORCED_CMD else await write(probe, value)

    run._write = lossy  # type: ignore[method-assign]

    result = await _forced_charge(run)

    assert result.verdict == INCONCLUSIVE
    assert "the command did not stand" in result.detail
