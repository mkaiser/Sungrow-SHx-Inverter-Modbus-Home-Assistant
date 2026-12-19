"""The capability test, checked without an inverter and without a sky.

Two kinds of test live here and they defend different things.

The **static** ones compare the procedure's hand-typed specification column
against the register map, and the procedure's plan against
`scripts/generate/tables/writes.py`. They need no hardware and no hardware is what makes
them valuable: they would have caught a factor-10 error in the map at the moment
somebody committed it, months before a hardware run could have found it.

The **behavioural** ones drive the engine against a stub that lies in a chosen
way -- a device that stores ten times what it was given, a library whose factor
has been tampered with -- and require the procedure to notice and to say which
side is at fault. A detector nobody has watched detect is not a detector.
"""

from __future__ import annotations

import asyncio
import inspect
import itertools
from pathlib import Path
import sys
from typing import Any

from modbus_connection import (
    IllegalDataAddressError,
    IllegalDataValueError,
    ModbusConnectionError,
    ServerDeviceBusyError,
    ServerDeviceFailureError,
)
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import Capability, SungrowInverter
from sungrow_modbus.capability_test import (
    CLAMPED,
    CONFIRMED,
    DECADE_OUT_OF_RANGE,
    DEVICE,
    DROPPED,
    EFFECT_FLOOR_W,
    EFFECT_SCALED,
    EMS_MODE,
    EXPORT_MODE,
    FORCE_DISCHARGE,
    FORCED_CMD,
    FORCED_EFFECT_W,
    INCONCLUSIVE,
    LIBRARY,
    MATCH,
    MIN_EXPORT_W,
    NO_EFFECT,
    NOT_PROBED,
    OFF_BY,
    ONE_SIDED_DOWN,
    PROBES,
    REFUSED,
    SCALED,
    SEVERITY,
    SKIPPED,
    START_WORD_PROBE,
    STOPPED,
    TWO_SIDED,
    CapabilityTest,
    Options,
    Probe,
    Sample,
    Snapshot,
    choose_probe,
    classify_ratio,
    mad,
    median,
    restore_order,
    soc_pair_order,
    visibility,
)
from sungrow_modbus.capability_test.choosing import _admissible
from sungrow_modbus.capability_test.verdicts import (
    STALE_READBACK,
    UNCHANGED,
    UNCURABLE,
    UNDETERMINED_SCALE,
    UNRESTORABLE,
)

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "generate" / "tables")
)

import writes

from .conftest import FakeClock, encode_string

#: Protocol address of register 13087, the feed-in limitation switch.
EXPORT_MODE_ADDRESS = 13086

#: Protocol address of register 13074, the export power limit.
EXPORT_LIMIT_ADDRESS = 13073

ALL_PROBES = (*PROBES, EMS_MODE, FORCED_CMD, EXPORT_MODE, START_WORD_PROBE)


# -- the static half ---------------------------------------------------------


@pytest.mark.parametrize("probe", ALL_PROBES, ids=lambda probe: probe.field)
def test_the_specification_column_agrees_with_the_register_map(
    probe: Probe, sungrow_unit: MockModbusUnit
) -> None:
    """Every hand-typed scale equals the map's, and every address lines up.

    This is the regression guard the whole module is built around, and the only
    one that does not need an inverter. `spec_units_per_count` is typed from
    V1.1.11 and is deliberately never read from `field.scale`; here is where the
    two are made to meet. A factor-10 error introduced into `registers.py` fails
    this test on the commit that introduces it.

    Addresses are protocol addresses, one below the register number printed in
    Sungrow's document, which is the other arithmetic slip this catches.
    """
    inverter = SungrowInverter(sungrow_unit)
    resolved = inverter.component(probe.component).resolved_fields[probe.field]
    assert resolved.address == probe.spec_register - 1
    assert float(resolved.field.scale) == float(probe.spec_units_per_count)
    assert resolved.field.writable is True


@pytest.mark.parametrize("probe", ALL_PROBES, ids=lambda probe: probe.field)
def test_every_probe_is_one_register(
    probe: Probe, sungrow_unit: MockModbusUnit
) -> None:
    """Leg B reads a single word, so nothing here may span two.

    A wider field would need its word order applied to reassemble it, and
    applying the map's word order would put the map back inside the leg that
    exists to be independent of it.
    """
    inverter = SungrowInverter(sungrow_unit)
    assert inverter.component(probe.component).resolved_fields[probe.field].count == 1


def test_every_writable_register_is_either_probed_or_excused() -> None:
    """A new control cannot quietly escape the procedure.

    `scripts/generate/tables/writes.py` is where writability is declared. Anything it
    names has to be either something this test writes or something this test has written
    down a reason for not writing -- and adding a control to the integration
    fails this suite until somebody decides which of the two it is.
    """
    probed = {probe.field for probe in PROBES}
    assert probed | set(NOT_PROBED) >= writes.WRITABLE_FIELDS
    assert probed <= writes.WRITABLE_FIELDS
    assert not probed & set(NOT_PROBED)
    for field, reason in NOT_PROBED.items():
        assert field in writes.WRITABLE_FIELDS
        assert len(reason) > 20, f"{field} needs a reason, not a label"


def test_the_start_stop_register_is_not_in_the_writable_table() -> None:
    """It is hand-written in `components.py`, and stays outside the walk.

    The readback phase must never touch it: a procedure that included the one
    register that turns the inverter off among the settings it writes and
    restores would stop an inverter as a side effect of checking a scale.
    """
    assert START_WORD_PROBE.field not in writes.WRITABLE_FIELDS
    assert START_WORD_PROBE not in PROBES


@pytest.mark.parametrize("probe", PROBES, ids=lambda probe: probe.field)
def test_the_bounds_are_the_ones_the_entities_use(probe: Probe) -> None:
    """The plan's bounds equal `scripts/generate/tables/writes.py`'s, field by field.

    The duplication is deliberate -- the library cannot import a file from
    `scripts/` -- and this is the assertion that makes it safe.
    """
    row = next(entry for entry in writes.NUMBERS if entry["field"] == probe.field)
    assert probe.minimum == row.get("minimum", 0)
    assert probe.step == row.get("step", 1)
    assert probe.minimum_field == row.get("minimum_field")
    assert probe.maximum_field == row.get("maximum_field")
    assert probe.maximum_from_battery == row.get("maximum_from_battery", False)
    if not (probe.maximum_from_battery or probe.maximum_field):
        assert probe.maximum == row.get("maximum", 0)


@pytest.mark.parametrize("probe", PROBES, ids=lambda probe: probe.field)
def test_the_capability_matches_the_write_table(probe: Probe) -> None:
    """The procedure gates a control exactly as the entity for it is gated.

    Two tables again, kept equal by a test, for the reason the library cannot
    import `scripts/generate/tables/writes.py`. The direction that matters is this one:
    if the entity for a register is not created on some hardware because a capability
    is absent, the capability test must not go writing to that register there
    either.

    This is also the assertion that would have caught the 2026-09-18 bug from
    the other side -- `writes.py` said `BATTERY` for the start-power pair while
    this table said `BATTERY_START_POWER`, and nothing compared them.
    """
    row = next(entry for entry in writes.NUMBERS if entry["field"] == probe.field)
    declared = row.get("requires")
    assert (probe.requires.name if probe.requires else None) == declared


def test_the_enumerations_only_offer_values_the_write_table_knows() -> None:
    """Never write an enum the integration would refuse.

    EMS mode skips 1, so the codes are not a range and nothing may treat them
    as one. A value outside the select's own option map is a value nobody has
    evidence about.
    """
    by_key = {select["key"]: select for select in writes.SELECTS}
    ems = {option["value"] for option in by_key["ems_mode"]["options"]}
    forced = {
        option["value"]
        for option in by_key["battery_forced_charge_discharge"]["options"]
    }
    assert set(EMS_MODE.exact) == ems
    assert 1 not in EMS_MODE.exact
    assert set(FORCED_CMD.exact) == forced


def test_the_severity_order_ranks_a_finding_below_a_run_that_never_happened() -> None:
    """A decade error is a successful run; an unrestored register is not.

    The ordering is the one piece of this module a reader is most likely to
    assume, and assuming it backwards would make the worst outcome look like
    the mildest.
    """
    assert SEVERITY.index(4) < SEVERITY.index(1)
    assert SEVERITY.index(5) == len(SEVERITY) - 1


# -- picking a value that can carry evidence ---------------------------------


def test_zero_is_never_a_probe_value() -> None:
    """Ten times zero is zero, and so is a tenth of it.

    The one value on which a decade error is perfectly invisible, which makes
    it the worst possible thing to write to a register you are testing.
    """
    assert not _admissible(0, 0, 100, 1, 1, None)


def test_a_value_the_register_already_holds_proves_nothing() -> None:
    """A device that ignored the write would read back correct."""
    assert not _admissible(30, 0, 100, 1, 1, current=30)
    assert _admissible(30, 0, 100, 1, 1, current=40)


def test_a_probe_off_the_step_would_look_like_a_finding() -> None:
    """On a scale-10 field, an odd value comes back rounded.

    `encode` rounds half to even, so 205 W lands at 200 and 215 W at 220. Either
    would read as a raw word one away from the expected one -- which is exactly
    what a real off-by-one finding looks like, and is not one.
    """
    assert not _admissible(205, 0, 5000, 100, 10, None)
    assert _admissible(700, 0, 5000, 100, 10, None)


