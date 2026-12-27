"""A control whose write fails part way, or races a capability test.

A control that writes several registers raises on the first one that fails
and undoes nothing, so what the earlier writes left has to show at once. And
between a control's check and its write lie Modbus round trips: a run that
took the hold meanwhile would get the owner's write inside its snapshot and
restore, which undoes it. So the refusals are asked again right before each
write (`WritingEntity._async_send`).
"""

from __future__ import annotations

from datetime import time
from typing import Any
from unittest.mock import patch

from modbus_connection import ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit
import pytest

from custom_components.sungrow_modbus.const import DOMAIN
from custom_components.sungrow_modbus.number import EXPORT_LIMIT_LEFT_CHANGED
from custom_components.sungrow_modbus.select import CHARGING
from custom_components.sungrow_modbus.write_owner import WriteOwner
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from sungrow_modbus.hybrid_inverter import ev_charger as ev, export_scale

from . import (
    test_ev_charger_entities as charger,
    test_ev_charger_window as window,
    test_export_limit_entity as limit,
    test_forced_charging as forced,
    test_sg_power_limit as sg,
)

LOST = ModbusTimeoutError("no answer")


def _take_hold(entry: Any) -> None:
    """Hold the entry's controls, as a run that starts does."""
    entry.runtime_data.write_owners.append(
        WriteOwner(by="a capability test", since=dt_util.utcnow())
    )


# -- a lost second write, per kind of entity ----------------------------------------


