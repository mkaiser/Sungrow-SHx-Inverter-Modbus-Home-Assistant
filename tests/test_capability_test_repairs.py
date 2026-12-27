"""The repair that puts back what an interrupted capability test left behind.

This is the only path by which the integration writes a register outside an
explicit user action, and it stays inside that rule because confirming the
repair *is* the action. So what these tests pin is mostly about restraint:
setup raises the issue and does not fix it, the flow writes only once somebody
has confirmed, and a failure leaves the issue standing rather than quietly
marking the job done.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from modbus_connection import (
    ModbusConnectionError,
    ModbusTimeoutError,
    ServerDeviceFailureError,
)
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.capability_test import (
    CapabilityTestRunner,
    _store,
    async_keep_unrestored,
    async_leftover,
    async_watch_stopped,
)
from custom_components.sungrow_modbus.const import (
    CONF_CAPABILITY_TEST_RESTART,
    CONF_MODE,
    CONF_UNIT_ID,
    DOMAIN,
    MODE_DIAGNOSTICS,
)
from custom_components.sungrow_modbus.repairs import async_create_fix_flow, issue_id
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from sungrow_modbus.capability_test import RestoreResult, Snapshot, base

from .capability_test_helpers import setup_capability_entry
from .conftest import SERIAL, InstantClock

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

#: A minimum state of charge of 3 % is what the procedure writes, and 10 % is a
#: plausible thing for it to have been before. Left behind, this is a battery
#: that will discharge seven percent further than its owner asked it to.
LEFTOVER = {
    "taken_at": 1.0,
    "values": {"battery_min_soc": 10.0},
    "raw": {"battery_min_soc": 100},
    "bounds": {},
    "unreadable": {},
    "battery_ceiling": 5000,
    "stopped_at": None,
}


@pytest.fixture
def ready_unit(sungrow_unit: MockModbusUnit) -> MockModbusUnit:
    """Return a running inverter holding the test's value rather than its own."""
    sungrow_unit.input[12999] = 0x0000
    sungrow_unit.holding[13058] = 30  # 3.0 %, which is what a run would have left
    return sungrow_unit