def test_the_banker_rounding_edge_is_real_and_is_why(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Assert the rounding rather than spending an inverter minute on it."""
    inverter = SungrowInverter(sungrow_unit)
    field = (
        inverter.component("fast_holding")
        .resolved_fields["battery_max_charge_power"]
        .field
    )
    assert field.encode(705) == [70]
    assert field.encode(715) == [72]
    assert field.encode(700) == [70]


def test_a_probe_is_chosen_where_a_decade_error_either_way_would_show() -> None:
    """The window is where the evidence is.

    Inside `[10*lo, hi/10]` both a ten-times-too-large and a ten-times-too-small
    value stay within what the device accepts, so a scale error comes back as a
    *wrong number* rather than as an exception -- and exception 0x04 cannot be
    read as evidence about scale, because it is also what a legitimately
    out-of-range value returns.
    """
    probe = next(row for row in PROBES if row.field == "battery_max_charge_power")
    value, seen = choose_probe(probe, 10, 5000, None)
    assert value is not None
    assert seen == TWO_SIDED
    assert 10 * value <= 5000
    assert value / 10 >= 10


def test_a_range_with_no_room_for_a_decade_says_so() -> None:
    """The maximum state of charge cannot show a decade error at all.

    Its range is 50 to 100, so ten times any admissible value is above the
    ceiling and a tenth of it is below the floor. Reported rather than passed
    over, because "matched" on that row means less than it does on the others.
    """
    probe = next(row for row in PROBES if row.field == "battery_max_soc")
    _value, seen = choose_probe(probe, 50, 100, None)
    assert seen == DECADE_OUT_OF_RANGE
    assert visibility(95, 50, 100) == DECADE_OUT_OF_RANGE
    assert visibility(6, 0, 50) == ONE_SIDED_DOWN


def test_no_two_controls_get_the_same_probe_value() -> None:
    """So that writing to the wrong address is visible as itself.

    Reading 800 back out of the export register when 600 was written there names
    the mix-up. Give two registers the same probe and the same mix-up reports as
    two unrelated failures.
    """
    taken: list[float] = []
    for probe in PROBES:
        value, _seen = choose_probe(probe, 10, 5000, None, taken)
        if value is not None:
            assert value not in taken
            taken.append(value)


# -- telling a decade from a rounding ----------------------------------------


@pytest.mark.parametrize(
    ("observed", "expected", "verdict", "ratio"),
    [
        (70, 7, SCALED, 10.0),
        (1, 7, SCALED, 0.1),
        (7, 70, SCALED, 0.1),
        (80, 800, SCALED, 0.1),
        (8000, 800, SCALED, 10.0),
        (600, 600, MATCH, 1.0),
        (601, 600, OFF_BY, None),
        (9, 7, OFF_BY, None),
    ],
)
def test_classify_ratio(
    observed: int, expected: int, verdict: str, ratio: float | None
) -> None:
    """Quantised decades first, because these registers hold small integers.

    A decade below an expected 7 is **1**, not 0.7: the register cannot hold a
    fraction, so the device rounded. A purely multiplicative test sees 0.143 and
    a logarithm sees -0.845, neither anywhere near a decade, and the clearest
    finding in the set gets reported as "off by something else".
    """
    got_verdict, got_ratio = classify_ratio(observed, expected)
    assert got_verdict == verdict
    if ratio is not None:
        assert got_ratio == pytest.approx(ratio)


# -- statistics over a sky that will not sit still ---------------------------


def test_the_median_survives_what_a_mean_does_not() -> None:
    """And assert the mean would have differed, so the choice is documented.

    One maximum-power-point spike in a window of ten is normal. The median moves
    by nothing; the mean moves by four hundred watts and reports it as an
    effect.
    """
    quiet = [1000.0] * 9 + [5000.0]
    assert median(quiet) == 1000.0
    assert sum(quiet) / len(quiet) == pytest.approx(1400.0)
    assert mad([1000.0] * 10) == 0.0
    assert mad([900.0, 1000.0, 1100.0]) == 100.0


# -- restore ordering --------------------------------------------------------


def test_the_forced_command_is_always_put_back_first() -> None:
    """It is the only register in the set that makes the inverter act.

    Restoring a power while the inverter is still forcing a charge at the old
    one is a worse intermediate state than any the reversal would otherwise
    produce.
    """
    order = restore_order(
        ["battery_min_soc", FORCED_CMD.field, EMS_MODE.field, EXPORT_MODE.field]
    )
    assert order[0] == FORCED_CMD.field
    assert order[1] == EMS_MODE.field
    assert order[-1] == EXPORT_MODE.field


async def test_a_register_already_holding_its_value_is_restored_without_writing(
    full_unit: MockModbusUnit,
) -> None:
    """Read first: a restore is a statement about where the register *is*.

    The first hardware run reported the export power limit as **not restored**
    -- the one verdict that means a house is left changed -- while the register
    held its original value throughout. The inverter had silently ignored the
    probe write, so there was nothing to undo, and then refused the write of the
    original, so the restore called itself failed.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()
    # Refuses every write, and does not need to take one.
    full_unit.fail_write(
        13073, IllegalDataValueError("this register is not writable now")
    )

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == "export_power_limit")
    assert row.restored
    assert row.attempts == 0
    assert run.code != 5


@pytest.mark.parametrize(
    ("current_min", "target_min", "expected_first"),
    [(5.0, 20.0, "battery_max_soc"), (20.0, 5.0, "battery_min_soc")],
)
def test_the_soc_pair_never_crosses(
    current_min: float, target_min: float, expected_first: str
) -> None:
    """The interlock has to hold at every intermediate step, not just at the end.

    The inverter enforces `min < max`. Raise the floor before the ceiling has
    moved and one of the two writes is refused, leaving the house carrying
    exactly one of this run's values.
    """
    order = soc_pair_order(current_min, 80.0, target_min, 95.0)
    assert order[0] == expected_first


async def test_the_export_limit_goes_back_while_feed_in_limitation_is_still_on(
    full_unit: MockModbusUnit,
) -> None:
    """On B001 firmware 13074 ignores every write while 13087 is off.

    A run granted `enable_export_limit` lifts feed-in limitation to probe the
    limit, so a restore that put the mode back first would send the limit's
    original into a register that drops it, and the house would keep the
    probe's value. Modelled here: the limit's writes land only while the mode
    is on, and the state-of-charge pair moved too, because the restore appends
    it after everything `restore_order` returns.
    """
    full_unit.holding[EXPORT_MODE_ADDRESS] = 0x55  # feed-in limitation off
    full_unit.holding[EXPORT_LIMIT_ADDRESS] = 5000
    full_unit.holding[13057] = 1000  # battery_max_soc, 100.0 %
    full_unit.holding[13058] = 50  # battery_min_soc, 5.0 %
    attempted: list[int] = []
    plain = full_unit.write_register

    async def write_register(address: int, value: int) -> None:
        attempted.append(address)
        if (
            address == EXPORT_LIMIT_ADDRESS
            and full_unit.holding.get(EXPORT_MODE_ADDRESS) != 0xAA
        ):
            return  # ignored, as B001 does with the mode off
        await plain(address, value)

    full_unit.write_register = write_register  # type: ignore[method-assign]
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter, options=Options(enable_export_limit=True), clock=FakeClock()
    )
    await run._preflight()
    before = dict(full_unit.holding)
    probes = {probe.field: probe for probe in PROBES}
    assert await run._write(EXPORT_MODE, 0xAA) is None
    assert await run._write(probes["export_power_limit"], 600.0) is None
    assert await run._write(probes["battery_max_soc"], 90.0) is None
    assert await run._write(probes["battery_min_soc"], 15.0) is None
    moved = (EXPORT_MODE_ADDRESS, EXPORT_LIMIT_ADDRESS, 13057, 13058)
    assert all(full_unit.holding[address] != before[address] for address in moved)
    attempted.clear()

    restores = await run.async_restore()

    assert attempted.index(EXPORT_LIMIT_ADDRESS) < attempted.index(EXPORT_MODE_ADDRESS)
    assert all(row.restored for row in restores)
    assert all(full_unit.holding[address] == before[address] for address in moved)
    assert _same(full_unit.holding, before)
    assert run.code != 5


# -- does the detector detect ------------------------------------------------


CHARGE_POWER = "battery_max_charge_power"
CHARGE_ADDRESS = 33046


def _runner(unit: MockModbusUnit, **options: Any) -> CapabilityTest:
    """Build a runner with a snapshot already in place for the charge power."""
    inverter = SungrowInverter(unit)
    run = CapabilityTest(inverter, options=Options(**options), clock=FakeClock())
    run.snapshot = Snapshot(
        taken_at=0.0,
        values={CHARGE_POWER: 5000.0},
        raw={CHARGE_POWER: 500},
        bounds={CHARGE_POWER: [10.0, 10000.0]},
    )
    return run


def _probe() -> Probe:
    return next(row for row in PROBES if row.field == CHARGE_POWER)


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
    run = _runner(sungrow_unit)

    result = await run._probe_once(_probe(), 700.0, (10.0, 10000.0))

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
    field = inverter.component("fast_holding").resolved_fields[CHARGE_POWER].field
    monkeypatch.setattr(field, "scale", 1.0)
    run = _runner(sungrow_unit)

    result = await run._probe_once(_probe(), 700.0, (10.0, 10000.0))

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
    run = _runner(sungrow_unit)
    probe = _probe()

    first = await run._probe_once(probe, 700.0, (10.0, 10000.0))
    assert first.verdict == MATCH  # a single point is fooled

    withslope = await run._slope(probe, first, (10.0, 10000.0), [700.0])
    assert withslope.verdict == CLAMPED
    assert withslope.slope == pytest.approx(0.0)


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
    run = _runner(sungrow_unit)
    run.direct = direct

    result = await run._probe_once(_probe(), 700.0, (10.0, 10000.0))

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
    run = _runner(sungrow_unit)
    probe = _probe()

    result = await run._probe_once(probe, 700.0, (10.0, 10000.0))

    assert result.verdict == MATCH
    assert result.raw_word == result.expected_raw == 70
    assert result.library_read == 700
    withslope = await run._slope(probe, result, (10.0, 10000.0), [700.0])
    assert withslope.verdict == MATCH
    assert withslope.slope == pytest.approx(0.1)
    assert run.code == 0


# -- the behavioural leg, over a sky that will not sit still -----------------


