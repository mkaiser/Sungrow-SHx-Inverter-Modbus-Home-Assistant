"""The capability test's readback walk, judged by what the inverter is sent.

The rows a run reports are one half; these tests watch the writes themselves,
because a row that says "not run" beside a value that went out is the worse
of the two mistakes.
"""

from __future__ import annotations

from typing import Any

from modbus_connection import ModbusConnectionError
from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.addresses import field_address
from sungrow_modbus.capability_test import (
    DECADE_OUT_OF_RANGE,
    DROPPED,
    PROBES,
    CapabilityTest,
    Options,
    Snapshot,
    readback,
)
from sungrow_modbus.capability_test.verdicts import (
    CLAMPED,
    INCONCLUSIVE,
    REFUSED,
    SCALE_UNKNOWN,
    SLOPE_WRONG,
    UNSAFE_STATE,
)
from sungrow_modbus.hybrid_inverter import export_scale

from .capability_run_helpers import (
    CHARGE_ADDRESS,
    CHARGE_POWER,
    EXPORT_LIMIT_ADDRESS,
    EXPORT_MODE_ADDRESS,
    charge_probe,
    firmware,
    runner,
)
from .conftest import SH10RT_HOLDING_REGISTERS, SH10RT_INPUT_REGISTERS, FakeClock

EXPORT = "export_power_limit"
#: What register 13087 holds with feed-in limitation off.
MODE_OFF = 0x55


def _writes(unit: MockModbusUnit) -> list[tuple[int, int]]:
    """Return the list every write from now on is added to."""
    seen: list[tuple[int, int]] = []
    unit.on_write(lambda event: seen.append((event.address, event.values[0])))
    return seen


async def _ready(unit: MockModbusUnit, **options: Any) -> CapabilityTest:
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, options=Options(**options), clock=FakeClock())
    await run._preflight()
    return run


async def test_a_floor_above_the_battery_is_never_sent(
    full_unit: MockModbusUnit,
) -> None:
    """Sent, it charges from the grid: a row that says "not run" is not enough."""
    full_unit.input[field_address("battery_level").address] = 40  # 4.0 %
    run = await _ready(full_unit)
    sent = _writes(full_unit)

    rows = await run._readback()

    floors = {"battery_min_soc", "battery_reserved_soc_for_backup"}
    addresses = {field_address(name).address for name in floors}
    assert not [write for write in sent if write[0] in addresses]
    assert {row.detail for row in rows if row.field in floors} == {UNSAFE_STATE}
    assert run.code == 3
    assert any(
        "too close to the battery's actual level" in n for n in run.unestablished
    )