async def _setup(hass: HomeAssistant, unit: MockModbusUnit) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, CONF_MODE: MODE_DIAGNOSTICS},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def _with_leftover(
    hass: HomeAssistant, unit: MockModbusUnit, **overrides: Any
) -> MockConfigEntry:
    entry = await _setup(hass, unit)
    await _store(hass, entry).async_save({**LEFTOVER, **overrides})
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def test_setup_raises_the_issue_and_writes_nothing(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The rule is that setup never writes a register, and it holds here too.

    Fixing this automatically would have been easy and would have been wrong:
    a Home Assistant restart is not somebody asking for their inverter to be
    written to.
    """
    entry = await _with_leftover(hass, ready_unit)

    assert ready_unit.holding[13058] == 30  # still the test's value
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))
    assert issue is not None
    assert issue.severity == ir.IssueSeverity.WARNING


async def test_a_leftover_whose_run_moved_nothing_is_dropped(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Saved before the first write, and nothing moved: no leftover at all.

    Kept, it raised a repair with nothing to put back, a confirm that left
    the store, and every later run refused for good.
    """
    entry = await _with_leftover(hass, ready_unit, touched=[], moved=[])

    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None
    assert await async_leftover(hass, entry) is None
    assert await _store(hass, entry).async_load() is None


async def test_confirming_the_repair_puts_the_value_back(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """One confirmation, one write, and a read afterwards to prove it took."""
    entry = await _with_leftover(hass, ready_unit)
    flow = await async_create_fix_flow(
        hass, issue_id(entry), {"entry_id": entry.entry_id}
    )
    flow.hass = hass

    await flow.async_step_init()
    result = await flow.async_step_confirm({})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert ready_unit.holding[13058] == 100  # 10.0 %, the owner's value
    assert await async_leftover(hass, entry) is None
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None


async def test_the_form_names_every_register_before_anything_is_written(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Somebody confirming this is entitled to know what they are confirming."""
    entry = await _with_leftover(hass, ready_unit)
    flow = await async_create_fix_flow(
        hass, issue_id(entry), {"entry_id": entry.entry_id}
    )
    flow.hass = hass

    result = await flow.async_step_confirm()

    assert result["type"] is FlowResultType.FORM
    assert "battery_min_soc" in result["description_placeholders"]["registers"]
    assert ready_unit.holding[13058] == 30  # nothing written by showing the form


async def test_a_write_that_does_not_land_leaves_the_repair_standing(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The commonest cause is the one that caused the leftovers in the first place.

    Something else polling the inverter, or the inverter unreachable -- both
    things the owner can act on and this cannot. Marking the job done would
    hide a register that is still wrong.
    """
    entry = await _with_leftover(hass, ready_unit)
    ready_unit.fail_write(13058, ModbusConnectionError("the link went away"))
    flow = await async_create_fix_flow(
        hass, issue_id(entry), {"entry_id": entry.entry_id}
    )
    flow.hass = hass

    result = await flow.async_step_confirm({})

    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "not_restored"
    assert "battery_min_soc" in result["description_placeholders"]["registers"]
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is not None
    assert await async_leftover(hass, entry) is not None


async def test_a_run_that_stopped_the_inverter_says_so_first(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The one consequence that costs generation rather than accuracy.

    A different issue key, so the title leads with the inverter rather than
    with a list of registers. It is the rarer case and the more expensive one.
    """
    ready_unit.input[12999] = 0x0008  # standby: it really is stopped

    entry = await _with_leftover(hass, ready_unit, stopped_at=1.0)

    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))
    assert issue is not None
    assert issue.translation_key == "capability_test_left_stopped"


async def test_fixing_that_one_starts_the_inverter_before_it_writes(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Start the inverter first: a stopped one may not be listening."""

    def obey(event: Any) -> None:
        if event.address == 12999:
            ready_unit.input[12999] = 0x0000 if event.values[0] == 0xCF else 0x0008

    ready_unit.input[12999] = 0x0008
    ready_unit.on_write(obey)
    entry = await _with_leftover(hass, ready_unit, stopped_at=1.0)
    flow = await async_create_fix_flow(
        hass, issue_id(entry), {"entry_id": entry.entry_id}
    )
    flow.hass = hass

    result = await flow.async_step_confirm({})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert ready_unit.input[12999] == 0x0000  # running again
    assert ready_unit.holding[13058] == 100


async def test_an_already_tidy_entry_offers_a_plain_confirmation(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Put back by a later run, or by hand. Confirming then just clears it."""
    from homeassistant.components.repairs import ConfirmRepairFlow

    entry = await _setup(hass, ready_unit)

    flow = await async_create_fix_flow(
        hass, issue_id(entry), {"entry_id": entry.entry_id}
    )

    assert isinstance(flow, ConfirmRepairFlow)


#: Two settings the run moved, and one it only gave back its own word.
LOGGED = {
    **LEFTOVER,
    "values": {"battery_min_soc": 10.0, "battery_max_soc": 90.0, "backup_mode_raw": 85},
    "raw": {"battery_min_soc": 100, "battery_max_soc": 900, "backup_mode_raw": 85},
    "touched": ["battery_min_soc", "battery_max_soc", "backup_mode_raw"],
    "moved": ["battery_min_soc", "battery_max_soc"],
}
MAX_SOC = 13057  # holding 13058


async def _flow(hass: HomeAssistant, entry: MockConfigEntry) -> Any:
    flow = await async_create_fix_flow(
        hass, issue_id(entry), {"entry_id": entry.entry_id}
    )
    flow.hass = hass
    return flow


async def test_the_repair_lists_only_what_the_run_may_still_have_changed(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A setting only ever given back its own word is not the repair's."""
    ready_unit.holding[MAX_SOC] = 950
    entry = await _with_leftover(hass, ready_unit, **LOGGED)
    flow = await _flow(hass, entry)

    result = await flow.async_step_confirm()

    registers = result["description_placeholders"]["registers"]
    assert "battery_min_soc" in registers
    assert "battery_max_soc" in registers
    assert "backup_mode_raw" not in registers


async def test_what_went_back_leaves_the_leftover_and_the_rest_is_offered(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """One setting refused: only it stays, and pressing again tries only it."""
    ready_unit.holding[MAX_SOC] = 950
    ready_unit.fail_write(13058, ServerDeviceFailureError(message="exception 0x04"))
    entry = await _with_leftover(hass, ready_unit, **LOGGED)
    flow = await _flow(hass, entry)

    result = await flow.async_step_confirm({})

    assert result["type"] is FlowResultType.MENU
    assert ready_unit.holding[MAX_SOC] == 900  # put back
    leftover = await async_leftover(hass, entry)
    assert leftover is not None
    assert list(leftover.values) == ["battery_min_soc"]
    writes: list[int] = []
    ready_unit.on_write(lambda event: writes.append(event.address))

    again = await flow.async_step_confirm_again()

    assert again["type"] is FlowResultType.MENU
    assert MAX_SOC not in writes


async def test_keeping_the_current_value_closes_the_repair_and_writes_nothing(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The owner's decision, as setting the control would be (write_owner)."""
    ready_unit.fail_write(13058, ServerDeviceFailureError(message="exception 0x04"))
    entry = await _with_leftover(hass, ready_unit)
    flow = await _flow(hass, entry)
    await flow.async_step_confirm({})
    writes: list[int] = []
    ready_unit.on_write(lambda event: writes.append(event.address))

    result = await flow.async_step_keep()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert writes == []
    assert ready_unit.holding[13058] == 30
    assert await async_leftover(hass, entry) is None
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None


async def test_keeping_a_value_leaves_a_stopped_inverter_in_the_repair(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The settings are the owner's to keep; a possibly stopped inverter is not."""
    ready_unit.input[12999] = 0x0008  # standby, and it will not start
    entry = await _with_leftover(hass, ready_unit, stopped_at=1.0)
    ready_unit.fail_write(13058, ServerDeviceFailureError(message="exception 0x04"))
    flow = await _flow(hass, entry)
    flow.left = [
        RestoreResult("battery_min_soc", 10.0, 3.0, False, 5, "the write refused")
    ]

    await flow.async_step_keep()

    leftover = await async_leftover(hass, entry)
    assert leftover is not None
    assert leftover.stopped_at == 1.0
    assert "battery_min_soc" not in leftover.values
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is not None


async def test_a_run_keeps_only_what_it_could_not_put_back(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """After an exit 5, the stored snapshot is the change log's remainder."""
    entry = await _setup(hass, ready_unit)
    snapshot = Snapshot.from_dict(LOGGED)
    results = [
        RestoreResult("battery_min_soc", 10.0, 3.0, False, 5, "refused"),
        RestoreResult("battery_max_soc", 90.0, 90.0, True, 1, None),
        RestoreResult("backup_mode_raw", 85, 85, True, 0, None),
    ]

    left = await async_keep_unrestored(hass, entry, snapshot, results)

    assert left is not None
    assert list(left.values) == ["battery_min_soc"]
    stored = await async_leftover(hass, entry)
    assert stored is not None
    assert list(stored.values) == ["battery_min_soc"]

    done = [row._replace(restored=True) for row in results]
    assert await async_keep_unrestored(hass, entry, snapshot, done) is None
    assert await async_leftover(hass, entry) is None


def _issue(hass: HomeAssistant, entry: MockConfigEntry) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))


async def _poll_state(entry: MockConfigEntry) -> None:
    await entry.runtime_data.coordinators["realtime_input"].async_refresh()


async def test_a_run_whose_inverter_stays_stopped_raises_the_repair(
    hass: HomeAssistant, ready_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every setting went back and the inverter did not: that is exit 5 too.

    The snapshot was dropped and no repair raised, so an inverter left
    stopped was said only in the report. The repair goes by itself once a
    poll sees the inverter run: after dark it may wait for the sun.
    """
    monkeypatch.setattr(base, "RealClock", InstantClock)

    def obey(event: Any) -> None:
        if event.address == 12999:
            ready_unit.input[12999] = 0x0002 if event.values[0] == 0xCE else 0x0008

    ready_unit.on_write(obey)
    entry = await setup_capability_entry(
        hass, ready_unit, **{CONF_CAPABILITY_TEST_RESTART: True}
    )
    runner = CapabilityTestRunner(hass, entry)

    block = await runner.async_run()
    await hass.async_block_till_done()

    assert block["outcome"] == 5
    assert runner.left_changed, "auto repeat stops on this"
    issue = _issue(hass, entry)
    assert issue is not None
    assert issue.translation_key == "capability_test_left_stopped"
    flow = await _flow(hass, entry)
    form = await flow.async_step_init()
    # Nothing left but the start: a dash, the same in every language.
    assert form["description_placeholders"]["registers"] == "—"

    await _poll_state(entry)
    await hass.async_block_till_done()
    assert _issue(hass, entry) is not None, "still in standby"

    ready_unit.input[12999] = 0x0000
    await _poll_state(entry)
    await hass.async_block_till_done()
    assert _issue(hass, entry) is None
    assert await async_leftover(hass, entry) is None


async def test_an_inverter_seen_running_leaves_the_settings_in_the_repair(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Running at the next setup: only the settings are left to put back."""
    entry = await _with_leftover(hass, ready_unit, stopped_at=1.0)
    await hass.async_block_till_done()

    issue = _issue(hass, entry)
    assert issue is not None
    assert issue.translation_key == "capability_test_unfinished"
    leftover = await async_leftover(hass, entry)
    assert leftover is not None
    assert leftover.stopped_at is None
    assert ready_unit.holding[13058] == 30, "nothing was written"


async def test_a_lost_poll_does_not_count_as_running(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The value kept from before the stop may say Running; only a poll counts."""
    entry = await _setup(hass, ready_unit)
    snapshot = Snapshot.from_dict({**LEFTOVER, "stopped_at": 1.0})
    await _store(hass, entry).async_save(snapshot.to_dict())
    async_watch_stopped(hass, entry, polled=False)
    # What a paused poll does: the old report, handed out again.
    entry.runtime_data.coordinators["realtime_input"].async_update_listeners()
    await hass.async_block_till_done()
    leftover = await async_leftover(hass, entry)
    assert leftover is not None and leftover.stopped_at == 1.0

    ready_unit.fail_read(12999, ModbusTimeoutError("lost"), register_type="input")
    await _poll_state(entry)
    await hass.async_block_till_done()

    leftover = await async_leftover(hass, entry)
    assert leftover is not None and leftover.stopped_at == 1.0

    ready_unit.fail_read(12999, None, register_type="input")
    await _poll_state(entry)
    await hass.async_block_till_done()

    leftover = await async_leftover(hass, entry)
    assert leftover is not None and leftover.stopped_at is None
