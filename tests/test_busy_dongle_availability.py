"""A busy dongle's "ask me later" does not take a control away.

Through a WiNet-S that other clients poll too, a read is now and then
answered 0x04 or 0x06 and a moment later answered in full. One such answer
on the fast holding block took every control on Omar's control dashboard
unavailable (`.wiki/wiki/queries/does-a-busy-winet-s-refuse-with-0x04.md`).
`TransitionLog` keeps a component's entities on their last value for
`UNSETTLED_POLLS` polls of such answers; any other failure takes them away at
once, and so does one before the component ever answered. On the hybrid
inverter, whose poll vouches that the link came back, a timeout of a block
that answered before is ridden out the same way (#826, `RIDDEN_OUT`).
"""

from __future__ import annotations

import logging
from unittest.mock import patch

from modbus_connection import (
    IllegalDataAddressError,
    ModbusConnectionError,
    ModbusError,
    ModbusTimeoutError,
    ServerDeviceBusyError,
    ServerDeviceFailureError,
)
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from custom_components.sungrow_modbus.coordinator import (
    RIDDEN_OUT,
    UNSETTLED_POLLS,
    TransitionLog,
)
from homeassistant.const import CONF_HOST, CONF_PORT, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from sungrow_modbus import UpdateReport

from .conftest import SERIAL

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

EMS = "select.sh10rt_ems_mode"
#: Protocol address of 13050, in the fast holding block.
EMS_ADDRESS = 13049
#: Power flow status (register 13001), bit 0: PV generating.
POWER_FLOW_ADDRESS = 13000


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


@pytest.mark.parametrize(
    "error", [ModbusTimeoutError("no answer"), ModbusConnectionError("reset")]
)
def test_silence_takes_the_component_away_where_nobody_vouches_for_the_link(
    error,
) -> None:
    """A battery or wallbox timing out may be the whole device gone."""
    log = _Log()
    log.poll({"block"}, {})
    log.poll(set(), {"block": error})
    assert not log.answering("block")


@pytest.mark.parametrize("error", [ModbusTimeoutError, ModbusConnectionError])
def test_silence_is_ridden_out_where_the_link_came_back(error) -> None:
    log = _Log()
    log.ridden_out = RIDDEN_OUT
    log.poll({"block"}, {})
    for _ in range(UNSETTLED_POLLS - 1):
        log.poll(set(), {"block": error("no answer")})
        assert log.answering("block")
    log.poll(set(), {"block": error("no answer")})
    assert not log.answering("block")


def test_an_answer_resets_the_count() -> None:
    log = _Log()
    log.poll({"block"}, {})
    for _ in range(3 * UNSETTLED_POLLS):
        log.poll(set(), {"block": ServerDeviceFailureError(message="exception 0x04")})
        log.poll({"block"}, {})
        assert log.answering("block")


def test_a_refusal_takes_the_component_away_at_once() -> None:
    log = _Log()
    log.poll({"block"}, {})
    log.poll(set(), {"block": IllegalDataAddressError(message="exception 0x02")})
    assert not log.answering("block")


def test_a_component_that_never_answered_is_not_answering() -> None:
    log = _Log()
    assert not log.answering("block")
    log.poll(set(), {"block": ServerDeviceFailureError(message="exception 0x04")})
    assert not log.answering("block")


def test_a_failure_carried_over_unasked_is_counted_once() -> None:
    """The wallbox carries its slow block's verdict through the fast polls."""
    log = _Log()
    log.poll({"slow"}, {})
    carried = ServerDeviceFailureError(message="exception 0x04")
    for _ in range(3 * UNSETTLED_POLLS):
        log.poll(set(), {"slow": carried})
    assert log.answering("slow")


@pytest.fixture
async def entry(hass: HomeAssistant, sungrow_unit: MockModbusUnit) -> MockConfigEntry:
    sungrow_unit.holding[EMS_ADDRESS] = 0  # self-consumption
    sungrow_unit.holding[13088] = 0xAA  # active power limitation on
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
    sungrow_unit.fail_read(EMS_ADDRESS, ServerDeviceFailureError())
    for _ in range(UNSETTLED_POLLS - 1):
        await _poll(hass, entry)
        assert hass.states.get(EMS).state == "self_consumption"
    await _poll(hass, entry)
    assert hass.states.get(EMS).state == STATE_UNAVAILABLE

    sungrow_unit.fail_read(EMS_ADDRESS, None)
    await _poll(hass, entry)
    assert hass.states.get(EMS).state == "self_consumption"