def _scripted(run: CapabilityTest, *windows: list[float]) -> None:
    """Make `_sample` return a fixed series, so no sky and no inverter is needed."""
    values = [value for window in windows for value in window]
    ordered = iter(values)

    async def sample() -> Any:
        from sungrow_modbus.capability_test import Sample

        value = next(ordered, values[-1])
        return Sample(
            at=run.clock.monotonic(),
            pv=3000.0,
            battery=value,
            export=value,
            load=0.0,
            soc=50.0,
        )

    run._sample = sample  # type: ignore[method-assign]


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
    run = _runner(sungrow_unit)
    _scripted(run, [200.0] * 10, [800.0] * 10, [200.0] * 10)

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
    run = _runner(sungrow_unit)
    _scripted(run, [200.0] * 10, [800.0] * 10, [2000.0] * 10)

    result = await _bracket(run, 800.0, setpoint=True)

    assert result.verdict == INCONCLUSIVE
    assert result.drift == pytest.approx(1800.0)
    assert "drift" in (result.detail or "")
    assert run.code == 3


async def test_an_input_already_unstable_is_rejected_before_the_write(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Rejecting cheaply beats rejecting after the write.

    A window this noisy cannot carry a verdict however carefully the rest is
    measured, and finding that out first costs one window and no change to
    anybody's house.
    """
    run = _runner(sungrow_unit)
    _scripted(run, [200.0, 4000.0] * 5, [800.0] * 10, [200.0] * 10)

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
    run = _runner(sungrow_unit)
    _scripted(run, [4000.0] * 10, [80.0] * 10, [4000.0] * 10)

    result = await _bracket(run, 800.0, setpoint=True)

    assert result.verdict == EFFECT_SCALED
    assert result.ratio == pytest.approx(0.1)
    assert run.code == 4


async def test_the_right_magnitude_in_the_wrong_direction_is_named(
    sungrow_unit: MockModbusUnit,
) -> None:
    """A sign error reported as a sign error, not as a confusing failure."""
    run = _runner(sungrow_unit)
    _scripted(run, [0.0] * 10, [-800.0] * 10, [0.0] * 10)

    result = await _bracket(run, 800.0, setpoint=True)

    assert result.verdict == "right magnitude, wrong direction"
    assert run.code == 4


async def test_nothing_happening_is_reported_as_nothing_happening(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Distinct from inconclusive: the house held still and did not react."""
    run = _runner(sungrow_unit)
    _scripted(run, [1000.0] * 10, [1000.0] * 10, [1000.0] * 10)

    result = await _bracket(run, None, setpoint=False)

    assert result.verdict == NO_EFFECT


async def test_a_battery_already_charging_past_the_command_is_not_measured(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Charging 5244 W before a 1250 W forced charge, and still after (T-094).

    Nothing moved because nothing had to: the answer is "could not tell",
    which is asked again, never `NO_EFFECT`, which is not.
    """
    run = _runner(sungrow_unit)
    _scripted(run, [5244.0] * 10, [5303.0] * 10, [5339.0] * 10)

    result = await _bracket(run, 1250.0, setpoint=True)

    assert result.verdict == INCONCLUSIVE
    assert result.detail == "it was already at the commanded power"
    assert run.code == 3


async def test_a_battery_already_charging_brought_to_the_command_confirms(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Already charging, but the command set the rate: that is obedience."""
    run = _runner(sungrow_unit)
    _scripted(run, [5244.0] * 10, [1250.0] * 10, [5244.0] * 10)

    result = await _bracket(run, 1250.0, setpoint=True)

    assert result.verdict == CONFIRMED


async def test_a_battery_already_charging_that_jumps_a_decade_is_still_found(
    sungrow_unit: MockModbusUnit,
) -> None:
    """A clear move to ten times the command stays the decade finding."""
    run = _runner(sungrow_unit)
    _scripted(run, [1300.0] * 10, [12500.0] * 10, [1300.0] * 10)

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
    run = _runner(sungrow_unit)
    _scripted(run, [200.0] * 10, spiky, [200.0] * 10)

    result = await _bracket(run, 800.0, setpoint=True)

    assert result.verdict == CONFIRMED


# -- a whole run -------------------------------------------------------------


def _same(after: dict[int, Any], before: dict[int, Any]) -> bool:
    """Whether every register holds what it held, unseeded ones included.

    The mock answers 0 for an address nothing has written, so a register the run
    restored to 0 gains a key without changing a value. Comparing the dicts
    would call that a difference; comparing what a read returns does not.
    """
    return all(
        after.get(address, 0) == before.get(address, 0)
        for address in set(after) | set(before)
    )


@pytest.fixture
def full_unit(sungrow_unit: MockModbusUnit) -> MockModbusUnit:
    """Return an inverter that states its own limits, so every bound resolves.

    The shared fixture leaves registers 5622, 5623 and 5628 unseeded, which is a
    faithful picture of a device that does not answer them -- and a run against
    it is worth having, because it exercises the path where the procedure
    declines to guess. This one is the other case.
    """
    sungrow_unit.input[5621] = 0  # export limit minimum, 10 W per count
    sungrow_unit.input[5622] = 1000  # export limit maximum: 10 kW
    sungrow_unit.input[5627] = 50  # BDC rated power, 100 W per count: 5 kW
    return sungrow_unit


async def test_a_whole_run_writes_checks_and_puts_everything_back(
    full_unit: MockModbusUnit,
) -> None:
    """The procedure end to end against a device that answers correctly.

    The assertion that matters is the last one: every control the run touched is
    holding exactly the word it held before, and the run says so itself rather
    than the test having to check the registers behind its back.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    run = CapabilityTest(inverter, clock=FakeClock())

    outcome = await run.async_run()

    assert {row.field for row in outcome.probes} >= {
        probe.field for probe in PROBES[:7]
    }
    assert all(
        row.verdict == MATCH for row in outcome.probes if row.written is not None
    )
    assert not outcome.findings
    assert outcome.not_restored == ()
    assert _same(full_unit.holding, before)


#: 13052, the forced power, as a protocol address.
FORCED_POWER_ADDRESS = 13051


async def test_a_value_the_device_will_not_take_back_is_never_written(
    full_unit: MockModbusUnit,
) -> None:
    """At gerd's, an SH8.0RT on P022 held 10000 W in 13052; it takes 8000 W.

    Run 1 wrote over it, could not put it back (exception 0x04), and ended with
    exit 5 on a house it had changed. Now the out-of-bounds value is written
    back to itself first; refused, the control is left out of the run, every
    later write of it is refused before it reaches the wire, and nothing is
    left to restore.
    """
    full_unit.holding[FORCED_POWER_ADDRESS] = 10000
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    full_unit.fail_write(
        FORCED_POWER_ADDRESS, ServerDeviceFailureError("exception 0x04")
    )
    writes: list[Any] = []
    full_unit.on_write(writes.append)
    run = CapabilityTest(inverter, clock=FakeClock())

    outcome = await run.async_run()

    assert full_unit.holding[FORCED_POWER_ADDRESS] == 10000
    assert outcome.not_restored == ()
    assert "battery_forced_charge_discharge_power" in run.unrestorable
    assert any(UNRESTORABLE in note for note in run.unestablished)
    assert all(
        getattr(event, "address", None) != FORCED_POWER_ADDRESS for event in writes
    )


async def test_an_out_of_bounds_value_the_device_takes_back_is_tested(
    full_unit: MockModbusUnit,
) -> None:
    """Above the battery's bound is not enough: one step over it is stored."""
    full_unit.holding[FORCED_POWER_ADDRESS] = 8000
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())

    outcome = await run.async_run()

    assert run.unrestorable == {}
    assert outcome.not_restored == ()
    assert full_unit.holding[FORCED_POWER_ADDRESS] == 8000


async def test_the_forced_power_is_the_stated_constant(
    full_unit: MockModbusUnit,
) -> None:
    """What the behavioural checks command is legible from one place.

    Deriving it from the battery's own ceiling would keep ten times the
    commanded power inside the pack's rating. That property is given up
    deliberately -- 10 x 1250 W is more than a small pack is rated for, and the
    inverter refuses such a value rather than attempting it -- in exchange for a
    number that can be read here instead of reconstructed from three functions.

    A derivation produced a 5800 W forced charge against a 5883 W pack at a
    real house, because it borrowed `choose_probe`, which escapes the decade
    window once earlier probes have spent it.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()

    power = run._forced_power()

    assert power == FORCED_EFFECT_W
    assert run.snapshot.battery_ceiling == 5000


async def test_the_owners_battery_ceiling_bounds_the_run(
    full_unit: MockModbusUnit,
) -> None:
    """An owner's configured battery power bounds the run, not just the slider.

    `battery.ceiling` is shared between the number entities and this test so
    that the two cannot disagree -- its docstring says a disagreement "would
    show up as the test writing a value the entity would have refused". The
    entity feeds it the owner's `battery_max_power`; before this was fixed the
    preflight did not, so an owner who capped their pack's power got a capped
    slider and an uncapped run.

    That figure is also the only thing bounding a manufactured charge or
    discharge, so a pack whose owner asked for gentle treatment could still be
    worked at the full BMS ceiling by a run nobody was watching.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()

    unbounded = CapabilityTest(inverter, clock=FakeClock())
    await unbounded._preflight()

    bounded = CapabilityTest(
        inverter,
        clock=FakeClock(),
        options=Options(configured_battery_w=1200),
    )
    await bounded._preflight()

    assert unbounded.snapshot.battery_ceiling == 5000
    assert bounded.snapshot.battery_ceiling == 1200
    assert bounded._forced_power() <= 1200


async def test_the_limits_are_probed_up_to_the_sh_rt_datasheet(
    full_unit: MockModbusUnit,
) -> None:
    """The run's bounds are the entities': the limits' 7500 and 6000 W, forced 5000."""
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter, clock=FakeClock(), options=Options(configured_battery_w=9000)
    )
    await run._preflight()

    bounds = run.snapshot.bounds
    assert bounds["battery_max_charge_power"][1] == 7500
    assert bounds["battery_max_discharge_power"][1] == 6000
    assert bounds["battery_forced_charge_discharge_power"][1] == 5000


