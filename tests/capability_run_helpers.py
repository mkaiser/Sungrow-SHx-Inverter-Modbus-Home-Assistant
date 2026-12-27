"""A capability test run against a stub inverter: the unit, the runner, the probes."""

from __future__ import annotations

from typing import Any

from modbus_connection import ServerDeviceFailureError
from modbus_connection.mock import MockModbusUnit

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import (
    PROBES,
    CapabilityTest,
    Options,
    Probe,
    Sample,
    Snapshot,
)

from .conftest import REFERENCE_FIRMWARE, FakeClock, encode_string

#: Protocol address of register 13087, the feed-in limitation switch.
EXPORT_MODE_ADDRESS = 13086

#: Protocol address of register 13074, the export power limit.
EXPORT_LIMIT_ADDRESS = 13073


CHARGE_POWER = "battery_max_charge_power"
CHARGE_ADDRESS = 33046


def runner(unit: MockModbusUnit, **options: Any) -> CapabilityTest:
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


def charge_probe() -> Probe:
    return next(row for row in PROBES if row.field == CHARGE_POWER)


def scripted(run: CapabilityTest, *windows: list[float]) -> None:
    """Make `_sample` return a fixed series, so no sky and no inverter is needed."""
    values = [value for window in windows for value in window]
    ordered = iter(values)

    async def sample() -> Any:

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


def same(after: dict[int, Any], before: dict[int, Any]) -> bool:
    """Whether every register holds what it held, unseeded ones included.

    The mock answers 0 for an address nothing has written, so a register the run
    restored to 0 gains a key without changing a value. Comparing the dicts
    would call that a difference; comparing what a read returns does not.
    """
    return all(
        after.get(address, 0) == before.get(address, 0)
        for address in set(after) | set(before)
    )


def firmware(unit: MockModbusUnit, *, multiplies: bool) -> None:
    """Make 13074 behave as a measured firmware does, range check included.

    Multiplied **before** the check where the firmware multiplies, refused
    with 0x04 out of its bounds, ignored while feed-in limitation is off --
    the three facts `export_scale` is built on, which the shared double
    leaves out.
    """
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


def states_firmware(unit: MockModbusUnit, name: str = REFERENCE_FIRMWARE) -> None:
    """Make the unit answer register 13250 with `name`.

    The reference firmware multiplies a word written to 13074, as the shared
    double does; "" is a firmware nobody measured.
    """
    for offset, word in enumerate(encode_string(name, 15)):
        unit.input[13249 + offset] = word


async def preflighted(unit: MockModbusUnit) -> CapabilityTest:
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()
    return run
