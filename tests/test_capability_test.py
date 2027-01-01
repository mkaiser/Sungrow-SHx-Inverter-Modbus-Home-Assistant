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

from pathlib import Path
import sys

from modbus_connection import IllegalDataValueError
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import (
    DECADE_OUT_OF_RANGE,
    EMS_MODE,
    EXPORT_MODE,
    FORCED_CMD,
    MATCH,
    NOT_PROBED,
    OFF_BY,
    ONE_SIDED_DOWN,
    PROBES,
    SCALED,
    SEVERITY,
    START_WORD_PROBE,
    TWO_SIDED,
    CapabilityTest,
    Options,
    Probe,
    choose_probe,
    classify_ratio,
    mad,
    median,
    restore_order,
    soc_pair_order,
    visibility,
)
from sungrow_modbus.capability_test.choosing import _admissible

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "generate" / "tables")
)

import writes

from .capability_run_helpers import EXPORT_LIMIT_ADDRESS, EXPORT_MODE_ADDRESS, same
from .conftest import FakeClock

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
        inverter.component("battery_power_limits")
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
        13073, IllegalDataValueError(message="this register is not writable now")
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
    run.export_write_scale = 10  # B001, as the double multiplies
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
    assert same(full_unit.holding, before)
    assert run.code != 5
