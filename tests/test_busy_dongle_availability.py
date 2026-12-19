"""A busy dongle's "ask me later" does not take a control away.

Through a WiNet-S that other clients poll too, a read is now and then
answered 0x04 or 0x06 and a moment later answered in full. One such answer
on the fast holding block took every control on Omar's control dashboard
unavailable (`.wiki/wiki/queries/does-a-busy-winet-s-refuse-with-0x04.md`).
`TransitionLog` keeps a component's entities on their last value for
`UNSETTLED_POLLS` polls of such answers; any other failure takes them away at
once, and so does one before the component ever answered.
"""

from __future__ import annotations

import logging
from unittest.mock import patch

from modbus_connection import (
    IllegalDataAddressError,
    ModbusError,
    ServerDeviceBusyError,
    ServerDeviceFailureError,
)
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from custom_components.sungrow_modbus.coordinator import UNSETTLED_POLLS, TransitionLog
from homeassistant.const import CONF_HOST, CONF_PORT, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from sungrow_modbus import UpdateReport

from .conftest import SERIAL

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

EMS = "select.sh10rt_ems_mode"
#: Protocol address of 13050, in the fast holding block.
EMS_ADDRESS = 13049


class _Log(TransitionLog):
    def __init__(self) -> None:
        self.name = "test"
        self.logger = logging.getLogger(__name__)
        self._init_transitions()

    def poll(self, updated: set[str], failed: dict[str, ModbusError]) -> None:
        self._log_transitions(UpdateReport(frozenset(updated), failed))


@pytest.mark.parametrize("error", [ServerDeviceFailureError, ServerDeviceBusyError])
def test_an_unsettled_answer_keeps_the_component_for_a_few_polls(error) -> None:
    log = _Log()
    log.poll({"block"}, {})
    for _ in range(UNSETTLED_POLLS - 1):
        log.poll(set(), {"block": error("exception")})
        assert log.answering("block")
    log.poll(set(), {"block": error("exception")})
    assert not log.answering("block")
    log.poll({"block"}, {})
    assert log.answering("block")


def test_an_answer_resets_the_count() -> None:
    log = _Log()
    log.poll({"block"}, {})
    for _ in range(3 * UNSETTLED_POLLS):
        log.poll(set(), {"block": ServerDeviceFailureError("exception 0x04")})
        log.poll({"block"}, {})
        assert log.answering("block")


def test_a_refusal_takes_the_component_away_at_once() -> None:
    log = _Log()
    log.poll({"block"}, {})
    log.poll(set(), {"block": IllegalDataAddressError("exception 0x02")})
    assert not log.answering("block")


def test_a_component_that_never_answered_is_not_answering() -> None:
    log = _Log()
    assert not log.answering("block")
    log.poll(set(), {"block": ServerDeviceFailureError("exception 0x04")})
    assert not log.answering("block")


def test_a_failure_carried_over_unasked_is_counted_once() -> None:
    """The wallbox carries its slow block's verdict through the fast polls."""
    log = _Log()
    log.poll({"slow"}, {})
    carried = ServerDeviceFailureError("exception 0x04")
    for _ in range(3 * UNSETTLED_POLLS):
        log.poll(set(), {"slow": carried})
    assert log.answering("slow")


@pytest.fixture
async def entry(hass: HomeAssistant, sungrow_unit: MockModbusUnit) -> MockConfigEntry:
    sungrow_unit.holding[EMS_ADDRESS] = 0  # self-consumption
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def _poll(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await entry.runtime_data.coordinator_for("fast_holding").async_refresh()
    await hass.async_block_till_done()


async def test_a_control_keeps_its_value_through_a_busy_dongle(
    hass: HomeAssistant, entry: MockConfigEntry, sungrow_unit: MockModbusUnit
) -> None:
    assert hass.states.get(EMS).state == "self_consumption"
    sungrow_unit.fail_read(EMS_ADDRESS, ServerDeviceFailureError(4))
    for _ in range(UNSETTLED_POLLS - 1):
        await _poll(hass, entry)
        assert hass.states.get(EMS).state == "self_consumption"
    await _poll(hass, entry)
    assert hass.states.get(EMS).state == STATE_UNAVAILABLE

    sungrow_unit.fail_read(EMS_ADDRESS, None)
    await _poll(hass, entry)
    assert hass.states.get(EMS).state == "self_consumption"


async def test_a_control_whose_block_is_refused_goes_at_once(
    hass: HomeAssistant, entry: MockConfigEntry, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.fail_read(EMS_ADDRESS, IllegalDataAddressError(2))
    await _poll(hass, entry)
    assert hass.states.get(EMS).state == STATE_UNAVAILABLE