async def test_the_commanded_power_is_clamped_to_what_the_pack_can_take(
    full_unit: MockModbusUnit,
) -> None:
    """A constant must not become a value the register would refuse.

    The register's own bounds are read live, so a pack too small for 1250 W gets
    what it can take rather than an exception 0x04 -- which would be reported as
    a refusal and say nothing about anything.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()
    run.snapshot.bounds["battery_forced_charge_discharge_power"] = [0.0, 800.0]

    power = run._forced_power()

    assert power == 800.0, "clamped to the ceiling, not refused by it"


async def test_a_crowded_window_no_longer_changes_what_is_commanded(
    full_unit: MockModbusUnit,
) -> None:
    """The regression the constant closes, kept as the reason it is a constant.

    `_forced_power` borrowed `choose_probe`, which falls back from the decade
    window to the whole range once the window's values are taken. Correct for a
    readback, where the number is only written and read; wrong here, where it is
    commanded. By the time this runs, the readback phase has spent most of the
    window -- and at a house with a 5883 W ceiling that resolved a 5800 W forced
    charge, at night, which is 5.8 kW bought from the grid.

    A stated constant cannot depend on what earlier probes took, and this test
    is what says so.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()

    before = run._forced_power()
    run._taken.extend([400.0, 300.0, 200.0, 600.0, 60.0, 80.0, 100.0, 500.0])
    after = run._forced_power()

    assert before == after == FORCED_EFFECT_W


async def test_a_dry_run_writes_nothing_at_all(full_unit: MockModbusUnit) -> None:
    """The first thing anybody should run, and the reason it is safe to.

    It resolves every bound and picks every probe value, so the whole procedure
    can be reviewed before any of it is at risk.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    run = CapabilityTest(inverter, options=Options(dry_run=True), clock=FakeClock())

    outcome = await run.async_run()

    assert _same(full_unit.holding, before)
    assert all(row.written is not None for row in outcome.probes)


async def test_a_stopped_inverter_is_refused_before_anything_is_written(
    full_unit: MockModbusUnit,
) -> None:
    """A guard is the only protection a button press has, so it runs first."""
    full_unit.input[12999] = 0x0008  # standby
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    run = CapabilityTest(inverter, clock=FakeClock())

    outcome = await run.async_run()

    assert outcome.code == 2
    assert "Standby" in run.conditions["refused"]
    assert _same(full_unit.holding, before)


async def test_a_dark_inverter_is_refused_unless_the_run_was_told_to_expect_it(
    full_unit: MockModbusUnit,
) -> None:
    """Half the procedure is meaningless at night; the other half is not."""
    full_unit.input[5016] = [0, 0]
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())

    assert (await run.async_run()).code == 2

    allowed = CapabilityTest(
        inverter, options=Options(allow_dark=True), clock=FakeClock()
    )
    assert (await allowed.async_run()).code != 2


async def test_a_restart_alone_runs_in_the_dark(full_unit: MockModbusUnit) -> None:
    """A restart writes no control, so it needs no sun to mean something."""
    full_unit.input[5016] = [0, 0]
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, restart_only=True),
        clock=FakeClock(),
    )

    outcome = await run.async_run()
    assert "refused" not in run.conditions, run.conditions
    assert outcome.code != 2


async def test_a_state_of_charge_probe_never_climbs_towards_the_battery(
    full_unit: MockModbusUnit,
) -> None:
    """The one guard with a bill attached.

    A minimum state of charge raised above where the battery actually sits is an
    instruction to charge, and a hybrid allowed to charge from the grid obeys it
    with somebody's money.
    """
    full_unit.input[13022] = 40  # 4.0 %, so 3 % is no longer a safe probe
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())

    outcome = await run.async_run()

    minimum = next(row for row in outcome.probes if row.field == "battery_min_soc")
    assert minimum.written is None
    assert minimum.verdict == "not run"


# -- the restore is the part that is never optional --------------------------


async def test_the_restore_runs_even_when_the_budget_is_gone(
    full_unit: MockModbusUnit,
) -> None:
    """A run that ran out of time must not be a house left changed.

    Every deadline in the module is consulted by a phase; none is consulted by
    the restore. This is the assertion that keeps it that way -- and it also
    pins that running out of time is recorded as a skip rather than reported as
    a pass.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    run = CapabilityTest(inverter, options=Options(run_budget=0.001), clock=FakeClock())

    outcome = await run.async_run()

    assert any(row.verdict == "not run" for row in outcome.probes)
    assert outcome.restores
    assert outcome.not_restored == ()
    assert _same(full_unit.holding, before)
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
    from modbus_connection import ModbusConnectionError

    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()
    # The register really is holding a probe value now, and really will not take
    # the write that would undo it. Both halves matter: a restore that finds the
    # original value already in place is finished without writing, so a test that
    # only failed the write would pass without exercising anything.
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


async def test_the_restore_puts_back_the_word_where_writes_are_not_multiplied() -> None:
    """At fwitten's SH10RT-V112 on 2026-09-25, 13074 stored the word it was handed.

    A restore that wrote the *value* back through the write scale would send
    11880 W as 1188, read back 1180, and leave the slave capped at 1.2 kW.
    The snapshot holds the word, which is correct whatever the firmware's
    scale is.
    """
    from modbus_connection.mock import MockModbusConnection

    from .conftest import SH10RT_HOLDING_REGISTERS, SH10RT_INPUT_REGISTERS

    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(SH10RT_INPUT_REGISTERS)
    unit.holding = dict(SH10RT_HOLDING_REGISTERS)
    unit.input[5621] = 0  # export limit minimum
    unit.input[5622] = 1188  # export limit maximum, 10 W per count: 11880 W
    unit.holding[13073] = 11880
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()
    unit.holding[13073] = 60  # what a scaled write of 600 W left there

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == "export_power_limit")
    assert row.restored
    assert row.attempts == 1
    assert unit.holding[13073] == 11880


def _firmware(unit: MockModbusUnit, *, multiplies: bool) -> None:
    """Make 13074 behave as a measured firmware does, range check included.

    Multiplied **before** the check where the firmware multiplies, refused
    with 0x04 out of its bounds, ignored while feed-in limitation is off --
    the three facts `export_scale` is built on, which the shared double
    leaves out.
    """
    from modbus_connection import ServerDeviceFailureError

    plain = unit.write_register

    async def write_register(address: int, value: int) -> None:
        if address != EXPORT_LIMIT_ADDRESS:
            await plain(address, value)
            return
        if unit.holding.get(EXPORT_MODE_ADDRESS) != 0xAA:
            return
        stored = value * 10 if multiplies else value
        if not unit.input[5621] * 10 <= stored <= unit.input[5622] * 10:
            raise ServerDeviceFailureError
        await plain(address, stored)

    unit.write_register = write_register  # type: ignore[method-assign]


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
    _firmware(unit, multiplies=multiplies)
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


@pytest.mark.parametrize(
    ("multiplies", "verdict"), [(False, INCONCLUSIVE), (True, MATCH)]
)
async def test_a_guessed_export_scale_is_not_a_finding_about_the_device(
    *, multiplies: bool, verdict: str
) -> None:
    """At 0 W the scale probe has no word to ask with, so the run guesses.

    BiergitKraft's SH10T held 0 W on 2026-11-21: the probe declined, the run
    wrote 90 for 900 W, read 90 back through its WiNet-S2 and exited 4, a
    "wrong slope" implicating the device. A 1:1 firmware reads the guess
    back the same way, so that answer says nothing; a firmware that
    multiplies stores the watts asked for, which is a match.
    """
    from modbus_connection.mock import MockModbusConnection

    from .conftest import SH10RT_HOLDING_REGISTERS, SH10RT_INPUT_REGISTERS

    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(SH10RT_INPUT_REGISTERS)
    unit.holding = dict(SH10RT_HOLDING_REGISTERS)
    unit.input[5621] = 0
    unit.input[5622] = 1000
    unit.holding[EXPORT_LIMIT_ADDRESS] = 0
    unit.holding[EXPORT_MODE_ADDRESS] = 0xAA
    _firmware(unit, multiplies=multiplies)
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()

    rows = await run._readback()

    assert run.export_write_scale is None
    row = next(row for row in rows if row.field == "export_power_limit")
    assert row.verdict == verdict, row
    if not multiplies:
        assert row.detail == UNDETERMINED_SCALE
        assert row.implicates is None
    assert 4 not in run._codes
    assert unit.holding[EXPORT_LIMIT_ADDRESS] == 0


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
    run = await _preflighted(full_unit)
    run.direct = False
    _stale(full_unit, monkeypatch)
    await run._write(_probe(), 400.0)  # lands; the cache goes on saying 500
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
    run = await _preflighted(full_unit)
    run.direct = False
    _stale(full_unit, monkeypatch)
    full_unit.fail_write(CHARGE_ADDRESS, IllegalDataValueError("refused"))
    await run._write(_probe(), 400.0)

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
    run = await _preflighted(full_unit)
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
    run = await _preflighted(full_unit)
    run.direct = False
    _stale(full_unit, monkeypatch)
    full_unit.holding[CHARGE_ADDRESS] = 500  # set over another path since

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert row.restored
    assert row.attempts == 0
    assert "never written" in (row.detail or "")
    assert full_unit.holding[CHARGE_ADDRESS] == 500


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
    run = await _preflighted(full_unit)
    run.direct = False
    _stale(full_unit, monkeypatch)
    full_unit.fail_write(CHARGE_ADDRESS, ServerDeviceFailureError("exception 0x04"))
    assert await run._write(_probe(), 5000.0) is not None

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
    run = await _preflighted(full_unit)
    run.direct = False
    _stale(full_unit, monkeypatch)
    await run._write(_probe(), 5000.0)
    await run._write(_probe(), 4000.0)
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
    run = await _preflighted(full_unit)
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

    await run._write(_probe(), 4000.0)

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

    await run._write(_probe(), 400.0)

    assert seen_at_write == [True]
    assert run.snapshot.touched == [CHARGE_POWER]


