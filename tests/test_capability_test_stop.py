"""A stop asked for while a check watches: back inside what Home Assistant gives.

Core gives the shutdown jobs 20 s together. On an SH10RT a stop 12 s into the
forced charge's watch put nothing back in them: the watch ran on, the link
closed, and the battery went on charging from the grid until the repair
(`.wiki/raw/mkaiser-ha-stop-mid-run-2027-01-01.md`).
"""

from __future__ import annotations

from collections.abc import Callable

from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import SKIPPED, STOPPED, CapabilityTest, Options

from .conftest import FakeClock
from .test_documented_capability_test import device as device

#: `STOPPING_STAGE_SHUTDOWN_TIMEOUT` in core: for every shutdown job together.
CORE_GIVES_S = 20.0


class StoppingClock(FakeClock):
    """A fake clock that asks for the stop once `at` has passed."""

    def __init__(self) -> None:
        """Start with no stop in sight."""
        super().__init__()
        self.at: float | None = None
        self.stop: Callable[[], None] = lambda: None

    async def sleep(self, seconds: float) -> None:
        """Let the time pass, and ask for the stop where it is due."""
        await super().sleep(seconds)
        if self.at is not None and self.now >= self.at:
            self.stop()


@pytest.mark.parametrize("into", [2.0, 12.0, 30.0])
async def test_a_stop_during_the_forced_charge_has_everything_back_in_time(
    full_unit: MockModbusUnit, into: float
) -> None:
    """Before the write, in its settle and in its window: never a verdict."""
    full_unit.input[13022] = 400
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    clock = StoppingClock()

    def step(_fraction: float, label: str) -> None:
        if "forced charge at" in label and clock.at is None:
            clock.at = clock.now + into

    run = CapabilityTest(
        inverter, options=Options(restart=True), clock=clock, on_progress=step
    )
    clock.stop = run.request_stop

    outcome = await run.async_run()

    assert clock.at is not None, "the forced charge was reached"
    assert clock.now - clock.at < CORE_GIVES_S / 2
    assert not outcome.not_restored
    assert {a: w for a, w in full_unit.holding.items() if before.get(a, 0) != w} == {}
    assert outcome.restart is None
    (charge,) = outcome.effects
    assert (charge.check, charge.verdict, charge.detail) == (
        "forced charge",
        SKIPPED,
        STOPPED,
    )
