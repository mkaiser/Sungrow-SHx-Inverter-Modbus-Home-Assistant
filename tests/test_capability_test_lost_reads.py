"""A read that was lost is no sample and no reading (T-286 (Lost reads as samples)).

A component that does not answer keeps the values of the poll before. Counted,
those made a "during" window that repeated "before", a charge "held" by
nothing, a snapshot whose decoded value was older than its word, and a guard
passed on the running state of a minute ago.
"""

from __future__ import annotations

from typing import Any

from modbus_connection import ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import SNAPSHOT_PAUSE, CapabilityTest, Guard
from sungrow_modbus.capability_test.records import SAMPLE_COMPONENTS
from sungrow_modbus.capability_test.thresholds import (
    SAMPLE_INTERVAL,
    WINDOW,
    WINDOW_MIN_SAMPLES,
)

from .capability_run_helpers import charge_probe, runner
from .conftest import FakeClock

#: What a sample measures. Its state of charge is the preflight's, from a
#: component a sample does not read again, and no check is judged by it.
SAMPLE_FIELDS = ("total_dc_power", "battery_power", "export_power_raw", "load_power")


def _lose(run: CapabilityTest, name: str, *, times: int | None = None) -> list[int]:
    """Make one component's refresh time out, `times` times or for good.

    Returns the list its refreshes are counted in, answered or not.
    """
    component: Any = run.inverter.component(name)
    answer = component.async_update
    asked: list[int] = []

    async def update() -> None:
        asked.append(1)
        if times is None or len(asked) <= times:
            raise ModbusTimeoutError("no answer")
        await answer()

    component.async_update = update
    return asked


def test_every_sample_field_lives_in_a_sample_component(
    sungrow_unit: MockModbusUnit,
) -> None:
    """`_now` knows a lost field by its component, so each must have one."""
    inverter = SungrowInverter(sungrow_unit)
    for field in SAMPLE_FIELDS:
        homes = [
            name
            for name in SAMPLE_COMPONENTS
            if field in inverter.component(name).resolved_fields
        ]
        assert len(homes) == 1, field


async def test_a_component_that_did_not_answer_gives_no_sample(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Its fields are None; the others, read in the same moment, are not."""
    run = runner(sungrow_unit)
    first = await run._sample()
    assert first.battery is not None and first.pv is not None

    _lose(run, "battery_power", times=1)
    lost = await run._sample()
    assert lost.battery is None
    assert lost.pv == first.pv
    # The value of the poll before is still there for a report that says so.
    assert run._value("battery_power") == first.battery

    again = await run._sample()
    assert again.battery == first.battery


async def test_a_window_read_through_lost_reads_did_not_read(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Two samples and a run of lost reads are not a window of the house."""
    run = runner(sungrow_unit)
    await run._sample()
    asked = _lose(run, "battery_power")
    component: Any = run.inverter.component("battery_power")
    lost = component.async_update
    answers = WINDOW_MIN_SAMPLES - 1

    async def update() -> None:
        if len(asked) < answers:
            asked.append(1)
            return
        await lost()

    component.async_update = update

    values = await run._window(run._charging)

    assert len(asked) >= WINDOW / SAMPLE_INTERVAL
    assert values == []


async def test_a_decision_on_one_sample_asks_again(
    sungrow_unit: MockModbusUnit,
) -> None:
    """One read can drop on a polled link while the next answers."""
    run = runner(sungrow_unit)
    asked = _lose(run, "battery_power", times=1)
    before = run.clock.monotonic()

    sample = await run._one_sample()

    assert sample.battery is not None
    assert len(asked) == 2
    assert run.clock.monotonic() - before == pytest.approx(SNAPSHOT_PAUSE)


async def test_a_decision_on_one_sample_gives_up_after_three(
    sungrow_unit: MockModbusUnit,
) -> None:
    run = runner(sungrow_unit)
    asked = _lose(run, "battery_power")

    sample = await run._one_sample()

    assert sample.battery is None
    assert len(asked) == 3


async def test_a_snapshot_keeps_no_value_older_than_its_word(
    sungrow_unit: MockModbusUnit,
) -> None:
    """The word is read on its own and answers; the component did not."""
    inverter = SungrowInverter(sungrow_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    probe = charge_probe()
    assert run._value(probe.field) is not None
    _lose(run, probe.component)

    assert await run._snapshot_read(probe) == (None, None)
    assert await run._raw(probe) is not None


async def test_the_guards_do_not_pass_on_the_poll_before(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Running a minute ago says nothing of now: no write on that."""
    inverter = SungrowInverter(sungrow_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    assert run._value("running_state_raw") is not None
    asked = _lose(run, "realtime_input")

    with pytest.raises(Guard, match="did not report a running state"):
        await run._preflight()

    assert len(asked) == 3


async def test_a_guard_read_lost_once_is_asked_again(
    sungrow_unit: MockModbusUnit,
) -> None:
    inverter = SungrowInverter(sungrow_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    _lose(run, "realtime_input", times=1)

    await run._preflight()

    assert run.snapshot is not None
