"""What a run may write, given what its snapshot holds, and what counts as back."""

from __future__ import annotations

import logging

from modbus_connection import (
    IllegalDataAddressError,
    ModbusConnectionError,
    ServerDeviceFailureError,
)
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import PROBES, CapabilityTest, Options, Snapshot
from sungrow_modbus.capability_test.probes import (
    EMS_FORCED,
    EMS_MODE,
    EXPORT_MODE,
    FORCE_CHARGE,
    MODE_ON,
)
from sungrow_modbus.capability_test.verdicts import (
    NO_SNAPSHOT,
    SCALE_UNKNOWN,
    TWO_ANSWERS,
    UNCHECKED,
)

from .capability_run_helpers import (
    CHARGE_ADDRESS,
    CHARGE_POWER,
    EXPORT_LIMIT_ADDRESS,
    EXPORT_MODE_ADDRESS,
    charge_probe,
    states_firmware,
)
from .conftest import FakeClock, preflighted_run as preflighted

EMS_ADDRESS = 13049

EXPORT = next(row for row in PROBES if row.field == "export_power_limit")


async def _left_out(
    unit: MockModbusUnit, field: str, **options: bool
) -> CapabilityTest:
    """Return a run whose snapshot could not take `field`."""
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, options=Options(**options), clock=FakeClock())
    await run._preflight()
    run.snapshot.without([field])
    run.snapshot.unreadable[field] = TWO_ANSWERS
    return run


async def test_feed_in_limitation_without_a_snapshot_is_never_switched_on(
    full_unit: MockModbusUnit,
) -> None:
    """13087 left out, 13074 not: the limit's readback may not lift the mode.

    Nothing would switch it off again, and no row would say so.
    """
    full_unit.holding[EXPORT_MODE_ADDRESS] = 0x55
    run = await _left_out(full_unit, EXPORT_MODE.field, enable_export_limit=True)

    await run._readback()
    await run._export_effect()
    await run.async_restore()

    assert full_unit.holding[EXPORT_MODE_ADDRESS] == 0x55


async def test_an_ems_mode_without_a_snapshot_is_never_set(
    full_unit: MockModbusUnit,
) -> None:
    """13050 left out: a forced charge would leave the house in forced mode."""
    full_unit.holding[EMS_ADDRESS] = 0
    run = await _left_out(full_unit, EMS_MODE.field)

    failure = await run._forced(FORCE_CHARGE, 1000.0)
    await run._unforce()
    await run.async_restore()

    assert failure == NO_SNAPSHOT
    assert full_unit.holding[EMS_ADDRESS] != EMS_FORCED
    assert full_unit.holding[EMS_ADDRESS] == 0


async def test_a_lost_read_is_not_a_register_that_is_back(
    full_unit: MockModbusUnit,
) -> None:
    """The library's last decoded value is from before the write.

    The upper-bound check writes by word and refreshes nothing, so with the
    link gone the component still shows the original.
    """
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    await run._write_word(charge_probe(), 900)
    full_unit.fail_read(CHARGE_ADDRESS, ModbusConnectionError("the link went away"))
    full_unit.fail_write(CHARGE_ADDRESS, ModbusConnectionError("the link went away"))

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert full_unit.holding[CHARGE_ADDRESS] == 900
    assert not row.restored
    assert run.code == 5


