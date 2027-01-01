"""An inverter entry tests the wallbox behind its own dongle, at the inverter.

Where a wallbox answers only behind the inverter's WiNet-S (an AC011E-01 with
no Modbus at its own address, #828), no wallbox entry can be made, so the
inverter entry runs the managed test itself: with its own leave, the
experimental *Wallbox test* among its allowed tests, writing only its own EV
charger block and reading the wallbox at the dongle's unit for what the car
does. Never the wallbox's own registers, and never a standalone check.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import (
    diagnosis_settings,
    wallbox_capability_test as wbt,
)
from custom_components.sungrow_modbus.const import (
    CONF_CAPABILITY_TEST_WALLBOX,
    CONF_WALLBOX_MAX_AMPS,
    CONF_WALLBOX_STANDALONE,
    DOMAIN,
)
from custom_components.sungrow_modbus.repairs import wallbox_issue_id
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from sungrow_modbus.hybrid_inverter import ev_charger as ev
from sungrow_modbus.wallbox import capability_test as wct, managed_test as mt

from .conftest import InstantClock
from .one_device_helpers import Units, inverter_entry, set_up_entries

#: The inverter's block as gerd's read: charging on, fast charge, 16 A.
BLOCK = [ev.ON, ev.FAST, 0, 0, 0, 160, 0, 0, 0, 0, ev.OFF]

LEAVE = {CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10}


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pass every wait at once."""
    monkeypatch.setattr(mt, "RealClock", InstantClock)
    monkeypatch.setattr(wct, "RealClock", InstantClock)


def _house(sungrow_unit: MockModbusUnit) -> Units:
    """Return the inverter with its block, and a car charging at 10 A behind it."""
    units = Units(sungrow_unit)
    for offset, word in enumerate(BLOCK):
        sungrow_unit.holding[ev.CHARGING + offset] = word
    units.dongle.input[wct.RATED_CURRENT] = 160
    units.dongle.input[wct.CHARGING_STATUS_ADDRESS] = 3
    for address in (wct.PHASE_A_CURRENT, wct.PHASE_B_CURRENT, wct.PHASE_C_CURRENT):
        units.dongle.input[address] = 100
    return units


async def _inverter(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, **options: Any
) -> tuple[Units, MockConfigEntry]:
    units = _house(sungrow_unit)
    entry = inverter_entry(hass, **options)
    await set_up_entries(hass, units, entry)
    assert entry.runtime_data.wallbox is not None
    return units, entry