async def test_a_store_that_fails_during_the_restore_does_not_stop_it(
    full_unit: MockModbusUnit,
) -> None:
    """Before the restore a failed save stops the write; in it, it must not.

    Over a cable the restore writes back what it finds changed, and a field
    the run never touched is saved as touched first. A store failing there
    left every field after it changed.
    """
    failing = [False]

    async def on_snapshot(_snapshot: Snapshot) -> None:
        if failing[0]:
            raise OSError("the store is full")

    full_unit.holding[CHARGE_ADDRESS] = 500
    full_unit.holding[33047] = 500
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock(), on_snapshot=on_snapshot)
    await run._preflight()
    run.direct = True
    # Changed behind the run's back, so the restore has to write both.
    full_unit.holding[CHARGE_ADDRESS] = 400
    full_unit.holding[33047] = 400
    failing[0] = True

    restores = await run.async_restore()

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
    from modbus_connection import IllegalDataAddressError

    full_unit.fail_read(
        6099, IllegalDataAddressError("exception 0x02"), register_type="input"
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
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    run = CapabilityTest(inverter, clock=FakeClock())

    async def cancel_midway() -> list[Any]:
        raise asyncio.CancelledError

    monkeypatch.setattr(run, "_readback", cancel_midway)

    with pytest.raises(asyncio.CancelledError):
        await run.async_run()

    assert _same(full_unit.holding, before)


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


# -- the restart -------------------------------------------------------------


@pytest.fixture
def restartable(full_unit: MockModbusUnit) -> MockModbusUnit:
    """Return a device that stops and starts when register 13000 is written.

    The holding side of 13000 is Start/Stop and the input side of the same
    address is the running state -- two tables, two address spaces, one number.
    A mock that did not mirror one onto the other would let the restart phase
    pass without ever proving it can tell a stopped inverter from a hung link.
    """

    def obey(event: Any) -> None:
        if event.address != 12999:
            return
        word = event.values[0]
        full_unit.input[12999] = 0x0008 if word == 0xCE else 0x0000

    full_unit.on_write(obey)
    return full_unit


async def test_a_restart_is_measured_and_the_inverter_comes_back(
    restartable: MockModbusUnit,
) -> None:
    """Three timings this project has never had, and one guarantee it needs."""
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(inverter, options=Options(restart=True), clock=FakeClock())

    outcome = await run.async_run()

    assert outcome.restart is not None
    assert outcome.restart.stopped_after is not None
    assert outcome.restart.running_after is not None
    assert outcome.restart.settings_survived is True
    assert restartable.input[12999] == 0x0000
    assert run.snapshot.stopped_at is None


async def test_a_stopped_run_records_the_rest_and_never_restarts(
    restartable: MockModbusUnit,
) -> None:
    """Stop: every check left is recorded as stopped, and the inverter stays on."""
    inverter = SungrowInverter(restartable)
    await inverter.async_update()

    def stop_after_the_first_write(_fraction: float, label: str) -> None:
        if ", writing " in label:
            run.request_stop()

    run = CapabilityTest(
        inverter,
        options=Options(restart=True),
        clock=FakeClock(),
        on_progress=stop_after_the_first_write,
    )

    outcome = await run.async_run()

    assert outcome.restart is None
    assert restartable.holding.get(12999) is None, "no stop command went out"
    assert run.conditions["stopped"] is True
    first, *rest = outcome.probes
    assert first.detail != STOPPED, "what was measured is kept"
    assert rest
    # A skip carries its reason as the detail, as "out of time" does.
    assert {probe.detail for probe in rest} == {STOPPED}


async def test_a_restart_already_measured_is_left_out(
    restartable: MockModbusUnit,
) -> None:
    """`Options.skip` names the restart once a kept run measured it."""
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, skip=frozenset({"restart"})),
        clock=FakeClock(),
    )

    outcome = await run.async_run()

    assert outcome.restart is None
    assert restartable.holding.get(12999) is None
    assert "restart" in run.conditions["skipped_established"]


async def test_the_inverter_is_never_left_stopped(restartable: MockModbusUnit) -> None:
    """`async_ensure_running` is what a shutdown hook and a repair flow both call.

    It is deliberately callable out of band, because the run that stopped the
    inverter is exactly the thing that may not be around to start it again.
    """
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    restartable.input[12999] = 0x0008
    run.snapshot.stopped_at = 1.0

    assert await run.async_ensure_running() is True
    assert restartable.input[12999] == 0x0000
    assert run.snapshot.stopped_at is None


async def test_a_run_without_consent_never_writes_the_stop_register(
    restartable: MockModbusUnit,
) -> None:
    """The one register that turns an inverter off stays out of the walk."""
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())

    outcome = await run.async_run()

    assert outcome.restart is None
    assert restartable.holding.get(12999) is None


async def _restart_only(unit: MockModbusUnit) -> tuple[CapabilityTest, Any]:
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, restart_only=True),
        clock=FakeClock(),
    )
    return run, await run.async_run()


async def test_a_refused_stop_is_reported_and_leaves_nothing_stopped(
    restartable: MockModbusUnit,
) -> None:
    """The stop never landed, so there is nothing to start and nothing to wait for."""
    restartable.fail_write(12999, IllegalDataValueError("refused"))

    run, outcome = await _restart_only(restartable)

    assert outcome.restart is not None
    assert outcome.restart.verdict == SKIPPED
    assert "the stop" in (outcome.restart.detail or "")
    assert run.snapshot.stopped_at is None
    # Never stopped: the running state was never written, and reads Running.
    assert restartable.input.get(12999, 0x0000) == 0x0000


async def test_a_stop_a_dongle_refused_still_gets_its_start(
    full_unit: MockModbusUnit,
) -> None:
    """Through a WiNet-S a 0x04 has landed: the stop may have, so start it."""
    full_unit.fail_read(
        6099, IllegalDataAddressError("exception 0x02"), register_type="input"
    )

    def obey(event: Any) -> None:
        if event.address != 12999:
            return
        word = event.values[0]
        full_unit.input[12999] = 0x0008 if word == 0xCE else 0x0000
        if word == 0xCE:
            raise IllegalDataValueError("refused, and taken")

    full_unit.on_write(obey)

    run, outcome = await _restart_only(full_unit)

    assert run.direct is False
    assert outcome.restart is not None
    assert outcome.restart.verdict == DROPPED
    assert "the start was sent" in (outcome.restart.detail or "")
    assert full_unit.input[12999] == 0x0000  # running again
    assert outcome.code != 5


async def test_a_stop_whose_answer_was_lost_still_gets_its_start(
    full_unit: MockModbusUnit,
) -> None:
    """The stop landed and its answer never came: the inverter is started anyway.

    Read as "not stopped", no start went out and the inverter stayed stopped
    with no exit 5.
    """
    lost = [True]

    def obey(event: Any) -> None:
        if event.address != 12999:
            return
        word = event.values[0]
        full_unit.input[12999] = 0x0008 if word == 0xCE else 0x0000
        if word == 0xCE and lost[0]:
            lost[0] = False
            raise ModbusConnectionError("the answer was lost")

    full_unit.on_write(obey)

    _run, outcome = await _restart_only(full_unit)

    assert outcome.restart is not None
    assert outcome.restart.verdict == DROPPED
    assert "the start was sent" in (outcome.restart.detail or "")
    assert full_unit.input[12999] == 0x0000  # running again
    assert outcome.code != 5


async def test_an_inverter_already_asleep_is_not_stopped(
    restartable: MockModbusUnit,
) -> None:
    """The run emptied the pack after dark, and the inverter went to standby.

    Stopped and started there it stays in standby, which read as an inverter
    that did not come back: exit 5 for a house nothing was left changed in.
    """
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, restart_only=True),
        clock=FakeClock(),
    )
    preflight = run._preflight

    async def asleep_afterwards() -> None:
        await preflight()
        restartable.input[12999] = 0x0008

    run._preflight = asleep_afterwards  # type: ignore[method-assign]

    outcome = await run.async_run()

    assert outcome.restart is None
    assert restartable.holding.get(12999) is None, "no stop command went out"
    assert run.snapshot.stopped_at is None
    assert outcome.code != 5
    assert any("already in Standby" in line for line in outcome.unestablished)


async def test_an_inverter_waiting_in_standby_did_not_drop_the_link(
    full_unit: MockModbusUnit,
) -> None:
    """Every poll answered, so the result names the state rather than the link.

    Still exit 5: the run stopped an inverter that ran, and it does not run.
    """

    def obey(event: Any) -> None:
        if event.address == 12999:
            full_unit.input[12999] = 0x0002 if event.values[0] == 0xCE else 0x0008

    full_unit.on_write(obey)

    run, outcome = await _restart_only(full_unit)

    assert outcome.restart is not None
    assert outcome.restart.verdict == INCONCLUSIVE
    assert "last reported Standby" in (outcome.restart.detail or "")
    assert outcome.code == 5
    assert run.snapshot.stopped_at is not None


async def test_an_inverter_that_never_reports_stopped_is_inconclusive(
    full_unit: MockModbusUnit,
) -> None:
    """The stop was taken but 12999 never left Running: not evidence of a stop."""
    _run, outcome = await _restart_only(full_unit)

    assert outcome.restart is not None
    assert outcome.restart.stopped_after is None
    assert outcome.restart.verdict == INCONCLUSIVE
    assert "never reported a stopped state" in (outcome.restart.detail or "")


async def test_a_setting_the_restart_did_not_keep_is_reported(
    restartable: MockModbusUnit,
) -> None:
    """The inverter came back with a different charge maximum: say so."""

    def forget(event: Any) -> None:
        if event.address == 12999 and event.values[0] != 0xCE:
            restartable.holding[CHARGE_ADDRESS] = 123

    restartable.on_write(forget)
    _run, outcome = await _restart_only(restartable)

    assert outcome.restart is not None
    assert outcome.restart.running_after is not None
    assert outcome.restart.settings_survived is False


async def test_a_setting_never_put_back_is_not_blamed_on_the_restart(
    restartable: MockModbusUnit,
) -> None:
    """A control the restore could not put back differed before the stop."""
    moved: list[bool] = []

    async def change_it(_snapshot: Any) -> None:
        if not moved:
            moved.append(True)
            restartable.holding[CHARGE_ADDRESS] = 123
            restartable.fail_write(CHARGE_ADDRESS, IllegalDataValueError("refused"))

    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, restart_only=True),
        clock=FakeClock(),
        on_snapshot=change_it,
    )
    outcome = await run.async_run()

    assert moved
    assert any(not row.restored for row in outcome.restores)
    assert outcome.restart is not None
    assert outcome.restart.running_after is not None
    assert outcome.restart.settings_survived is True