async def test_an_unknown_transport_gets_the_export_limit_at_its_factor_alone(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """None is not a cable: a multiplied raw word would read back from a cache."""
    full_unit.holding[EXPORT_LIMIT_ADDRESS] = 500
    full_unit.holding[EXPORT_MODE_ADDRESS] = MODE_ON
    run = await preflighted(full_unit)
    run.direct = None
    run.export_write_scale = 10
    cache = dict(full_unit.holding)

    async def read_holding_registers(address: int, count: int) -> list[int]:
        return [cache.get(address + offset, 0) for offset in range(count)]

    monkeypatch.setattr(full_unit, "read_holding_registers", read_holding_registers)
    await run._write(EXPORT, 600.0)
    assert full_unit.holding[EXPORT_LIMIT_ADDRESS] == 600

    await run.async_restore()

    assert full_unit.holding[EXPORT_LIMIT_ADDRESS] == 500


async def test_a_repair_through_a_dongle_knows_the_factor_the_run_measured(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The snapshot carries it: a restore on its own measured nothing."""
    full_unit.holding[EXPORT_LIMIT_ADDRESS] = 500
    run = await preflighted(full_unit)
    run.export_write_scale = 10
    run.snapshot.export_write_scale = 10
    await run._write(EXPORT, 600.0)
    saved = Snapshot.from_dict(run.snapshot.to_dict()).narrowed()

    repair = CapabilityTest(SungrowInverter(full_unit), clock=FakeClock())
    repair.direct = False
    repair._transport_checked = True
    restores = await repair.async_restore(saved)

    assert [row.restored for row in restores] == [True]
    assert full_unit.holding[EXPORT_LIMIT_ADDRESS] == 500


async def test_a_field_that_raises_does_not_take_the_rest_with_it(
    full_unit: MockModbusUnit,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Whatever one field raises, the others still go back, and it is logged."""
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    await run._write(charge_probe(), 400.0)
    await run._write(EMS_MODE, EMS_FORCED)
    plain = run._restore_one

    async def restore_one(probe, original, word=None, **kwargs):  # type: ignore[no-untyped-def]
        if probe.field == EMS_MODE.field:
            raise ValueError("cannot encode")
        return await plain(probe, original, word, **kwargs)

    monkeypatch.setattr(run, "_restore_one", restore_one)
    with caplog.at_level(logging.ERROR):
        restores = await run.async_restore()

    assert full_unit.holding[CHARGE_ADDRESS] == 500
    assert [row.field for row in restores if not row.restored] == [EMS_MODE.field]
    assert run.code == 5
    assert any(record.exc_info for record in caplog.records)


async def test_a_value_the_component_got_stale_is_two_answers(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The decoded value comes from a third read, the component's own block.

    Its first register is neither of the other two's, so a dongle can answer it
    from its copy while the word and the dump's block agree. The report and the
    restore's fallback both use that value.
    """
    full_unit.holding[CHARGE_ADDRESS] = 500
    full_unit.fail_read(6099, IllegalDataAddressError(message="a WiNet-S"))
    plain = full_unit.read_holding_registers

    async def read(address: int, count: int) -> list[int]:
        words = list(await plain(address, count))
        from sungrow_modbus.dump import BLOCK

        if count not in (1, BLOCK) and address <= CHARGE_ADDRESS < address + count:
            words[CHARGE_ADDRESS - address] = 0
        return words

    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    monkeypatch.setattr(full_unit, "read_holding_registers", read)
    run = CapabilityTest(inverter, clock=FakeClock())
    run._detect_transport = _dongle  # type: ignore[method-assign]
    await run._preflight()

    assert run.snapshot.unreadable.get(CHARGE_POWER) == TWO_ANSWERS


async def _dongle() -> bool:
    return False


@pytest.mark.parametrize(
    "error",
    [IllegalDataAddressError(message="no such block"), ModbusConnectionError("lost")],
)
async def test_a_dongle_value_no_block_confirms_is_never_written(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    """Two agreeing reads can be one made-up word, zero or not."""
    full_unit.holding[CHARGE_ADDRESS] = 500
    full_unit.fail_read(6099, IllegalDataAddressError(message="a WiNet-S"))
    plain = full_unit.read_holding_registers

    async def read(address: int, count: int) -> list[int]:
        from sungrow_modbus.dump import BLOCK

        if count == BLOCK and address <= CHARGE_ADDRESS < address + count:
            raise error
        return list(await plain(address, count))

    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    monkeypatch.setattr(full_unit, "read_holding_registers", read)
    run = CapabilityTest(inverter, clock=FakeClock())
    run._detect_transport = _dongle  # type: ignore[method-assign]
    await run._preflight()

    assert run.snapshot.unreadable.get(CHARGE_POWER) == UNCHECKED
    assert CHARGE_POWER not in run.snapshot.raw
    assert CHARGE_POWER not in [probe.field for probe in run.plan]
    assert any(UNCHECKED in note for note in run.unestablished)
    assert run.code == 3


async def test_a_busy_dongle_is_asked_for_the_block_again(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """0x04 through a busy WiNet-S is "ask me later", not "no such block"."""
    full_unit.holding[CHARGE_ADDRESS] = 500
    run = await preflighted(full_unit)
    plain = full_unit.read_holding_registers
    asked: list[int] = []

    async def read(address: int, count: int) -> list[int]:
        asked.append(address)
        if len(asked) == 1:
            raise ServerDeviceFailureError
        return list(await plain(address, count))

    monkeypatch.setattr(full_unit, "read_holding_registers", read)
    assert await run._block_word(charge_probe()) == 500
    assert len(asked) == 2


async def test_a_dongle_run_with_no_known_factor_leaves_the_export_limit_alone(
    full_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """At 500 W of 10 kW the scale probe has no safe word, so there is no factor.

    The snapshot's word written back would store 5000 W on a firmware that
    multiplies, taken without an exception and reported as restored.
    """
    full_unit.input[5621] = 0
    full_unit.input[5622] = 1000
    full_unit.holding[EXPORT_LIMIT_ADDRESS] = 500
    full_unit.holding[EXPORT_MODE_ADDRESS] = MODE_ON
    states_firmware(full_unit, "")
    run = await preflighted(full_unit)
    run.direct = False
    written: list[int] = []
    full_unit.on_write(lambda event: written.append(event.address))

    rows = await run._readback()
    await run._export_effect()
    restores = await run.async_restore()

    assert run.export_write_scale is None
    assert full_unit.holding[EXPORT_LIMIT_ADDRESS] == 500
    assert EXPORT_LIMIT_ADDRESS not in written
    assert next(r for r in rows if r.field == "export_power_limit").written is None
    assert all(row.restored for row in restores)


async def test_a_run_with_no_known_factor_does_not_test_a_limit_of_zero_either(
    full_unit: MockModbusUnit,
) -> None:
    """0 W goes back as 0 at any factor; the test value does not go out at one."""
    full_unit.input[5621] = 0
    full_unit.input[5622] = 1000
    full_unit.holding[EXPORT_LIMIT_ADDRESS] = 0
    full_unit.holding[EXPORT_MODE_ADDRESS] = MODE_ON
    states_firmware(full_unit, "")
    run = await preflighted(full_unit)
    run.direct = False

    rows = await run._readback()
    restores = await run.async_restore()

    assert run.export_write_scale is None
    row = next(r for r in rows if r.field == "export_power_limit")
    assert row.written is None
    assert SCALE_UNKNOWN in (row.detail or row.verdict)
    assert full_unit.holding[EXPORT_LIMIT_ADDRESS] == 0
    assert all(row.restored for row in restores)