async def test_a_time_whose_minute_is_lost_shows_the_hour_that_went_through(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding.update(forced.SCHEDULE)
    entry = await forced._setup(hass, sungrow_unit)
    start = forced._entity(hass, "time", "forced_charging_start_1")
    assert hass.states.get(start).state == "02:00:00"
    sungrow_unit.fail_write(forced.START_1_MINUTE, LOST)

    with pytest.raises(HomeAssistantError) as raised:
        await hass.services.async_call(
            "time",
            "set_value",
            {"entity_id": start, "time": time(23, 45)},
            blocking=True,
        )

    assert raised.value.translation_key == "write_failed"
    # Read back at once, not at the next poll of a slow tier.
    assert hass.states.get(start).state == "23:00:00"
    assert entry.runtime_data.owner_writes, "the hour is the owner's write"


async def test_a_mode_whose_charging_word_is_lost_shows_the_new_mode(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    entry = await charger._setup(hass, sungrow_unit, mode=ev.FAST, charging=ev.ON)
    select = charger._entity_id(hass, "select", "ev_charger_mode")
    assert hass.states.get(select).state == "fast"
    sungrow_unit.fail_write(ev.CHARGING, LOST)

    with pytest.raises(HomeAssistantError) as raised:
        await charger._select(hass, "pv_surplus")

    assert raised.value.translation_key == "write_failed"
    assert hass.states.get(select).state == "pv_surplus"
    assert entry.runtime_data.owner_writes


async def test_an_sg_limit_whose_setting_is_lost_is_read_back_and_not_undone(
    hass: HomeAssistant,
) -> None:
    """The switch went on, the setting did not: shown, not retried, not reverted."""
    unit = sg._unit()
    unit.holding[sg.SWITCH] = 0x55
    entry = await sg._setup(hass, unit)
    write = unit.write_register
    reads: list[int] = []
    read = unit.read_holding_registers

    async def lose_the_setting(address: int, value: int) -> None:
        if address == sg.SETTING:
            raise LOST
        await write(address, value)

    async def counted(address: int, count: int) -> list[int]:
        reads.append(address)
        return await read(address, count)

    unit.write_register = lose_the_setting  # type: ignore[method-assign]
    unit.read_holding_registers = counted  # type: ignore[method-assign]
    with pytest.raises(HomeAssistantError) as raised:
        await sg._set(hass, 50)

    assert raised.value.translation_key == "write_failed"
    assert unit.written == [(sg.SWITCH, 0xAA)]
    assert unit.holding[sg.SETTING] == 1100
    assert reads, "the block is read back after the failure"
    assert entry.runtime_data.owner_writes


async def test_a_refused_first_write_reads_nothing_back(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A refusal has not landed: nothing is the owner's, nothing to show."""
    from modbus_connection import IllegalDataValueError

    sungrow_unit.holding.update(forced.SCHEDULE)
    entry = await forced._setup(hass, sungrow_unit)
    start = forced._entity(hass, "time", "forced_charging_start_1")
    sungrow_unit.fail_write(forced.START_1_HOUR, IllegalDataValueError())
    reads = len(sungrow_unit.read_events)

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            "time",
            "set_value",
            {"entity_id": start, "time": time(23, 45)},
            blocking=True,
        )

    assert len(sungrow_unit.read_events) == reads
    assert entry.runtime_data.owner_writes == {}


# -- another writer between the check and the write ---------------------------------


async def test_a_run_that_starts_between_two_writes_stops_the_second(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding.update(forced.SCHEDULE)
    entry = await forced._setup(hass, sungrow_unit)
    start = forced._entity(hass, "time", "forced_charging_start_1")
    sungrow_unit.on_write(lambda _event: _take_hold(entry))

    with pytest.raises(ServiceValidationError) as raised:
        await hass.services.async_call(
            "time",
            "set_value",
            {"entity_id": start, "time": time(23, 45)},
            blocking=True,
        )

    assert raised.value.translation_key == "test_has_link"
    assert sungrow_unit.holding[forced.START_1_HOUR] == 23
    assert sungrow_unit.holding[forced.START_1_MINUTE] == 0
    assert hass.states.get(start).state == "23:00:00"


async def test_a_run_that_starts_during_the_scale_probe_stops_the_export_limit(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    entry = await limit._setup(
        hass, sungrow_unit, held=10000, minimum=0, maximum=10000, mode=limit.ON
    )

    async def probe(*_args: Any, **_kwargs: Any) -> export_scale.Result:
        _take_hold(entry)
        return export_scale.Result(1, "stored as handed", held=10000, mode=limit.ON)

    with (
        patch.object(export_scale, "async_probe", probe),
        pytest.raises(ServiceValidationError) as raised,
    ):
        await limit._set(hass, 5000)

    assert raised.value.translation_key == "test_has_link"
    assert sungrow_unit.holding[limit.LIMIT] == 10000


async def test_a_run_that_starts_during_the_window_read_stops_the_window(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    window._hold(sungrow_unit, "16:30", "17:30")
    entry = await charger._setup(hass, sungrow_unit, mode=ev.USER_DEFINED)
    held = dict(sungrow_unit.holding)
    block = entry.runtime_data.coordinator_for("ev_charger").device.component(
        "ev_charger"
    )
    update = block.async_update

    async def read_then_hold() -> Any:
        result = await update()
        _take_hold(entry)
        return result

    with (
        patch.object(block, "async_update", read_then_hold),
        pytest.raises(ServiceValidationError) as raised,
    ):
        await window._set(hass, "ev_charger_window_end", "18:30:00")

    assert raised.value.translation_key == "test_has_link"
    assert sungrow_unit.holding == held


async def test_a_switch_off_between_the_mode_and_charging_is_not_written_over(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """`PARALLEL_UPDATES` serialises a platform, not the select and the switch."""
    entry = await charger._setup(hass, sungrow_unit, mode=ev.FAST, charging=ev.ON)
    writes: list[tuple[int, int]] = []

    def switched_off_meanwhile(event: Any) -> None:
        writes.append((event.address, event.values[0]))
        if event.address == ev.MODE:
            entry.runtime_data.held_off.add(CHARGING)

    sungrow_unit.on_write(switched_off_meanwhile)
    await charger._select(hass, "pv_surplus")

    # Fast to PV surplus is followed by charging on, where it was on.
    assert writes == [(ev.MODE, ev.PV_SURPLUS)]


# -- the write-scale probe leaving a register changed --------------------------------


async def test_a_probe_that_left_a_register_changed_raises_a_repair(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    entry = await limit._setup(
        hass, sungrow_unit, held=10000, minimum=0, maximum=10000, mode=limit.OFF
    )
    reason = "feed-in limitation could not be put back to 0x55"

    async def probe(*_args: Any, **_kwargs: Any) -> export_scale.Result:
        return export_scale.Result(
            None, reason, held=10000, wrote=9000, mode_lifted=True, left_changed=True
        )

    with (
        patch.object(export_scale, "async_probe", probe),
        pytest.raises(HomeAssistantError) as raised,
    ):
        await limit._set(hass, 5000)

    assert raised.value.translation_key == "write_failed"
    issue = ir.async_get(hass).async_get_issue(
        DOMAIN, f"{EXPORT_LIMIT_LEFT_CHANGED}_{entry.entry_id}"
    )
    assert issue is not None
    assert issue.translation_placeholders["reason"] == reason
    assert entry.runtime_data.owner_writes, "what the probe wrote is the owner's now"

    # A later probe that leaves nothing changed takes the repair away.
    async def clean(*_args: Any, **_kwargs: Any) -> export_scale.Result:
        return export_scale.Result(1, "stored as handed", held=10000, mode=limit.ON)

    with patch.object(export_scale, "async_probe", clean):
        await limit._set(hass, 5000)
    assert (
        ir.async_get(hass).async_get_issue(
            DOMAIN, f"{EXPORT_LIMIT_LEFT_CHANGED}_{entry.entry_id}"
        )
        is None
    )