async def test_a_tier_of_one_block_keeps_its_values_through_a_busy_dongle(
    hass: HomeAssistant, entry: MockConfigEntry, sungrow_unit: MockModbusUnit
) -> None:
    """The realtime tier polls one block: its busy answer is the whole poll."""
    coordinator = entry.runtime_data.coordinator_for("realtime_input")
    power = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{SERIAL}_load_power"
    )
    assert power is not None
    before = hass.states.get(power).state
    assert before != STATE_UNAVAILABLE
    address = (
        coordinator.device.component("realtime_input")
        .resolved_fields["load_power"]
        .address
    )

    sungrow_unit.fail_read(address, ServerDeviceFailureError(), register_type="input")
    for _ in range(UNSETTLED_POLLS - 1):
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        assert hass.states.get(power).state == before
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(power).state == STATE_UNAVAILABLE


async def test_a_tier_of_one_block_rides_out_a_session_reset(
    hass: HomeAssistant, entry: MockConfigEntry, sungrow_unit: MockModbusUnit
) -> None:
    """#826: the realtime block timed out, the inverter answered 5000 after.

    Its values and the coordinator stay up for `UNSETTLED_POLLS` - 1 polls;
    no `no_block_answered`, no warning until it persists.
    """
    coordinator = entry.runtime_data.coordinator_for("realtime_input")
    power = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{SERIAL}_load_power"
    )
    assert power is not None
    before = hass.states.get(power).state
    assert before != STATE_UNAVAILABLE
    address = (
        coordinator.device.component("realtime_input")
        .resolved_fields["load_power"]
        .address
    )

    def time_out() -> None:
        # A fresh error each poll, as a real timeout is: the same object is
        # what a failure carried over unasked looks like.
        sungrow_unit.fail_read(
            address, ModbusTimeoutError("Response timeout"), register_type="input"
        )

    for _ in range(UNSETTLED_POLLS - 1):
        time_out()
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        assert coordinator.last_update_success
        assert hass.states.get(power).state == before
    time_out()
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(power).state == STATE_UNAVAILABLE

    sungrow_unit.fail_read(address, None, register_type="input")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(power).state == before


async def test_a_control_whose_block_is_refused_goes_at_once(
    hass: HomeAssistant, entry: MockConfigEntry, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.fail_read(EMS_ADDRESS, IllegalDataAddressError())
    await _poll(hass, entry)
    assert hass.states.get(EMS).state == STATE_UNAVAILABLE


async def test_a_flag_keeps_its_state_through_a_busy_dongle(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, entry: MockConfigEntry
) -> None:
    """As a sensor does: not unknown for a poll while it is available."""
    flag = er.async_get(hass).async_get_entity_id(
        "binary_sensor", DOMAIN, f"{SERIAL}_active_power_limitation_enabled"
    )
    assert flag is not None
    before = hass.states.get(flag).state
    assert before in ("on", "off")

    sungrow_unit.fail_read(EMS_ADDRESS, ServerDeviceFailureError())
    await _poll(hass, entry)
    assert hass.states.get(flag).state == before


async def test_a_delayed_flag_stands_while_a_diagnosis_pauses_polling(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, entry: MockConfigEntry
) -> None:
    """And a link lost in between starts its minute again."""
    sungrow_unit.input[POWER_FLOW_ADDRESS] = 0x01
    runtime = entry.runtime_data
    coordinator = runtime.coordinator_for(runtime.component_of("power_flow_status"))
    flag = er.async_get(hass).async_get_entity_id(
        "binary_sensor", DOMAIN, f"{SERIAL}_pv_generating_delay"
    )
    assert flag is not None
    start = hass.loop.time() + 10_000

    async def _poll_at(second: float) -> str:
        with patch.object(hass.loop, "time", return_value=start + second):
            await coordinator.async_refresh()
            await hass.async_block_till_done()
        return hass.states.get(flag).state

    await _poll_at(0)
    assert await _poll_at(61) == "on"
    runtime.polling_paused = True
    assert await _poll_at(70) == "on"
    runtime.polling_paused = False
    assert await _poll_at(80) == "on"

    with patch.object(
        coordinator, "_poll", side_effect=ModbusConnectionError("link lost")
    ):
        assert await _poll_at(90) == STATE_UNAVAILABLE
    assert await _poll_at(3600) == "off"
    assert await _poll_at(3661) == "on"