async def test_a_schedule_setting_the_restart_did_not_keep_is_reported(
    restartable: MockModbusUnit,
) -> None:
    """Every snapshotted component is read after the restart, not only one.

    The forced-charging schedule is its own component; compared from its
    pre-stop cache it would always read as having survived.
    """
    days = 33208  # holding 33209, forced_charging_days_raw
    # The schedule answers, off, every window unused.
    restartable.holding.update({**dict.fromkeys(range(33207, 33219), 0), 33207: 0x55})

    def forget(event: Any) -> None:
        if event.address == 12999 and event.values[0] != 0xCE:
            restartable.holding[days] = 1 - restartable.holding.get(days, 0)

    restartable.on_write(forget)
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, restart_only=True, charge_window=True),
        clock=FakeClock(),
    )
    outcome = await run.async_run()

    assert "forced_charging_days_raw" in run.snapshot.values
    assert outcome.restart is not None
    assert outcome.restart.settings_survived is False


async def test_an_inverter_that_runs_but_never_generates_says_so(
    restartable: MockModbusUnit,
) -> None:
    """Running again is not generating again: at dusk it may never be."""

    def dusk(event: Any) -> None:
        if event.address == 12999 and event.values[0] == 0xCE:
            restartable.input[5016] = 0
            restartable.input[5017] = 0

    restartable.on_write(dusk)
    _run, outcome = await _restart_only(restartable)

    assert outcome.restart is not None
    assert outcome.restart.running_after is not None
    assert outcome.restart.generating_after is None


async def test_an_old_snapshot_without_words_is_restored_by_its_value(
    full_unit: MockModbusUnit,
) -> None:
    """A snapshot saved before raw words were kept is judged by the decoded value."""
    run = _runner(full_unit)
    run.snapshot.raw = {}
    run.direct = True
    run._transport_checked = True
    full_unit.holding[CHARGE_ADDRESS] = 500  # 5000 W: already where it was

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert row.restored
    assert row.attempts == 0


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
    run = _runner(full_unit)
    await run._preflight()
    _scripted(run, [-2000.0] * 11, [0.0] * 10, [-2000.0] * 10)

    results = await run._soc_ceiling_effect()

    assert [row.verdict for row in results] == [CONFIRMED]
    assert results[0].commanded == pytest.approx(78.0)


async def test_a_battery_that_is_not_charging_has_nothing_to_stop(
    full_unit: MockModbusUnit,
) -> None:
    """Self-skips and says so, rather than reporting a confident nothing."""
    full_unit.input[13022] = 800
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = _runner(full_unit)
    await run._preflight()
    _scripted(run, [0.0] * 40)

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
    run = _runner(full_unit)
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
    run = _runner(full_unit)
    await run._preflight()
    _scripted(run, [-2000.0] * 11, [-2000.0] * 10, [-2000.0] * 10)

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
    run = _runner(full_unit)
    full_unit.fail_write(
        CHARGE_ADDRESS, ServerDeviceFailureError("exception 0x04: out of range")
    )

    result = await run._probe_once(_probe(), 700.0, (10.0, 10000.0))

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
    run = _runner(full_unit)
    full_unit.fail_write(
        CHARGE_ADDRESS,
        ModbusConnectionError("Connection lost before response was received"),
    )

    result = await run._probe_once(_probe(), 700.0, (10.0, 10000.0))

    assert result.verdict == DROPPED
    assert "Connection lost" in run.refusals[CHARGE_POWER]


