"""The forced-charging schedule, registers 33208-33219 in V1.1.16 (#785).

An enable flag, weekdays or every day, and two windows of a start and an end
time with a target state of charge each. Each time is two registers, an hour
and a minute, shown as one `time` entity, so the test that matters most is
that setting one writes both and nothing else.

The controls exist only on firmware where a window was watched
(`FORCED_CHARGING_CONTROL`): every SH-T and an SH-RS refuse the writes while
the app sets the same registers, so there the schedule is read only.
"""

from __future__ import annotations

from datetime import time
from typing import Any
from unittest.mock import patch

from modbus_connection import ServerDeviceFailureError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_CAPABILITY_TEST_EXPORT,
    CONF_CAPABILITY_TEST_PV_CUT,
    CONF_CAPABILITY_TEST_RESTART,
    CONF_UNIT_ID,
    DOMAIN,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from sungrow_modbus.hybrid_inverter import capabilities
from sungrow_modbus.hybrid_inverter.capabilities import (
    ABSENT_IN,
    Capability,
    Family,
    resolve,
)

from .conftest import SERIAL, encode_string

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

#: Protocol addresses, one below the registers: 33208 is at 33207.
ENABLE = 33207
DAYS = 33208
START_1_HOUR, START_1_MINUTE, END_1_HOUR, END_1_MINUTE, TARGET_1 = range(33209, 33214)
START_2_HOUR = 33214
#: Protocol address of 13250, the firmware string the control is granted by.
INVERTER_FIRMWARE_ADDRESS = 13249
FIRMWARE = "SAPPHIRE-H_B001.V000.P023"
PEARL = "PEARL-H_B000.V000.P067"

#: Off, every day, one window 02:00-05:00 to 80 %, the second unused.
SCHEDULE: dict[int, int] = {
    ENABLE: 0x55,
    DAYS: 1,
    START_1_HOUR: 2,
    START_1_MINUTE: 0,
    END_1_HOUR: 5,
    END_1_MINUTE: 0,
    TARGET_1: 80,
    **dict.fromkeys(range(33214, 33219), 0),
}