async def _run(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    runner = entry.runtime_data.diagnosis
    assert runner.async_start_wallbox()
    assert runner._task is not None
    await runner._task
    await hass.async_block_till_done()


async def test_the_switch_is_offered_only_with_a_wallbox_behind_the_dongle(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    _units, entry = await _inverter(hass, sungrow_unit)

    tests = diagnosis_settings.parts(entry)[diagnosis_settings.TESTS]
    assert CONF_CAPABILITY_TEST_WALLBOX in tests
    assert CONF_WALLBOX_MAX_AMPS in tests
    # Behind the inverter's dongle is on its bus: never declared standalone.
    assert CONF_WALLBOX_STANDALONE not in tests
    off = diagnosis_settings.switched_off(entry)
    assert {"key": CONF_CAPABILITY_TEST_WALLBOX, "experimental": True} in off


async def test_saving_the_wallbox_leave_does_not_reload(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Read when a run starts, as every allowed test is: no reload for it.

    A reload would end a collection between two runs, and the dashboard saves
    the leave and the cap on this entry as it saves the inverter's tests.
    """
    _units, entry = await _inverter(hass, sungrow_unit)
    runtime = entry.runtime_data

    options = diagnosis_settings.changed(entry, diagnosis_settings.TESTS, LEAVE)
    hass.config_entries.async_update_entry(entry, options=options)
    await hass.async_block_till_done()

    assert wbt.consented(entry)
    assert entry.runtime_data is runtime


async def test_no_switch_without_a_wallbox(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    units = Units(sungrow_unit)
    units.dongle = units.empty
    entry = inverter_entry(hass, **LEAVE)
    await set_up_entries(hass, units, entry)

    assert entry.runtime_data.wallbox is None
    tests = diagnosis_settings.parts(entry)[diagnosis_settings.TESTS]
    assert CONF_CAPABILITY_TEST_WALLBOX not in tests
    assert not wbt.consented(entry)


async def test_without_leave_nothing_is_written(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    units, entry = await _inverter(hass, sungrow_unit)

    assert not wbt.consented(entry)
    assert not any(wbt.check_options(entry, hass).values())
    assert not entry.runtime_data.diagnosis.async_start_wallbox()
    assert [units.inverter.holding[ev.CHARGING + i] for i in range(11)] == BLOCK


async def test_with_leave_the_entry_is_its_own_manager_with_managed_checks_only(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    _units, entry = await _inverter(
        hass, sungrow_unit, **LEAVE, **{CONF_WALLBOX_STANDALONE: True}
    )

    assert wbt.managing_entry(hass, entry) is entry
    options = wbt.check_options(entry, hass)
    assert {name for name, on in options.items() if on} == {"managed", "start_stop"}
    runner = entry.runtime_data.diagnosis
    names = {name for name, _need in runner.wallbox_awaited()}
    assert names == {"user current", "floor", "start/stop"}
    # A car charges: an extended run takes the wallbox part after part B.
    assert set(runner.wallbox_due()) == names


async def test_a_run_writes_only_the_inverter_and_puts_it_back(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    units, entry = await _inverter(hass, sungrow_unit, **LEAVE)
    inverter_writes: list[tuple[int, int, bool]] = []
    wallbox_writes: list[tuple[int, int]] = []
    real_inverter = units.inverter.write_register
    real_wallbox = units.dongle.write_register

    async def on_inverter(address: int, value: int) -> Any:
        inverter_writes.append((address, value, entry.runtime_data.polling_paused))
        return await real_inverter(address, value)

    async def on_wallbox(address: int, value: int) -> Any:
        wallbox_writes.append((address, value))
        return await real_wallbox(address, value)

    with (
        patch.object(units.inverter, "write_register", on_inverter),
        patch.object(units.dongle, "write_register", on_wallbox),
    ):
        await _run(hass, entry)

    assert wallbox_writes == []
    assert inverter_writes[0][:2] == (ev.MODE, ev.USER_DEFINED)
    assert all(paused for *_w, paused in inverter_writes)
    assert {address for address, *_rest in inverter_writes} <= {
        ev.CHARGING,
        ev.MODE,
        ev.USER_CURRENT,
    }
    assert [units.inverter.holding[ev.CHARGING + i] for i in range(11)] == BLOCK
    assert not entry.runtime_data.polling_paused
    assert await wbt.async_leftover(hass, entry) is None

    runs = await wbt.async_ledger_runs(
        hass, entry, wbt.firmware_of(entry.runtime_data.wallbox.device)
    )
    assert runs[-1]["transport"] == "inverter"
    checks = entry.runtime_data.diagnosis._wallbox_folded["checks"]
    assert checks["user current"]["verdict"] == mt.CONFIRMED
    assert "output current" not in checks


async def test_a_leftover_is_a_repair_at_setup_and_put_back_first(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    units = _house(sungrow_unit)
    # A run that died in user-defined mode at 6 A.
    units.inverter.holding[ev.MODE] = ev.USER_DEFINED
    units.inverter.holding[ev.USER_CURRENT] = 60
    entry = inverter_entry(hass, **LEAVE)
    await wbt.snapshot_store(hass, entry).async_save(
        {
            "raw": {
                str(ev.CHARGING): ev.ON,
                str(ev.MODE): ev.FAST,
                str(ev.USER_CURRENT): 160,
            },
            "touched": [ev.MODE, ev.USER_CURRENT],
            "managed": True,
            "charging_at_start": True,
        }
    )
    await set_up_entries(hass, units, entry)

    # Reported, not written, at setup.
    assert ir.async_get(hass).async_get_issue(DOMAIN, wallbox_issue_id(entry))
    assert units.inverter.holding[ev.MODE] == ev.USER_DEFINED

    await _run(hass, entry)

    assert [units.inverter.holding[ev.CHARGING + i] for i in range(11)] == BLOCK
    assert await wbt.async_leftover(hass, entry) is None
    assert not ir.async_get(hass).async_get_issue(DOMAIN, wallbox_issue_id(entry))