def test_a_commanded_state_of_charge_is_not_reported_as_watts() -> None:
    """The charge ceiling commands a percentage; every other check commands power.

    Reported as "62.4 W" on the check's first hardware run -- a state of charge
    wearing the wrong unit, in a table otherwise full of real watts, so nothing
    about it looked wrong. The unit travels with the value now.
    """
    ceiling = next(
        row
        for row in inspect.getsource(CapabilityTest._soc_ceiling_effect).splitlines()
        if "commanded_unit" in row
    )
    assert '"%"' in ceiling

    # And every other bracket keeps the default.
    for source in (
        inspect.getsource(CapabilityTest._effects),
        inspect.getsource(CapabilityTest._export_effect),
    ):
        assert "commanded_unit" not in source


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
        CHARGE_ADDRESS, ServerDeviceFailureError("exception 0x04: out of range")
    )
    probe = _probe()
    verdicts = {}
    for direct in (True, False, None):
        run = _runner(full_unit)
        run.direct = direct
        _scripted(run, [3000.0] * 12)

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
    run = _runner(full_unit)
    _scripted(run, [3000.0] * 12)
    full_unit.fail_write(
        CHARGE_ADDRESS, ServerDeviceFailureError("exception 0x04: out of range")
    )
    probe = _probe()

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
    run = _runner(full_unit)
    _scripted(run, [3000.0] * 12)
    probe = _probe()

    async def apply() -> str | None:
        full_unit.fail_write(
            CHARGE_ADDRESS, ServerDeviceFailureError("0x04 while setting the cap")
        )
        return await run._write(probe, 700.0)

    async def undo() -> None:
        full_unit.fail_write(
            CHARGE_ADDRESS, ServerDeviceFailureError("0x04 while putting it back")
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
    assert _same(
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
    run = _runner(full_unit)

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
    """The slowest measured restart, with room: 381 s, at night.

    180 seconds was the guess that broke, against four minutes measured in
    daylight; in the dark two inverters took over six. The cost of waiting
    too long is a slow diagnostic. The cost of waiting too little is telling
    somebody their inverter is dead while it boots.
    """
    from sungrow_modbus.capability_test import RESTART_RUNNING_DEADLINE

    slowest_measured = 381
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
    run = _runner(full_unit)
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
    from sungrow_modbus.capability_test import EXPORT_MODE, MODE_ON

    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = _runner(full_unit, enable_export_limit=True)
    await run._preflight()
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
    run = _runner(full_unit)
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
    run = _runner(full_unit)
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
    run = _runner(full_unit)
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


async def test_the_discharge_is_released_even_when_the_check_fails(
    full_unit: MockModbusUnit,
) -> None:
    """A forced discharge left running would be the worst thing here.

    It is held across all three windows on purpose -- released between them,
    the "after" reading would measure the discharge stopping rather than the
    limit lifting -- so the release has to be in a `finally`.
    """
    import inspect

    source = inspect.getsource(CapabilityTest._export_effect)
    assert "finally:" in source
    assert source.index("finally:") < source.index("return [result]")


@pytest.mark.parametrize("exporting", [2000.0, 2500.0, 5000.0, 8000.0, 11000.0])
def test_the_cap_is_stated_rather_than_derived(exporting: float) -> None:
    """The cap is `FORCED_EFFECT_W`, whatever the house is doing.

    It was a tenth of the room, which made this check an independent second
    detector of the decade error: a device applying ten times the value still
    curtailed, and the `during` window caught it. That reason has expired --
    `registers.AsymmetricNumberField` compensates the decade in the library now,
    confirmed on three houses -- and keeping it would curtail every honest house
    tenfold to catch something leg B already guards at commit time.
    """
    from sungrow_modbus.capability_test import FORCED_EFFECT_W, export_cap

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
    from sungrow_modbus.capability_test import FORCED_EFFECT_W, export_cap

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
    from sungrow_modbus.capability_test import FORCED_EFFECT_W, MIN_EXPORT_W, export_cap

    assert MIN_EXPORT_W > FORCED_EFFECT_W + EFFECT_FLOOR_W
    # At exactly the threshold the cap still bites by more than the floor.
    cap = export_cap()
    assert cap + EFFECT_FLOOR_W <= MIN_EXPORT_W


# -- what a dongle costs the readback legs ----------------------------------


async def test_a_dongle_endpoint_says_its_readbacks_cannot_be_believed(
    full_unit: MockModbusUnit,
) -> None:
    """Leg A is "write it, read it back", and a WiNet-S breaks the second half.

    It forwards the write and then answers the old value -- measured at gerd,
    where the cable and the dongle disagreed about 33047 before anything was
    written, and a write sent over the dongle arrived while the dongle kept
    reporting the previous figure. So through one, `UNCHANGED` cannot tell a
    dropped write from a cache and `MATCH` is only as good as that cache.

    Four registers at bar12 were written up as dropped writes on exactly this
    evidence, and that conclusion had to be withdrawn hours later.

    The refusal here is an `IllegalDataAddressError` rather than a bare
    `ModbusError`, and the difference is the whole point of the probe: a
    dongle **answers**, with exception 0x02. A bare transport failure is a
    different question with a different answer, in the test below.
    """
    from modbus_connection import IllegalDataAddressError

    # 6100 is the direct-only block; refusing it is what a dongle does.
    full_unit.fail_read(
        6099, IllegalDataAddressError("exception 0x02"), register_type="input"
    )
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = _runner(full_unit)

    await run._preflight()

    assert run.direct is False
    assert run.conditions["direct_connection"] is False
    assert any("WiNet-S" in note for note in run.unestablished)


async def test_a_cable_endpoint_claims_nothing_extra(
    full_unit: MockModbusUnit,
) -> None:
    """Where 6100 answers, the readback legs mean what they say."""
    full_unit.input[6099] = 1234
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = _runner(full_unit)

    await run._preflight()

    assert run.direct is True
    assert not any("WiNet-S" in note for note in run.unestablished)


async def test_a_lost_read_is_undetermined_rather_than_a_dongle(
    full_unit: MockModbusUnit,
) -> None:
    """A link that drops the question has not answered it.

    A `_detect_transport` that read 6100 once and took *any* failure for a
    dongle was measured wrong on 2026-09-20 on the reference SH10RT -- a
    cable, no communication module fitted at all -- where a run made while
    Home Assistant was polling produced one document
    whose diagnosis half said "direct to the inverter's LAN port" and whose
    capability test said dongle, and which therefore stamped its own readback
    table "not evidence". That table carried the 13074 result the whole
    procedure exists to produce.

    Wrong in the expensive direction, and likelier the worse the link: this
    project has measured 10-second timeouts over a VPN against milliseconds
    elsewhere. So a transport failure gets `None`, and `None` must not read as
    `False` anywhere.
    """
    from modbus_connection import ModbusConnectionError

    full_unit.fail_read(
        6099,
        ModbusConnectionError("Connection lost before response was received"),
        register_type="input",
    )
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = _runner(full_unit)

    await run._preflight()

    assert run.direct is None
    assert run.conditions["direct_connection"] is None
    # It must not claim a dongle, which is what discards legs A and B.
    assert not any("WiNet-S" in note for note in run.unestablished)
    assert any("could not be settled" in note for note in run.unestablished)


async def test_a_read_that_misses_once_is_retried_before_concluding(
    full_unit: MockModbusUnit,
) -> None:
    """One missed read is what contention looks like, not what a dongle is.

    `SNAPSHOT_PAUSE` already carries this lesson for the before-state reads --
    "on a link somebody else is polling the first one can simply miss" -- and
    the transport probe simply never had it.
    """
    from modbus_connection import ModbusConnectionError

    full_unit.input[6099] = 1234
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = _runner(full_unit)

    attempts = 0
    original = run.inverter.async_read

    async def flaky(where: Any) -> Any:
        nonlocal attempts
        if where.address == 6099:  # register 6100, from the specification
            attempts += 1
            if attempts == 1:
                raise ModbusConnectionError("lost")
        return await original(where)

    run.inverter.async_read = flaky  # type: ignore[method-assign]

    assert await run._detect_transport() is True
    assert attempts == 2


async def test_a_busy_device_is_retried_rather_than_called_a_dongle(
    full_unit: MockModbusUnit,
) -> None:
    """Exception 0x06 means ask me later, not there is no such register.

    It is the one exception *response* that is not evidence about the address,
    and a Sungrow with too many sessions open is exactly where it turns up.
    """
    from modbus_connection import ServerDeviceBusyError

    full_unit.input[6099] = 1234
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = _runner(full_unit)

    attempts = 0
    original = run.inverter.async_read

    async def busy_once(where: Any) -> Any:
        nonlocal attempts
        if where.address == 6099:  # register 6100, from the specification
            attempts += 1
            if attempts == 1:
                raise ServerDeviceBusyError("exception 0x06")
        return await original(where)

    run.inverter.async_read = busy_once  # type: ignore[method-assign]

    assert await run._detect_transport() is True
    assert attempts == 2


async def test_the_export_probe_lifts_the_mode_only_when_it_is_allowed(
    full_unit: MockModbusUnit,
) -> None:
    """Leg B on 13074 needs feed-in limitation on, and most houses have it off.

    The register ignores writes entirely while 13087 is off -- no exception, no
    change -- so the probe reports `UNCHANGED` and the one leg that can catch a
    cap read a decade *too large* is simply not performed. Leg C cannot cover
    for it: a cap ten times too big leaves the export where it was, which is
    indistinguishable from the write doing nothing.

    So the register carrying the only firmware quirk this project has found was
    also the one whose readback was routinely unavailable. It is lifted only
    with the owner's leave, because switching it on curtails a real house.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    probe = next(row for row in PROBES if row.field == "export_power_limit")

    refused = CapabilityTest(inverter, clock=FakeClock())
    await refused._preflight()
    assert await refused._lift_export_mode(probe) is False, "no leave, no lift"

    allowed = CapabilityTest(
        inverter, options=Options(enable_export_limit=True), clock=FakeClock()
    )
    await allowed._preflight()
    assert await allowed._lift_export_mode(probe) is True
    assert full_unit.holding[EXPORT_MODE_ADDRESS] == 0xAA

    # And never for a field that is not the export limit.
    other = next(row for row in PROBES if row.field == "battery_min_soc")
    assert await allowed._lift_export_mode(other) is False


async def _preflighted(unit: MockModbusUnit) -> CapabilityTest:
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()
    return run


async def test_a_house_cap_below_the_command_is_commanded_under(
    full_unit: MockModbusUnit,
) -> None:
    """800 W of allowed discharge: the check runs at 800 W, and says why."""
    run = await _preflighted(full_unit)
    run.snapshot.values["battery_max_discharge_power"] = 800.0

    power = run._under_cap("battery_max_discharge_power", FORCED_EFFECT_W, "discharge")

    assert power == 800.0
    assert any("under the house's own" in note for note in run.unestablished)


async def test_a_house_cap_too_low_to_measure_skips_the_check_and_names_it(
    full_unit: MockModbusUnit,
) -> None:
    """Korsberg's 10 W: the inverter obeys its owner, and that is not a finding."""
    run = await _preflighted(full_unit)
    run.snapshot.values["battery_max_charge_power"] = 10.0

    power = run._under_cap("battery_max_charge_power", FORCED_EFFECT_W, "charge")

    assert power is None
    assert any("battery_max_charge_power at 10 W" in note for note in run.unestablished)


async def test_no_house_cap_leaves_the_command_alone(
    full_unit: MockModbusUnit,
) -> None:
    run = await _preflighted(full_unit)
    run.snapshot.values.pop("battery_max_charge_power", None)

    assert (
        run._under_cap("battery_max_charge_power", FORCED_EFFECT_W, "charge")
        == FORCED_EFFECT_W
    )


async def test_capped_houses_get_no_forced_check_that_could_only_say_nothing(
    full_unit: MockModbusUnit,
) -> None:
    """With both caps at 10 W, neither forced check is bracketed at all."""
    run = await _preflighted(full_unit)
    run.snapshot.values["battery_max_charge_power"] = 10.0
    run.snapshot.values["battery_max_discharge_power"] = 10.0
    run.conditions["soc_percent"] = 50.0
    bracketed: list[str] = []

    async def bracket(check, *_args, **_kwargs):
        bracketed.append(check)

    async def nothing():
        return []

    run._bracket = bracket  # type: ignore[method-assign]
    run._soc_ceiling_effect = nothing  # type: ignore[method-assign]
    run._export_effect = nothing  # type: ignore[method-assign]
    run._pv_cut_effect = nothing  # type: ignore[method-assign]

    await run._effects()

    assert bracketed == []
    assert run.code == 3


async def test_no_forced_discharge_under_the_packs_own_floor(
    full_unit: MockModbusUnit,
) -> None:
    """A minimum of 0 % does not make 8.8 % something to discharge.

    The maintainer's SH10RT: 13058 at 0 %, the pack idle under a 2 kW load at
    8.8 %, and a forced discharge bracketed there read "nothing measurable
    happened" and was kept as the answer.
    """
    run = await _preflighted(full_unit)
    run.snapshot.values["battery_min_soc"] = 0.0
    run.conditions["soc_percent"] = 8.8
    bracketed: list[str] = []

    async def bracket(check, *_args, **_kwargs):
        bracketed.append(check)

    async def nothing():
        return []

    run._bracket = bracket  # type: ignore[method-assign]
    run._soc_ceiling_effect = nothing  # type: ignore[method-assign]
    run._export_effect = nothing  # type: ignore[method-assign]
    run._pv_cut_effect = nothing  # type: ignore[method-assign]

    await run._effects()

    assert "forced discharge" not in bracketed
    assert any("nothing to discharge" in note for note in run.unestablished)

    run.conditions["soc_percent"] = 59.0
    bracketed.clear()
    await run._effects()

    assert "forced discharge" in bracketed


@pytest.mark.parametrize(
    ("mode", "soc", "tried"),
    [(0xAA, 60.0, False), (0xAA, 70.0, True), (0x55, 60.0, True)],
)
async def test_the_backup_reserve_is_a_floor_while_backup_mode_is_on(
    full_unit: MockModbusUnit, mode: int, soc: float, tried: bool
) -> None:
    """At the reserve a forced discharge reads 0 W, and is not judged.

    Mike Grant's SH15T at 60 % with a 60 % reserve: "nothing measurable
    happened", kept as the answer about the firmware
    (`.wiki/wiki/entities/register-13100.md`).
    """
    full_unit.holding[13074] = mode
    run = await _preflighted(full_unit)
    run.snapshot.values["battery_min_soc"] = 5.0
    run.snapshot.values["battery_reserved_soc_for_backup"] = 60.0
    run.conditions["soc_percent"] = soc
    bracketed: list[str] = []

    async def bracket(check, *_args, **_kwargs):
        bracketed.append(check)

    async def nothing():
        return []

    run._bracket = bracket  # type: ignore[method-assign]
    for later in ("_soc_ceiling_effect", "_export_effect", "_pv_cut_effect"):
        setattr(run, later, nothing)

    await run._effects()
    assert ("forced discharge" in bracketed) is tried

    # The export it would manufacture needs the same discharge.
    run.unestablished.clear()
    sample = Sample(at=0.0, pv=0.0, battery=0.0, export=0.0, load=400.0, soc=soc)
    await run._force_export(sample)
    refused = any("floor of 60%" in note for note in run.unestablished)
    assert refused is not tried


async def test_the_discharge_bound_is_the_bms_discharge_current(
    full_unit: MockModbusUnit,
) -> None:
    """7 A of charge, 39 A of discharge: 33048 is probed under its own bound."""
    full_unit.input.update({5627: 150, 5634: 7, 5635: 39, 13019: 2890})
    run = await _preflighted(full_unit)

    assert run.snapshot.battery_ceiling == 2023
    assert run.snapshot.battery_discharge_ceiling == 11271
    assert run.snapshot.bounds["battery_max_charge_power"][1] == 2023
    assert run.snapshot.bounds["battery_max_discharge_power"][1] == 11271
    assert run.snapshot.bounds["battery_forced_charge_discharge_power"][1] == 2023


async def test_an_sbh_is_probed_under_its_live_limit(
    full_unit: MockModbusUnit,
) -> None:
    """The datasheet's 11880 W is no bound for a probe: an SH-T may refuse it.

    P041 refused 1550 W over a live 1450 W, and a refused restore is exit 5.
    """
    full_unit.input.update({5627: 150, 5634: 7, 5635: 39, 13019: 2890, 5638: 2027})
    full_unit.input[13279] = encode_string("SBHBCU-S_22011.04.09", 15)
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock(), sungrow_pack=True)
    await run._preflight()

    assert Capability.SUNGROW_BATTERY in run.capabilities
    assert run.snapshot.battery_ceiling == 2023
    assert run.snapshot.battery_discharge_ceiling == 11271


async def test_a_zero_cap_is_not_a_cap(full_unit: MockModbusUnit) -> None:
    """A dongle answers 0 for what it does not forward; that limits nothing."""
    run = await _preflighted(full_unit)
    run.snapshot.values["battery_max_charge_power"] = 0.0

    assert (
        run._under_cap("battery_max_charge_power", FORCED_EFFECT_W, "charge")
        == FORCED_EFFECT_W
    )


async def test_a_house_discharge_cap_limits_the_manufactured_export(
    full_unit: MockModbusUnit,
) -> None:
    """The export check discharges to make an export; the house's cap binds it."""
    full_unit.input[13022] = 800
    run = await _preflighted(full_unit)
    run.snapshot.values["battery_max_discharge_power"] = 10.0
    sample = Sample(at=0.0, pv=0.0, battery=0.0, export=0.0, load=400.0, soc=80.0)

    assert await run._force_export(sample) is None
    assert any(
        "battery_max_discharge_power at 10 W" in note for note in run.unestablished
    )


# -- the restart's failure paths: the inverter must never be left stopped ----


async def _stuck(run: CapabilityTest, words: list[int | None]) -> None:
    """Make the running state read as `words`, then whatever the last one was."""
    polls = iter(words)
    last = words[-1]

    async def reads() -> int | None:
        return next(polls, last)

    run._running_word = reads  # type: ignore[method-assign]


async def test_a_start_that_is_still_stopped_a_minute_later_is_sent_again(
    full_unit: MockModbusUnit,
) -> None:
    """Lost rather than slow: a stopped state after the wait earns one more send."""
    from sungrow_modbus.capability_test import (
        RESTART_POLL,
        RESTART_RESEND_AFTER,
        RUNNING_STATES_STOPPED,
    )

    sends: list[int] = []
    full_unit.on_write(
        lambda event: sends.append(event.values[0]) if event.address == 12999 else None
    )
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = _runner(full_unit)
    stopped = min(RUNNING_STATES_STOPPED)
    still_stopped = int(RESTART_RESEND_AFTER / RESTART_POLL) + 2
    await _stuck(run, [stopped] * still_stopped + [0x0000])

    assert await run.async_ensure_running() is True
    assert sends.count(0xCF) == 2


async def test_a_night_boot_waiting_in_standby_is_not_sent_the_start_again(
    full_unit: MockModbusUnit,
) -> None:
    """Key stop, then minutes of Standby, then Starting: one start, as at gerd's."""
    from sungrow_modbus.capability_test import RESTART_POLL

    sends: list[int] = []
    full_unit.on_write(
        lambda event: sends.append(event.values[0]) if event.address == 12999 else None
    )
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = _runner(full_unit)
    standby = int(279 / RESTART_POLL)
    await _stuck(run, [0x0002, *[0x0008] * standby, 0x0020, 0x0020, 0x0040])

    assert await run.async_ensure_running() is True
    assert sends.count(0xCF) == 1


async def test_an_inverter_that_never_comes_back_ends_the_run_in_exit_5(
    full_unit: MockModbusUnit,
) -> None:
    """Exit 5 is the one code that means the house was left changed.

    Here it was: the inverter is stopped and will not report running. The
    snapshot keeps the time it was stopped, so the repair flow can say so.
    """
    from sungrow_modbus.capability_test import RUNNING_STATES_STOPPED

    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = _runner(full_unit)
    run.snapshot.stopped_at = 1.0
    await _stuck(run, [min(RUNNING_STATES_STOPPED)])

    assert await run.async_ensure_running() is False
    assert run.code == 5
    assert run.snapshot.stopped_at == 1.0


async def test_a_link_that_stays_down_after_a_stop_is_not_read_as_running(
    full_unit: MockModbusUnit,
) -> None:
    """During a stop the inverter may drop the link; that is not "running"."""
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = _runner(full_unit)
    full_unit.fail_requests(ModbusConnectionError("stopped and gone"))

    assert await run._running_word() is None
    assert await run.async_ensure_running() is False
    assert run.code == 5


async def test_a_refused_start_command_is_still_watched_for(
    full_unit: MockModbusUnit,
) -> None:
    """The refusal is logged and the wait goes on: it may have started anyway."""
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = _runner(full_unit)
    full_unit.fail_write(12999, IllegalDataValueError("refused"))
    await _stuck(run, [0x0000])

    assert await run.async_ensure_running() is True


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (IllegalDataValueError("refused"), REFUSED),
        (
            ModbusConnectionError("Connection lost before response was received"),
            DROPPED,
        ),
        (ServerDeviceBusyError("busy"), DROPPED),
        (TimeoutError("no answer"), DROPPED),
        (OSError("reset"), DROPPED),
    ],
    ids=["refused", "connection-lost", "busy", "timeout", "reset"],
)
async def test_a_restore_write_says_whether_it_was_refused_or_lost(
    full_unit: MockModbusUnit, error: Exception, expected: str
) -> None:
    """A refusal is the device's answer; a dropped write says nothing about it."""
    run = _runner(full_unit)
    full_unit.fail_write(CHARGE_ADDRESS, error)

    assert await run._write_word(_probe(), 500) == expected