async def _setup(
    hass: HomeAssistant, unit: MockModbusUnit, firmware: str = FIRMWARE
) -> MockConfigEntry:
    unit.input[INVERTER_FIRMWARE_ADDRESS] = encode_string(firmware, 15)
    options: dict[str, Any] = {
        CONF_CAPABILITY_TEST_RESTART: False,
        CONF_CAPABILITY_TEST_EXPORT: False,
        CONF_CAPABILITY_TEST_PV_CUT: False,
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        data=ENTRY_DATA,
        options=options,
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


def _entity(hass: HomeAssistant, domain: str, key: str) -> str | None:
    return er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{SERIAL}_{key}")


async def test_the_schedule_reads_as_times_a_switch_a_select_and_targets(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding.update(SCHEDULE)
    await _setup(hass, sungrow_unit)

    switch = _entity(hass, "switch", "forced_charging_schedule")
    assert switch is not None
    assert hass.states.get(switch).state == "off"
    days = _entity(hass, "select", "forced_charging_days")
    assert days is not None
    assert hass.states.get(days).state == "every_day"
    start = _entity(hass, "time", "forced_charging_start_1")
    end = _entity(hass, "time", "forced_charging_end_1")
    assert start is not None and end is not None
    assert hass.states.get(start).state == "02:00:00"
    assert hass.states.get(end).state == "05:00:00"
    target = _entity(hass, "number", "forced_charging_target_soc_1")
    assert target is not None
    assert float(hass.states.get(target).state) == 80


async def test_the_schedule_is_the_inverters_behind_a_dongle(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A WiNet-S answers a read starting on 33208 or later with its own copy.

    At bar12 the cable held 13:25-13:50, 59 %, and the dongle showed zeros.
    """
    sungrow_unit.holding.update(
        SCHEDULE
        | dict(
            zip(range(START_1_HOUR, TARGET_1 + 1), (13, 25, 13, 50, 59), strict=True)
        )
    )
    through = sungrow_unit.read_holding_registers

    async def by_first_register(address: int, count: int) -> list[int]:
        words = list(await through(address, count))
        if address not in SCHEDULE:
            return words
        # The switch and the days came back right; the windows did not.
        return [
            word if address + offset < START_1_HOUR else 0
            for offset, word in enumerate(words)
        ]

    monkeypatch.setattr(sungrow_unit, "read_holding_registers", by_first_register)
    await _setup(hass, sungrow_unit)

    shown = {
        key: hass.states.get(_entity(hass, domain, key) or "").state
        for domain, key in (
            ("time", "forced_charging_start_1"),
            ("time", "forced_charging_end_1"),
            ("number", "forced_charging_target_soc_1"),
        )
    }
    assert shown == {
        "forced_charging_start_1": "13:25:00",
        "forced_charging_end_1": "13:50:00",
        "forced_charging_target_soc_1": "59.0",
    }


async def test_setting_a_time_writes_its_hour_and_its_minute(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding.update(SCHEDULE)
    await _setup(hass, sungrow_unit)
    start = _entity(hass, "time", "forced_charging_start_1")
    assert start is not None

    await hass.services.async_call(
        "time",
        "set_value",
        {"entity_id": start, "time": time(23, 45)},
        blocking=True,
    )

    assert sungrow_unit.holding[START_1_HOUR] == 23
    assert sungrow_unit.holding[START_1_MINUTE] == 45
    # The window's other end, and the other window, are untouched.
    assert sungrow_unit.holding[END_1_HOUR] == 5
    assert sungrow_unit.holding[START_2_HOUR] == 0
    assert hass.states.get(start).state == "23:45:00"


async def test_a_refused_minute_leaves_the_hour_the_owners_in_a_leftover(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The hour went through, so a capability test's leftover must not put it back.

    The minute did not, so it stays in the leftover for the repair.
    """
    from custom_components.sungrow_modbus.capability_test import _store, async_leftover

    sungrow_unit.holding.update(SCHEDULE)
    entry = await _setup(hass, sungrow_unit)
    hour, minute = "forced_charging_start_1_hour", "forced_charging_start_1_minute"
    await _store(hass, entry).async_save(
        {
            "taken_at": 1.0,
            "values": {hour: 2.0, minute: 0.0},
            "raw": {hour: 2, minute: 0},
            "bounds": {},
            "unreadable": {},
            "battery_ceiling": 5000,
            "stopped_at": None,
            "touched": [hour, minute],
        }
    )
    start = _entity(hass, "time", "forced_charging_start_1")
    assert start is not None
    real_write = sungrow_unit.write_register

    async def minute_refused(address: int, value: int) -> Any:
        if address == START_1_MINUTE:
            raise ServerDeviceFailureError(message="server device failure")
        return await real_write(address, value)

    with (
        patch.object(sungrow_unit, "write_register", minute_refused),
        pytest.raises(HomeAssistantError),
    ):
        await hass.services.async_call(
            "time",
            "set_value",
            {"entity_id": start, "time": time(23, 45)},
            blocking=True,
        )

    assert sungrow_unit.holding[START_1_HOUR] == 23
    snapshot = await async_leftover(hass, entry)
    assert snapshot is not None
    assert set(snapshot.values) == {minute}


async def test_turning_the_schedule_on_writes_the_enable_code(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding.update(SCHEDULE)
    await _setup(hass, sungrow_unit)
    switch = _entity(hass, "switch", "forced_charging_schedule")
    assert switch is not None

    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": switch}, blocking=True
    )

    assert sungrow_unit.holding[ENABLE] == 0xAA


async def test_an_hour_that_is_not_one_is_not_shown_as_a_time(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The specification gives 0-23; anything else is unknown, not a guess."""
    sungrow_unit.holding.update({**SCHEDULE, END_1_HOUR: 24})
    await _setup(hass, sungrow_unit)
    end = _entity(hass, "time", "forced_charging_end_1")
    assert end is not None
    assert hass.states.get(end).state == "unknown"


async def test_an_inverter_without_it_gets_none_of_it(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Unseeded, the enable reads 0, which no Sungrow mode register holds."""
    await _setup(hass, sungrow_unit)

    assert _entity(hass, "switch", "forced_charging_schedule") is None
    assert _entity(hass, "time", "forced_charging_start_1") is None
    assert _entity(hass, "number", "forced_charging_target_soc_1") is None
    assert _entity(hass, "sensor", "forced_charging_window_1") is None
    assert _entity(hass, "binary_sensor", "forced_charging_enabled") is None


def test_only_a_watched_window_grants_the_controls() -> None:
    assert capabilities.CONFIRMED_ON_FIRMWARE[Capability.FORCED_CHARGING_CONTROL] == (
        frozenset(
            {
                # JP's SH10RT-V112, known by 2582 alone (2026-12-27).
                "SAPPHIRE-H_01011.51.04",
                "SAPPHIRE-H_B001.V000.P020",
                "SAPPHIRE-H_B001.V000.P022",
                FIRMWARE,
            }
        )
    )
    answered = frozenset({Capability.FORCED_CHARGING})
    assert Capability.FORCED_CHARGING_CONTROL in resolve(1, answered, FIRMWARE)
    assert Capability.FORCED_CHARGING_CONTROL not in resolve(1, frozenset(), FIRMWARE)
    assert Capability.FORCED_CHARGING_CONTROL not in resolve(1, answered, PEARL)


async def test_the_schedule_reads_as_sensors_wherever_it_answers(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding.update({**SCHEDULE, ENABLE: 0xAA})
    await _setup(hass, sungrow_unit, PEARL)

    shown = {}
    for domain, key in (
        ("binary_sensor", "forced_charging_enabled"),
        ("binary_sensor", "forced_charging_every_day"),
        ("sensor", "forced_charging_window_1"),
        ("sensor", "forced_charging_window_1_target"),
        ("sensor", "forced_charging_window_2"),
    ):
        entity_id = _entity(hass, domain, key)
        assert entity_id is not None, key
        shown[key] = hass.states.get(entity_id).state
    assert shown == {
        "forced_charging_enabled": "on",
        "forced_charging_every_day": "on",
        "forced_charging_window_1": "02:00-05:00",
        "forced_charging_window_1_target": "80",
        "forced_charging_window_2": "00:00-00:00",
    }


async def test_firmware_that_refuses_the_writes_gets_no_control(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Mike Grant's P067 refused the days and the start hour by 0x06 and 0x10 (#786)."""
    sungrow_unit.holding.update(SCHEDULE)
    await _setup(hass, sungrow_unit, PEARL)

    assert _entity(hass, "switch", "forced_charging_schedule") is None
    assert _entity(hass, "select", "forced_charging_days") is None
    assert _entity(hass, "time", "forced_charging_start_1") is None
    assert _entity(hass, "number", "forced_charging_target_soc_1") is None


def test_the_specifications_exclusions_are_recorded() -> None:
    """V1.1.17: "MG5-12RL and SH3-10RL and MG10-25TL are not supported"."""
    assert ABSENT_IN[Capability.FORCED_CHARGING] == {
        Family.MG,
        Family.RL,
        Family.CX,
        Family.TL,
    }