async def test_a_control_with_no_value_to_try_is_not_written(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One row says so, and the walk goes on to the next control."""
    run = await _ready(full_unit)
    sent = _writes(full_unit)
    monkeypatch.setattr(
        readback, "choose_probe", lambda *_args: (None, DECADE_OUT_OF_RANGE)
    )

    rows = await run._readback()

    # The export limit's factor is asked all the same, with the word it holds.
    assert {address for address, _word in sent} <= {EXPORT_LIMIT_ADDRESS}
    assert [row.field for row in rows] == [probe.field for probe in run.plan]
    assert {row.detail for row in rows} == {"no admissible probe value"}
    assert run.code == 3


async def test_the_export_mode_goes_back_before_the_next_control(
    full_unit: MockModbusUnit,
) -> None:
    """While it is on, the house is capped at whatever value 13074 is trying."""
    full_unit.holding[EXPORT_MODE_ADDRESS] = MODE_OFF
    run = await _ready(full_unit, enable_export_limit=True)
    sent = _writes(full_unit)

    await run._readback()

    modes = [
        i for i, (address, _w) in enumerate(sent) if address == EXPORT_MODE_ADDRESS
    ]
    assert len(modes) >= 2
    assert sent[modes[1]][1] == MODE_OFF
    between = {address for address, _word in sent[modes[0] + 1 : modes[1]]}
    assert between == {EXPORT_LIMIT_ADDRESS}
    assert full_unit.holding[EXPORT_MODE_ADDRESS] == MODE_OFF


async def test_a_limit_left_out_for_its_unknown_factor_puts_the_mode_back(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Through a dongle, without a factor, 13074 is not written and 13087 goes back.

    A limit of 0 W would be: it is 0 at any factor.
    """
    full_unit.holding[EXPORT_LIMIT_ADDRESS] = 5000
    full_unit.holding[EXPORT_MODE_ADDRESS] = MODE_OFF
    run = await _ready(full_unit, enable_export_limit=True)
    run.direct = False

    async def lost(*_args: Any, **_kwargs: Any) -> export_scale.Result:
        raise ModbusConnectionError("lost")

    monkeypatch.setattr(export_scale, "async_probe", lost)
    sent = _writes(full_unit)

    rows = await run._readback()

    row = next(row for row in rows if row.field == EXPORT)
    assert row.detail is not None and row.detail.startswith(SCALE_UNKNOWN)
    assert EXPORT_LIMIT_ADDRESS not in {address for address, _word in sent}
    assert full_unit.holding[EXPORT_MODE_ADDRESS] == MODE_OFF
    # The question never went out, so there is nothing for a restore to undo.
    assert EXPORT not in (run.snapshot.moved or [])


@pytest.mark.parametrize(("multiplies", "factor"), [(False, 1), (True, 10)])
async def test_the_scale_question_is_on_record_before_it_is_asked(
    *, multiplies: bool, factor: int
) -> None:
    """It writes 13074 past the run's own write, so the change log must know first."""
    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(SH10RT_INPUT_REGISTERS)
    unit.holding = dict(SH10RT_HOLDING_REGISTERS)
    unit.input[5621] = 0
    unit.input[5622] = 1000
    unit.holding[EXPORT_LIMIT_ADDRESS] = 10000
    unit.holding[EXPORT_MODE_ADDRESS] = 0xAA
    firmware(unit, multiplies=multiplies)
    run = await _ready(unit)
    saved: list[Snapshot] = []

    async def keep(snapshot: Snapshot) -> None:
        saved.append(Snapshot.from_dict(snapshot.to_dict()))

    run._on_snapshot = keep
    known_at_write: list[bool] = []

    answer = unit.write_register

    async def write_register(address: int, value: int) -> None:
        # Refused ones too: through a dongle a refused write has landed.
        if address == EXPORT_LIMIT_ADDRESS:
            known_at_write.append(bool(saved) and EXPORT in (saved[-1].moved or []))
        await answer(address, value)

    unit.write_register = write_register  # type: ignore[method-assign]

    await run._measure_export_scale()

    assert known_at_write
    assert all(known_at_write)
    # And the factor it found, for a repair after a run that died.
    assert run.export_write_scale == factor
    assert saved[-1].export_write_scale == factor


@pytest.mark.parametrize(
    ("state", "safe"),
    [
        ({}, False),
        ({"direct": None}, False),
        ({"direct": True}, True),
        ({"export_write_scale": 10}, True),
        ({"held": 0}, True),
        ({"dry_run": True}, True),
    ],
)
def test_the_export_limit_is_written_blind_only_where_that_is_safe(
    sungrow_unit: MockModbusUnit, state: dict[str, Any], safe: bool
) -> None:
    """Off a cable and without a factor, a limit can land ten times off, unseen."""
    run = runner(sungrow_unit, dry_run=state.get("dry_run", False))
    run.direct = state.get("direct", False)
    run.export_write_scale = state.get("export_write_scale")
    run.snapshot.raw[EXPORT] = state.get("held", 5000)

    assert (run._export_limit_unsafe() is None) is safe


async def test_a_scale_question_that_left_the_limit_changed_is_exit_5(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its register stays in the change log, for the restore to put back."""
    run = await _ready(full_unit)

    async def moved(*_args: Any, **_kwargs: Any) -> export_scale.Result:
        return export_scale.Result(None, "it moved", left_changed=True)

    monkeypatch.setattr(export_scale, "async_probe", moved)

    await run._measure_export_scale()

    assert run.code == 5
    assert EXPORT in (run.snapshot.moved or [])


async def test_a_limit_already_moved_stays_on_record(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A later question that went unasked does not clear an earlier write."""
    run = await _ready(full_unit)
    run.snapshot.moved = [EXPORT]

    async def lost(*_args: Any, **_kwargs: Any) -> export_scale.Result:
        raise ModbusConnectionError("lost")

    monkeypatch.setattr(export_scale, "async_probe", lost)

    await run._measure_export_scale()

    assert run.snapshot.moved == [EXPORT]


@pytest.mark.parametrize(
    ("failure", "direct", "verdict"),
    [
        (REFUSED, True, REFUSED),
        (REFUSED, False, INCONCLUSIVE),
        (DROPPED, True, DROPPED),
        (DROPPED, False, DROPPED),
    ],
)
async def test_a_failed_write_is_never_a_clean_run(
    sungrow_unit: MockModbusUnit, failure: str, direct: bool, verdict: str
) -> None:
    """A lost answer is lost on any link; only a refusal depends on it."""
    run = runner(sungrow_unit)
    run.direct = direct

    async def write(*_args: Any) -> str:
        return failure

    run._write = write  # type: ignore[method-assign]

    row = await run._probe_once(charge_probe(), 700.0, (10.0, 10000.0))

    assert row.verdict == verdict
    assert run.code == 3


async def test_a_readback_on_a_bound_is_a_clamp(sungrow_unit: MockModbusUnit) -> None:
    """Neither the value nor a decade of it, but exactly the maximum."""
    sungrow_unit.on_write(
        lambda event: (
            sungrow_unit.holding.update({CHARGE_ADDRESS: 250})
            if event.address == CHARGE_ADDRESS
            else None
        )
    )
    on_it = runner(sungrow_unit)
    beside = runner(sungrow_unit)

    clamped = await on_it._probe_once(charge_probe(), 4000.0, (10.0, 2500.0))
    other = await beside._probe_once(charge_probe(), 4000.0, (10.0, 5000.0))

    assert clamped.verdict == CLAMPED
    assert other.verdict != CLAMPED
    assert on_it.code == beside.code == 3


async def test_two_points_on_the_wrong_slope_are_a_scale_finding(
    sungrow_unit: MockModbusUnit,
) -> None:
    """The first point alone is right: an offset shows only in the second."""

    def offset(event: Any) -> None:
        if event.address == CHARGE_ADDRESS and event.values[0] == 7:
            sungrow_unit.holding[CHARGE_ADDRESS] = 20

    sungrow_unit.on_write(offset)
    run = runner(sungrow_unit)
    bounds = (10.0, 10000.0)
    first = await run._probe_once(charge_probe(), 700.0, bounds)

    row = await run._slope(charge_probe(), first, bounds, [700.0])

    assert row.verdict == SLOPE_WRONG
    assert row.slope == pytest.approx(50 / 630)
    assert run.code == 4


async def test_only_a_control_with_a_decade_to_spare_gets_a_second_point(
    full_unit: MockModbusUnit,
) -> None:
    """The four power limits do; a state of charge has one value that is safe."""
    run = await _ready(full_unit)
    asked: list[str] = []
    slope = run._slope

    async def watched(probe: Any, *args: Any) -> Any:
        asked.append(probe.field)
        return await slope(probe, *args)

    run._slope = watched  # type: ignore[method-assign]

    await run._readback()

    assert asked
    assert set(asked) <= run.TWO_POINT
    assert CHARGE_POWER in asked
    assert len({probe.field for probe in PROBES} - run.TWO_POINT) > 0