async def test_a_dry_run_restore_writes_nothing(full_unit: MockModbusUnit) -> None:
    run = _runner(full_unit, dry_run=True)
    writes: list[Any] = []
    full_unit.on_write(writes.append)

    assert await run._write_word(_probe(), 500) is None
    assert writes == []


# -- leaving out what earlier runs established -------------------------------


async def test_a_skipped_check_is_neither_written_nor_reported(
    full_unit: MockModbusUnit,
) -> None:
    """A run told to skip writes nothing for it, says so, and still restores.

    No row and no note, so a fold keeps the earlier run's verdict rather than
    reading this run as a check that could not be established.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    skip = frozenset({"battery_min_soc", "battery_max_soc", "forced charge"})
    run = CapabilityTest(inverter, options=Options(skip=skip), clock=FakeClock())

    outcome = await run.async_run()

    assert not {row.field for row in outcome.probes} & skip
    assert "forced charge" not in {row.check for row in outcome.effects}
    assert "battery_max_charge_power" in {row.field for row in outcome.probes}
    assert set(outcome.conditions["skipped_established"]) == skip
    assert not [note for note in outcome.unestablished if "forced charge" in note]
    assert outcome.not_restored == ()
    assert _same(full_unit.holding, before)


async def test_a_futile_check_is_left_out_and_recorded_apart(
    full_unit: MockModbusUnit,
) -> None:
    """Left out like an established one, but not called established."""
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    futile = frozenset({"forced charge", "battery_min_soc"})
    run = CapabilityTest(inverter, options=Options(futile=futile), clock=FakeClock())

    outcome = await run.async_run()

    assert "forced charge" not in {row.check for row in outcome.effects}
    assert "battery_min_soc" not in {row.field for row in outcome.probes}
    assert set(outcome.conditions["skipped_futile"]) == futile
    assert "skipped_established" not in outcome.conditions
    assert outcome.not_restored == ()


@pytest.mark.parametrize("left_out_as", ["skip", "futile"])
async def test_the_export_scale_is_asked_while_the_export_check_still_writes(
    full_unit: MockModbusUnit, left_out_as: str
) -> None:
    """The readback of 13074 left out and its behavioural check not: still asked.

    Written at the wrong factor, the check would land a decade off on half the
    firmwares. Left out as established or as futile, alike.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(**{left_out_as: frozenset({"export_power_limit"})}),
        clock=FakeClock(),
    )
    asked: list[bool] = []
    original = run._measure_export_scale

    async def measure() -> None:
        asked.append(True)
        await original()

    run._measure_export_scale = measure  # type: ignore[method-assign]

    outcome = await run.async_run()

    assert "export_power_limit" not in {row.field for row in outcome.probes}
    assert asked == [True]


@pytest.mark.parametrize(("multiplies", "factor"), [(False, 1), (True, 10)])
@pytest.mark.parametrize("leave", [True, False])
async def test_a_skipped_readback_still_lifts_the_mode_to_ask_the_export_scale(
    *, multiplies: bool, factor: int, leave: bool
) -> None:
    """With feed-in limitation off the probe declines, so the mode is lifted.

    At swo14 on 2026-11-24 a second run skipped the established readback, so
    nothing lifted the mode, the scale was not determined, and the export
    check wrote 125 for 1250 W on a firmware that stores the word as handed.
    Without leave the mode stays as it was found, and nothing is asked.
    """
    from modbus_connection.mock import MockModbusConnection

    from .conftest import SH10RT_HOLDING_REGISTERS, SH10RT_INPUT_REGISTERS

    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(SH10RT_INPUT_REGISTERS)
    unit.holding = dict(SH10RT_HOLDING_REGISTERS)
    unit.input[5621] = 0
    unit.input[5622] = 1000
    unit.holding[EXPORT_LIMIT_ADDRESS] = 10000
    unit.holding[EXPORT_MODE_ADDRESS] = 0x55
    _firmware(unit, multiplies=multiplies)
    modes: list[int] = []
    plain = unit.write_register

    async def write_register(address: int, value: int) -> None:
        if address == EXPORT_MODE_ADDRESS:
            modes.append(value)
        await plain(address, value)

    unit.write_register = write_register  # type: ignore[method-assign]
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(
            skip=frozenset({"export_power_limit"}), enable_export_limit=leave
        ),
        clock=FakeClock(),
    )
    await run._preflight()

    rows = await run._readback()

    assert "export_power_limit" not in {row.field for row in rows}
    assert run.export_write_scale == (factor if leave else None)
    assert modes == ([0xAA, 0x55] if leave else [])
    assert unit.holding[EXPORT_LIMIT_ADDRESS] == 10000
    assert unit.holding[EXPORT_MODE_ADDRESS] == 0x55

    if leave:
        # What the export check then writes lands at the watts it means.
        unit.holding[EXPORT_MODE_ADDRESS] = 0xAA
        export = next(row for row in PROBES if row.field == "export_power_limit")
        assert await run._write(export, 1250.0) is None
        assert unit.holding[EXPORT_LIMIT_ADDRESS] == 1250
