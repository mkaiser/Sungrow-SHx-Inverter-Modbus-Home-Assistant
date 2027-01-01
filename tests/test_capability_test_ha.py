"""Part B on a device page: the button, the action, and the promises around it.

The measurement itself is tested in `test_capability_test.py` and its siblings,
against stubs and without Home Assistant. What is tested here is the four things
that only exist because this runs inside Home Assistant, and each of them is a
promise rather than a feature:

* a run writes only when somebody asked for a run that writes -- so the diagnosis
  button, the diagnosis action and the diagnostics download cannot acquire that
  power by inheriting a default;
* the two halves share one progress bar, and it never goes backwards;
* the inverter is started again if Home Assistant shuts down while it is
  stopped, which is a guarantee about *ordering* and therefore worth a test
  that fails loudly if the ordering is ever reversed;
* what a run could not put back becomes a repair rather than a log line.
"""

from __future__ import annotations

import asyncio
import dataclasses
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import (
    async_fire_time_changed,
    mock_restore_cache_with_extra_data,
)

import custom_components.sungrow_modbus as component
from custom_components.sungrow_modbus.const import (
    CONF_CAPABILITY_TEST_EXPORT,
    CONF_CAPABILITY_TEST_PV_CUT,
    CONF_CAPABILITY_TEST_RESTART,
    DOMAIN,
)
from custom_components.sungrow_modbus.continuous import MAX_STARTS
from custom_components.sungrow_modbus.diagnosis import PART_A, PART_B
from custom_components.sungrow_modbus.diagnosis_entities import (
    WAITING,
    _last_outcome,
    elapsed,
)
from homeassistant.components import persistent_notification
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.util import dt as dt_util
from sungrow_modbus.capability_test import ledger

from .capability_test_helpers import setup_capability_entry
from .conftest import SERIAL, InstantClock

#: The modes *Diagnosis: start* runs, chosen in *Diagnosis: mode*; `_press`
#: takes one of these as well as a button's entity id.
DIAGNOSIS_BUTTON = "read_only"
CONTROL_BUTTON = "extended"
MODE = "select.sh10rt_diagnosis_mode"
CONTINUOUS = "switch.sh10rt_diagnosis_mode_continuous"
FOLLOWS = "sensor.sh10rt_diagnosis_mode_what_follows"
START = "button.sh10rt_diagnosis_start"
STOP = "button.sh10rt_diagnosis_stop"
STEP = "sensor.sh10rt_diagnosis_current_step"


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make every wait in the procedure pass at once, without changing a path.

    A real run spends its ten minutes almost entirely asleep: settling after a
    write, sampling for twenty seconds at a time so a median means something,
    waiting out a restart. None of that is what these tests are about -- they
    are about ordering, wiring and what gets written -- so time is faked and
    the same code runs, deadlines included.

    Patched where the runner picks its default clock, so the integration keeps
    building its runner exactly as it does in a house.
    """
    from sungrow_modbus.capability_test import base

    monkeypatch.setattr(base, "RealClock", InstantClock)


async def _switch(hass: HomeAssistant, entity_id: str, on: bool) -> None:
    await hass.services.async_call(
        "switch",
        "turn_on" if on else "turn_off",
        {"entity_id": entity_id},
        blocking=True,
    )


async def _choose(hass: HomeAssistant, mode: str, *, repeat: bool = False) -> None:
    """Choose what *Diagnosis: start* runs, once unless it says `repeat`."""
    await _switch(hass, CONTINUOUS, repeat)
    await hass.services.async_call(
        "select", "select_option", {"entity_id": MODE, "option": mode}, blocking=True
    )


async def _press(hass: HomeAssistant, entity_id: str) -> None:
    """Press a button and wait for the run it starts to finish.

    The run is a background task on purpose -- that is what lets somebody
    navigate away from the device page while it works -- and
    `async_block_till_done` does not wait for those. So the task is awaited
    directly, which is also what keeps a half-finished run from leaking into
    the next test.
    """
    entry = next(iter(hass.config_entries.async_entries(DOMAIN)))
    if "." not in entity_id:
        await _choose(hass, entity_id)
        entity_id = START
    await hass.services.async_call(
        "button", "press", {"entity_id": entity_id}, blocking=True
    )
    task = entry.runtime_data.diagnosis._task
    if task is not None:
        await task
    await hass.async_block_till_done()


# -- who may write ----------------------------------------------------------


async def test_the_diagnosis_button_never_writes(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Part A reads. That is the whole promise of the button beside this one.

    Asserted on the registers rather than on a flag: a diagnosis that wrote one
    word would be a diagnosis that wrote, whatever the code said it was doing.
    """
    entry = await setup_capability_entry(hass, ready_unit)
    before = dict(ready_unit.holding)

    await _press(hass, DIAGNOSIS_BUTTON)

    assert ready_unit.holding == before
    assert entry.runtime_data.diagnosis.state.document is not None
    assert "capability_test" not in entry.runtime_data.diagnosis.state.document


async def test_the_capability_test_button_writes_and_puts_everything_back(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """And the document it leaves carries both halves, in one file."""
    entry = await setup_capability_entry(hass, ready_unit)

    await _press(hass, CONTROL_BUTTON)

    document = entry.runtime_data.diagnosis.state.document
    assert document is not None
    block = document["capability_test"]
    assert block["readback"]
    assert not [row for row in block["restored"] if not row["restored"]]


async def test_the_diagnostics_download_never_runs_part_b(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The same document, from the same code, without the power to write.

    `allow_dump` already establishes this shape -- the caller decides what it
    can afford -- and part B extends it from "can afford five minutes" to "may
    change this house".
    """
    from custom_components.sungrow_modbus.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    entry = await setup_capability_entry(hass, ready_unit)
    before = dict(ready_unit.holding)

    report = await async_get_config_entry_diagnostics(hass, entry)

    assert ready_unit.holding == before
    assert "capability_test" not in report["diagnosis"]


async def test_the_diagnostics_download_carries_what_a_run_s_document_does(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The kept wallbox runs ride along in the download as in a run's document.

    The run's notice names Download diagnostics as the copy that never
    expires, so both are built through `DiagnosisRunner.attach_kept`.
    """
    from custom_components.sungrow_modbus import diagnosis as module
    from custom_components.sungrow_modbus.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    runner._wallbox_folded = {"runs": 1}
    marker = {"kept": "wallbox runs"}

    with (
        patch.object(module.wallbox_ledger, "document", return_value=marker),
        patch.object(module, "wallbox_check_options", return_value={}),
    ):
        report = await async_get_config_entry_diagnostics(hass, entry)

    assert report["diagnosis"]["wallbox_capability_test"] == marker


async def test_the_action_refuses_a_second_run(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Two runs writing at once would restore each other's probe values."""
    from homeassistant.exceptions import HomeAssistantError

    entry = await setup_capability_entry(hass, ready_unit)
    device = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)[0]
    entry.runtime_data.diagnosis.async_start(capability_test=True)

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            DOMAIN, "run_capability_test", {"device_id": device.id}, blocking=True
        )
    await hass.async_block_till_done()


# -- the progress bar -------------------------------------------------------


async def test_one_bar_covers_both_parts_and_never_goes_backwards(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Both halves state their step count before either starts.

    That is what makes a single honest bar possible. A bar that reset between
    the parts, or a total that grew halfway through, would be worse than no bar
    -- the lesson `diagnosis_document.async_build` already carries in a comment.
    """
    entry = await setup_capability_entry(hass, ready_unit)
    seen: list[float] = []
    parts: set[str] = set()

    runner = entry.runtime_data.diagnosis
    original = runner._on_progress

    def record(fraction: float, label: str) -> None:
        seen.append(fraction)
        if runner.state.part:
            parts.add(runner.state.part)
        original(fraction, label)

    runner._on_progress = record  # type: ignore[method-assign]
    await _press(hass, CONTROL_BUTTON)

    assert seen == sorted(seen), "the bar went backwards"
    assert max(seen) <= 1.0
    assert parts == {PART_A, PART_B}


# -- never left stopped -----------------------------------------------------


async def test_a_shutdown_hook_is_armed_before_the_stop_and_removed_after(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The ordering *is* the guarantee, so this test exists to fail if it flips.

    A shutdown job is awaited before `EVENT_HOMEASSISTANT_STOP`, and background
    tasks are cancelled after that. So a hook registered before 0xCE runs while
    the connection is still alive; one registered after it would be a hook for a
    window that had already closed.
    """

    def obey(event: Any) -> None:
        if event.address == 12999:
            ready_unit.input[12999] = 0x0008 if event.values[0] == 0xCE else 0x0000

    ready_unit.on_write(obey)
    await setup_capability_entry(
        hass, ready_unit, **{CONF_CAPABILITY_TEST_RESTART: True}
    )

    armed_at: list[str] = []
    real_add = hass.async_add_shutdown_job

    def watch(job: Any, *args: Any) -> Any:
        # Nothing has been written to the stop register yet at this point.
        armed_at.append("before" if 12999 not in ready_unit.holding else "after")
        return real_add(job, *args)

    with patch.object(hass, "async_add_shutdown_job", watch):
        await _press(hass, CONTROL_BUTTON)

    # Two jobs: the hold's, which waits for the restore, and the start's.
    assert armed_at == ["before", "before"]
    assert ready_unit.input[12999] == 0x0000  # and it came back


# -- what could not be put back ---------------------------------------------


async def test_an_unfinished_run_becomes_a_repair_rather_than_a_log_line(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A snapshot outliving its run is a house still carrying a test's values.

    It is raised on the next setup rather than fixed there: the integration
    does not write registers during setup, and confirming the repair is the
    explicit action that does.
    """
    from custom_components.sungrow_modbus.capability_test import _store
    from custom_components.sungrow_modbus.repairs import issue_id

    entry = await setup_capability_entry(hass, ready_unit)
    await _store(hass, entry).async_save(
        {
            "taken_at": 1.0,
            "values": {"battery_min_soc": 10.0},
            "raw": {"battery_min_soc": 100},
            "bounds": {},
            "unreadable": {},
            "battery_ceiling": 5000,
            "stopped_at": None,
        }
    )
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=ready_unit,
    ):
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))
    assert issue is not None
    assert issue.is_fixable
    assert "battery_min_soc" in issue.translation_placeholders["registers"]


#: A snapshot an earlier run kept: `battery_min_soc` not put back.
KEPT = {
    "taken_at": 1.0,
    "values": {"battery_min_soc": 10.0},
    "raw": {"battery_min_soc": 100},
    "bounds": {},
    "unreadable": {},
    "battery_ceiling": 5000,
    "stopped_at": None,
}


async def test_a_kept_snapshot_refuses_the_next_run_and_raises_the_repair(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A run over a kept snapshot would save its own over it before writing.

    At gerd's on 2026-11-21 auto repeat went on after a run that could not put
    13052 back, and the next run's snapshot took the test's value for the
    owner's. So the run refuses, writes nothing, raises the repair at once and
    stops auto repeat; the kept snapshot is left exactly as it was.
    """
    from custom_components.sungrow_modbus.capability_test import _store
    from custom_components.sungrow_modbus.repairs import issue_id

    entry = await setup_capability_entry(hass, ready_unit)
    await _store(hass, entry).async_save(KEPT)
    writes: list[Any] = []
    ready_unit.on_write(writes.append)

    await _auto_repeat(hass, True)

    runner = entry.runtime_data.diagnosis
    assert writes == []
    assert await _store(hass, entry).async_load() == KEPT
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is not None
    assert not runner.continuous.active
    assert "UnfinishedRestoreError" in runner.state.error


async def test_a_failed_restore_raises_the_repair_at_once(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Not at the next setup: auto repeat keeps the session going meanwhile."""
    from custom_components.sungrow_modbus.capability_test import CapabilityTestRunner
    from custom_components.sungrow_modbus.repairs import issue_id
    from sungrow_modbus.capability_test import Snapshot

    entry = await setup_capability_entry(hass, ready_unit)

    class LeavesOne:
        def __init__(self, *_args: Any, on_snapshot: Any, **_kwargs: Any) -> None:
            self.on_snapshot = on_snapshot
            self.snapshot = Snapshot.from_dict(KEPT)

        def request_stop(self) -> None:
            pass

        async def async_run(self) -> Any:
            await self.on_snapshot(self.snapshot)
            row = SimpleNamespace(field="battery_min_soc", restored=False)
            return SimpleNamespace(not_restored=(row,), restores=(row,))

    runner = CapabilityTestRunner(hass, entry)
    with (
        patch(
            "custom_components.sungrow_modbus.capability_test.CapabilityTest",
            LeavesOne,
        ),
        patch(
            "custom_components.sungrow_modbus.capability_test.document",
            return_value={},
        ),
    ):
        await runner.async_run()

    assert runner.left_changed
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))
    assert issue is not None
    assert "battery_min_soc" in issue.translation_placeholders["registers"]


async def test_a_run_that_left_something_changed_stops_auto_repeat(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The next run would snapshot the test's values as the owner's."""
    from custom_components.sungrow_modbus import capability_test as ct

    real = ct.CapabilityTestRunner.async_run

    async def left(self: Any, on_progress: Any = None) -> dict[str, Any]:
        block = await real(self, on_progress)
        self.left_changed = True
        return block

    entry = await setup_capability_entry(hass, ready_unit)
    with patch.object(ct.CapabilityTestRunner, "async_run", left):
        await _auto_repeat(hass, True)

    runner = entry.runtime_data.diagnosis
    assert not runner.continuous.active
    assert "could not put everything back" in runner.continuous.waiting


async def test_a_finished_run_leaves_no_repair_behind(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The snapshot is removed only once everything in it has been read back."""
    from custom_components.sungrow_modbus.capability_test import async_leftover
    from custom_components.sungrow_modbus.repairs import issue_id

    entry = await setup_capability_entry(hass, ready_unit)

    await _press(hass, CONTROL_BUTTON)

    assert await async_leftover(hass, entry) is None
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None


async def test_removing_the_entry_takes_the_snapshot_with_it(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A `Store` is a file in `.storage/`, and nothing else would delete it.

    Home Assistant cleans up the entry and the registries on its own; it knows
    nothing about this one. Without `async_remove_entry` the snapshot would
    outlive the integration it belonged to, keyed by an entry id that will
    never exist again.

    What this deliberately does not do is restore anything. The entry is
    already going, so there is no connection left to put a register back
    through -- which is exactly why the repair is raised at *setup*, where
    somebody can still act on it, and not here.
    """
    from custom_components.sungrow_modbus.capability_test import _store

    entry = await setup_capability_entry(hass, ready_unit)
    store = _store(hass, entry)
    await store.async_save(
        {
            "taken_at": 1.0,
            "values": {"battery_min_soc": 10.0},
            "raw": {"battery_min_soc": 100},
            "bounds": {},
            "unreadable": {},
            "battery_ceiling": 5000,
            "stopped_at": None,
        }
    )
    assert await store.async_load() is not None

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    # A fresh handle, not the one used above: `Store` caches what it loaded,
    # so reusing it would be asking the cache rather than the filesystem.
    assert await _store(hass, entry).async_load() is None


async def test_removing_the_entry_takes_its_repairs_with_it(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A repair left up offers to write to a device that is no longer there."""
    from custom_components.sungrow_modbus import energy_sums, id_changes, repairs

    entry = await setup_capability_entry(hass, ready_unit)
    ids = [
        repairs.issue_id(entry),
        repairs.wallbox_issue_id(entry),
        repairs.documented_issue_id(entry),
        energy_sums.issue_id(entry),
        id_changes.issue_id(entry),
    ]
    for issue_id in (*ids, "somebody_else_s_0123"):
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="capability_test_unfinished",
            translation_placeholders={"name": "x", "settings": "y"},
        )

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    registry = ir.async_get(hass)
    assert [i for i in ids if registry.async_get_issue(DOMAIN, i)] == []
    assert registry.async_get_issue(DOMAIN, "somebody_else_s_0123") is not None


async def test_removing_the_entry_takes_the_kept_runs_and_checks_with_it(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The ledgers, the readings' checks and the wallbox's snapshot are files too."""
    from custom_components.sungrow_modbus import (
        capability_test,
        wallbox_capability_test,
    )

    entry = await setup_capability_entry(hass, ready_unit)
    stores = (
        capability_test._ledger_store,
        capability_test.plausibility_store,
        wallbox_capability_test._ledger_store,
        wallbox_capability_test.plausibility_store,
        wallbox_capability_test.snapshot_store,
    )
    for store in stores:
        await store(hass, entry).async_save({"runs": []})

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    for store in stores:
        assert await store(hass, entry).async_load() is None, store.__qualname__


async def test_the_button_runs_after_dark_where_the_cli_would_refuse(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The one option the button does not take from the entry, and why.

    A CLI user chose the moment and can pass `--allow-dark`. Somebody on Home
    Assistant OS has no terminal, so a run refused for want of sun is a run
    they can never make -- and in a German December that is most of the day.
    What it would cost them is the readback half, which is the half that finds
    a factor-10 error and does not care whether the sun is up.

    The behavioural half still self-skips in the dark and says so; this is not
    a claim that it runs.
    """
    from custom_components.sungrow_modbus.capability_test import CapabilityTestRunner

    entry = await setup_capability_entry(hass, ready_unit)
    # An entry whose options were never saved: what a new install runs with.
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=ready_unit,
    ):
        hass.config_entries.async_update_entry(entry, options={})
        await hass.async_block_till_done()
    options = CapabilityTestRunner(hass, entry)._options()

    assert options.allow_dark is True
    # The others are the owner's to refuse: granted until switched off.
    assert options.restart is True
    assert options.enable_export_limit is True
    assert options.cut_pv is True


async def test_a_permission_switched_off_stays_off(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The opt-out: a switch the owner turned off is what the run gets."""
    from custom_components.sungrow_modbus.capability_test import CapabilityTestRunner

    entry = await setup_capability_entry(
        hass,
        ready_unit,
        **{
            CONF_CAPABILITY_TEST_RESTART: False,
            CONF_CAPABILITY_TEST_EXPORT: False,
            CONF_CAPABILITY_TEST_PV_CUT: False,
        },
    )
    options = CapabilityTestRunner(hass, entry)._options()

    assert options.restart is False
    assert options.enable_export_limit is False
    assert options.cut_pv is False


async def test_the_action_can_ask_for_forced_startup_alone(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """`forced_startup` reaches part B's options, and nothing else asks for it."""
    from custom_components.sungrow_modbus.capability_test import CapabilityTestRunner

    entry = await setup_capability_entry(hass, ready_unit)
    assert CapabilityTestRunner(hass, entry)._options().forced_startup is False
    assert (
        CapabilityTestRunner(hass, entry, forced_startup=True)._options().forced_startup
        is True
    )

    runner = entry.runtime_data.diagnosis
    device = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)[0]
    with patch.object(runner, "async_start", return_value=True) as start:
        await hass.services.async_call(
            DOMAIN,
            "run_capability_test",
            {"device_id": device.id, "forced_startup": True},
            blocking=True,
        )
    start.assert_called_once_with(capability_test=True, forced_startup=True)


# -- runs kept over a day ---------------------------------------------------

STATUS = "sensor.sh10rt_diagnosis_test_summary"
CLEAR_BUTTON = "button.sh10rt_diagnosis_tests_clear_history"
#: The counters' entity-id endings, one per `ledger.BUCKETS` entry.
COUNTS = ("passed", "failed", "not_supported", "inconclusive", "not_run_yet")


async def test_a_run_says_which_tests_were_switched_off(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """bar12: the clock's step was off and the run said only *readable*.

    The document records what was not allowed (`test_features` holds what
    its feature list makes of it), the finished notice names the switch, and
    the result sensor says when the run started.
    """
    entry = await setup_capability_entry(hass, ready_unit)
    await _press(hass, CONTROL_BUTTON)

    document = entry.runtime_data.diagnosis.state.document
    block = document["capability_test"]
    assert "clock" in block["conditions"]["not_allowed"]
    assert "clock" in block["runs"][-1]["conditions"]["not_allowed"]
    notifications = persistent_notification._async_get_or_create_notifications(hass)
    message = notifications[f"{DOMAIN}_diagnosis_{entry.entry_id}"]["message"]
    off = message.split("**Switched off for this run:** ", 1)[1]
    assert "Experimental: set the inverter's clock a minute ahead and back" in off
    finished = hass.states.get("sensor.sh10rt_diagnosis_last_finished")
    assert finished is not None
    assert finished.attributes["started"]


async def test_runs_are_kept_folded_and_survive_a_reload(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Two runs at two moments are one document, and a restart keeps them.

    A situation-dependent check -- the import limit needs a charge drawn from
    the grid -- is answered by one run of several, so the runs are kept
    rather than each replacing the last.
    """
    entry = await setup_capability_entry(hass, ready_unit)

    await _press(hass, CONTROL_BUTTON)
    await _press(hass, CONTROL_BUTTON)

    block = entry.runtime_data.diagnosis.state.document["capability_test"]
    assert block["schema"] == 3
    assert len(block["runs"]) == 2
    assert all(run["read_at"] for run in block["runs"])
    assert block["readback"]
    state = hass.states.get(STATUS)
    assert state is not None
    assert " · 2 runs" in state.state
    assert len(state.state) <= 255
    assert state.attributes["runs"] == 2
    assert state.attributes["log"]
    assert state.attributes["running_since"] is None
    total = state.attributes["total"]
    counted = 0
    for bucket in COUNTS:
        count = hass.states.get(f"sensor.sh10rt_diagnosis_tests_{bucket}")
        assert count is not None
        number, of = count.state.split("/")
        assert int(of) == total
        assert len(count.attributes["checks"]) == int(number)
        counted += int(number)
    assert counted == total
    notifications = persistent_notification._async_get_or_create_notifications(hass)
    # The Diagnosis view shows every run; only the finished notice is posted.
    assert f"{DOMAIN}_diagnosis_{entry.entry_id}" in notifications
    assert f"{DOMAIN}_capability_ledger_{entry.entry_id}" not in notifications

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=ready_unit,
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    kept = entry.runtime_data.diagnosis.state.capability_test
    assert kept is not None
    assert len(kept["runs"]) == 2
    assert hass.states.get(STATUS).attributes["runs"] == 2


def test_the_elapsed_time_reads_in_minutes_and_hours() -> None:
    start = dt_util.now()
    assert elapsed(start, start + timedelta(seconds=59)) == "<1 min"
    assert elapsed(start, start + timedelta(minutes=12, seconds=30)) == "12 min"
    assert elapsed(start, start + timedelta(minutes=65)) == "1 h 05 min"
    assert elapsed(start, start - timedelta(minutes=1)) == "<1 min"


def test_the_finished_sensor_reports_the_last_run_not_the_ledgers_worst() -> None:
    # A night of Standby refusals (2) before an evening that measured (3): the
    # ledger keeps the worst, the sensor says what the last run came to.
    folded = ledger.fold(
        [
            {
                "read_at": when,
                "block": {"outcome": code, "outcome_means": ledger.CODES[code]},
            }
            for when, code in (("2026-11-09T00:09:43Z", 2), ("2026-11-09T20:38:55Z", 3))
        ]
    )

    assert folded["outcome"] == 2
    assert _last_outcome(folded) == ledger.CODES[3]
    assert _last_outcome({}) is None


async def test_the_summary_says_how_long_an_extended_run_is_running(
    hass: HomeAssistant, ready_unit: MockModbusUnit, freezer: FrozenDateTimeFactory
) -> None:
    """Counted from the press, moved on every minute, and gone when it ends.

    A read-only run is not a test run: the summary does not time it.

    The summary carries the readings' checks from setup rather than "no runs
    kept", because observing does not wait on auto repeat: something is
    being collected from the first minute, and the summary says so. Only the
    timing is asserted here.
    """
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis

    runner._set(running=True, extended=False, started=dt_util.now())
    await hass.async_block_till_done()
    assert not hass.states.get(STATUS).state.startswith("running")

    runner._set(running=True, extended=True, started=dt_util.now())
    await hass.async_block_till_done()
    state = hass.states.get(STATUS)
    assert state.state.startswith("running <1 min · ")
    assert state.attributes["running_since"] == runner.state.started.isoformat()

    freezer.tick(timedelta(minutes=12))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(STATUS).state.startswith("running 12 min · ")

    runner._set(running=False)
    await hass.async_block_till_done()
    assert not hass.states.get(STATUS).state.startswith("running")
    assert hass.states.get(STATUS).attributes["running_since"] is None
    # The counters carry the readings' checks from setup now, so they are no
    # longer "unknown" before a first run: observing does not wait on auto
    # repeat, and a count of what is still unsettled is what they are for.
    for bucket in COUNTS:
        counter = hass.states.get(f"sensor.sh10rt_diagnosis_tests_{bucket}")
        assert counter.state != "unavailable"
        assert "/" in counter.state


async def test_a_read_only_run_carries_the_kept_runs_forward(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A new reading does not throw away a day's writes; they are dated."""
    entry = await setup_capability_entry(hass, ready_unit)
    await _press(hass, CONTROL_BUTTON)
    before = dict(ready_unit.holding)

    await _press(hass, DIAGNOSIS_BUTTON)

    assert ready_unit.holding == before
    document = entry.runtime_data.diagnosis.state.document
    assert len(document["capability_test"]["runs"]) == 1


async def test_the_clear_button_forgets_every_run(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """And a reload afterwards finds nothing to fold back in.

    The summary says no run is kept, and the readings' checks keep what they
    have gathered beside it -- which is also what a fresh entry shows, since
    watching the readings does not wait on a run.
    """
    entry = await setup_capability_entry(hass, ready_unit)
    await _press(hass, CONTROL_BUTTON)

    await _press(hass, CLEAR_BUTTON)

    assert entry.runtime_data.diagnosis.state.capability_test is None
    assert hass.states.get(STATUS).state.startswith("no capability test run yet")
    assert hass.states.get("sensor.sh10rt_diagnosis_test_runs").state == "0"
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=ready_unit,
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.runtime_data.diagnosis.state.capability_test is None


# -- auto repeat ---------------------------------------------------------------


async def _auto_repeat(hass: HomeAssistant, on: bool) -> None:
    """Start auto repeat, from the mode and the switch beside it, or stop it."""
    entry = next(iter(hass.config_entries.async_entries(DOMAIN)))
    if on:
        await _choose(hass, "extended", repeat=True)
    await hass.services.async_call(
        "button", "press", {"entity_id": START if on else STOP}, blocking=True
    )
    task = entry.runtime_data.diagnosis._task
    if task is not None:
        await task
    await hass.async_block_till_done()


async def test_the_readings_are_observed_whether_or_not_auto_repeat_is_on(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Observing writes nothing, so it is not auto repeat's leave to give.

    Fed only from auto repeat's tick, a house whose owner never switched auto
    repeat on would never accumulate a single observation, though the checks
    write nothing and need only readings the coordinator already has -- and
    parking auto repeat for another test would silently lose whatever the
    house did meanwhile. Measured on 2026-11-17, where a 4.5 kW forced
    charge, an expensive condition to arrange, produced none at all.
    """
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    assert not runner.continuous.active

    before = runner.plausibility.observations
    runner._async_observe_tick(dt_util.utcnow())

    assert runner.plausibility.observations > before, (
        "a reading with auto repeat off must still reach the checks"
    )


async def test_observing_stands_back_while_a_run_has_the_link(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A run's own writes are not the undisturbed house these checks are about."""
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    # `DiagnosisState` is frozen, as a run's state should be.
    runner.state = dataclasses.replace(runner.state, running=True)

    before = runner.plausibility.observations
    runner._async_observe_tick(dt_util.utcnow())

    assert runner.plausibility.observations == before


async def test_auto_repeat_runs_at_once_then_waits_out_the_gap(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Start is the leave: a first run starts, and the next waits out the gap."""
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    assert not runner.continuous.active

    await _auto_repeat(hass, True)

    assert runner.continuous.active
    assert len(runner.state.capability_test["runs"]) == 1
    assert runner.continuous.runs_started == 1
    assert hass.states.get("sensor.sh10rt_diagnosis_test_runs").state == "1"
    # Available, so the health check sees no fault, and a press is refused.
    assert hass.states.get(START).state != STATE_UNAVAILABLE
    with pytest.raises(ServiceValidationError) as refused:
        await hass.services.async_call(
            "button", "press", {"entity_id": START}, blocking=True
        )
    assert refused.value.translation_key == "diagnosis_already_running"

    runner.continuous._async_tick(dt_util.utcnow())
    await hass.async_block_till_done()
    assert runner._task.done()
    assert len(runner.state.capability_test["runs"]) == 1
    assert "the next run at" in hass.states.get(STATUS).attributes["continuous_waiting"]
    # Waiting is visible where a person looks, and the clock says when.
    assert hass.states.get(STEP).state.startswith("continuous mode: ")
    assert hass.states.get(STATUS).state.startswith("continuous mode · ")
    # The dashboard reads the same word to tell waiting from running.
    shared = Path(component.__file__).parent / "frontend" / "shared.js"
    assert f'WAITING = "{WAITING}"' in shared.read_text(encoding="utf-8")
    next_start = hass.states.get("sensor.sh10rt_diagnosis_next_attempt").state
    assert next_start not in ("unknown", "unavailable")

    await _auto_repeat(hass, False)
    assert not runner.continuous.active
    assert hass.states.get("sensor.sh10rt_diagnosis_next_attempt").state == "unknown"


async def test_auto_repeat_says_what_it_waits_for_as_soon_as_a_run_ends(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Not "a run is in progress" until the next tick, as at gerd's (T-077).

    Looking again at the end of a run cannot start the next one early: both
    the inverter's and the wallbox's paths keep the quiet after a run first.
    """
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis

    await _auto_repeat(hass, True)

    assert runner._task.done()
    assert runner.continuous.runs_started == 1
    # What it waits for next -- the gap after its run -- rather than the
    # last thing a tick said while the run went: "running for ..." or "a run
    # is in progress".
    assert runner.continuous.waiting.startswith("the next run at")
    assert hass.states.get(STEP).state.startswith("continuous mode: the next run at")


async def test_auto_repeat_leaves_out_what_is_established(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A second auto run writes only for what is missing."""
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    await _auto_repeat(hass, True)
    established = ledger.established(runner.state.capability_test)
    assert established

    later = dt_util.utcnow() + timedelta(minutes=30)
    with patch(
        "custom_components.sungrow_modbus.continuous.ledger.due",
        return_value=["another run"],
    ):
        runner.continuous._async_tick(later)
    await runner._task
    await hass.async_block_till_done()

    _first, second = runner.state.capability_test["runs"]
    assert set(second["conditions"]["skipped_established"]) == established
    assert not {row["field"] for row in second["readback"]} & established
    await _auto_repeat(hass, False)


async def test_auto_repeat_turns_skipping_completed_tests_on(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Auto repeat always skips them, and the switch shows it."""
    entry = await setup_capability_entry(hass, ready_unit)
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": SKIP}, blocking=True
    )
    assert hass.states.get(SKIP).state == "off"

    await _auto_repeat(hass, True)
    await hass.async_block_till_done()

    assert hass.states.get(SKIP).state == "on"
    assert entry.runtime_data.diagnosis.skip_established

    # Off would show something auto repeat does not do: refused, with why.
    with pytest.raises(ServiceValidationError) as refused:
        await hass.services.async_call(
            "switch", "turn_off", {"entity_id": SKIP}, blocking=True
        )
    assert refused.value.translation_key == ("skip_completed_tests_during_auto_repeat")
    assert hass.states.get(SKIP).state == "on"
    await _auto_repeat(hass, False)


async def test_auto_repeat_is_off_after_a_reload(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A restart never resumes writing by itself; the chosen mode is kept."""
    entry = await setup_capability_entry(hass, ready_unit)
    await _auto_repeat(hass, True)

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=ready_unit,
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    assert not entry.runtime_data.diagnosis.continuous.active
    assert hass.states.get(MODE).state == "extended"
    assert hass.states.get(CONTINUOUS).state == "on"
    assert hass.states.get(FOLLOWS).state == "nothing"
    assert entry.runtime_data.diagnosis.state.running is False


async def test_switched_off_in_a_run_that_run_is_the_last(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Unlike Stop it breaks nothing off; on again, further runs follow."""
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    await _auto_repeat(hass, True)
    assert hass.states.get(FOLLOWS).state == "waiting"

    runner._set(running=True, extended=True)
    await hass.async_block_till_done()
    assert hass.states.get(FOLLOWS).state == "repeats"
    await _switch(hass, CONTINUOUS, False)
    assert not runner.continuous.active
    assert runner.state.running
    assert not runner._stop_requested
    assert hass.states.get(FOLLOWS).state == "last_run"

    await _switch(hass, CONTINUOUS, True)
    assert runner.continuous.active
    assert hass.states.get(FOLLOWS).state == "repeats"

    await _switch(hass, CONTINUOUS, False)
    runner._set(running=False, finished=dt_util.now())
    await hass.async_block_till_done()
    assert hass.states.get(FOLLOWS).state == "nothing"


async def test_the_switch_alone_starts_nothing(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    entry = await setup_capability_entry(hass, ready_unit)
    assert hass.states.get(CONTINUOUS).state == "on", "a new entry's default"
    await _switch(hass, CONTINUOUS, False)
    await _switch(hass, CONTINUOUS, True)
    # Beside a read-only run neither: that one took no leave to write.
    entry.runtime_data.diagnosis._set(running=True, extended=False)
    await _switch(hass, CONTINUOUS, True)
    assert not entry.runtime_data.diagnosis.continuous.active
    entry.runtime_data.diagnosis._set(running=False)


@pytest.mark.parametrize(
    ("before", "extra", "mode", "repeats"),
    [
        ("extended", None, "extended", "off"),
        ("extended", {"continuous_apart": True}, "extended", "on"),
        ("extended_auto_repeat", None, "extended", "on"),
        ("read_only", None, "read_only", "on"),
    ],
)
async def test_a_mode_chosen_before_the_switch_keeps_what_it_meant(
    hass: HomeAssistant,
    ready_unit: MockModbusUnit,
    before: str,
    extra: dict[str, Any] | None,
    mode: str,
    repeats: str,
) -> None:
    """*Extended test* was a single run then: an update must not repeat it."""
    mock_restore_cache_with_extra_data(hass, [(State(MODE, before), extra)])
    await setup_capability_entry(hass, ready_unit)
    await hass.async_block_till_done()
    assert hass.states.get(MODE).state == mode
    assert hass.states.get(CONTINUOUS).state == repeats


async def test_a_check_no_run_makes_does_not_repeat_for_ever(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A run that leaves a check out is no try, so it stayed due (#786)."""
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    now = dt_util.utcnow()
    check = [("forced-charging window", "a battery with room")]
    starts: list[datetime] = []

    def start(**_: Any) -> bool:
        starts.append(now)
        return True

    module = "custom_components.sungrow_modbus.continuous.ledger"
    with (
        patch(f"{module}.awaited", return_value=check),
        patch(f"{module}.due", return_value=[check[0][0]]),
        patch(f"{module}.forced_startup_awaited", return_value=False),
        patch.object(runner.plausibility, "unsettled", return_value=[]),
        patch.object(runner, "wallbox_awaited", return_value=[]),
        patch.object(runner, "async_start", side_effect=start),
    ):
        runner.continuous.async_turn_on()
        for _ in range(3 * 24 * 60):
            now += timedelta(minutes=1)
            runner.continuous._async_tick(now)
        assert len(starts) == MAX_STARTS
        assert not runner.continuous.active


async def test_auto_repeat_stops_when_nothing_is_left_to_wait_for(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Once every check a moment can answer is answered, it switches itself off."""
    entry = await setup_capability_entry(hass, ready_unit)
    await _auto_repeat(hass, True)
    runner = entry.runtime_data.diagnosis

    with (
        patch(
            "custom_components.sungrow_modbus.continuous.ledger.awaited",
            return_value=[],
        ),
        patch(
            "custom_components.sungrow_modbus.continuous.ledger.forced_startup_awaited",
            return_value=False,
        ),
        patch.object(runner.plausibility, "unsettled", return_value=[]),
    ):
        runner.continuous._async_tick(dt_util.utcnow())
    await hass.async_block_till_done()

    assert not runner.continuous.active
    assert "nothing left" in hass.states.get(STATUS).attributes["continuous_waiting"]


async def test_auto_repeat_keeps_watching_the_readings(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """No run is awaited, but a plausibility check is unsettled: it stays on."""
    entry = await setup_capability_entry(hass, ready_unit)
    await _auto_repeat(hass, True)
    runner = entry.runtime_data.diagnosis

    with (
        patch(
            "custom_components.sungrow_modbus.continuous.ledger.awaited",
            return_value=[],
        ),
        patch(
            "custom_components.sungrow_modbus.continuous.ledger.forced_startup_awaited",
            return_value=False,
        ),
        patch.object(runner, "async_start") as start,
    ):
        runner.continuous._async_tick(dt_util.utcnow())
    await hass.async_block_till_done()

    assert runner.continuous.active
    assert not start.called
    waiting = hass.states.get(STATUS).attributes["continuous_waiting"]
    assert waiting.startswith("watching the readings for ")


async def test_auto_repeat_stops_watching_the_readings_after_three_days(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Some readings' checks need what a house may never give: three days, then off."""
    from custom_components.sungrow_modbus.continuous import OBSERVE_LIMIT

    entry = await setup_capability_entry(hass, ready_unit)
    await _auto_repeat(hass, True)
    runner = entry.runtime_data.diagnosis
    start = dt_util.utcnow()

    with (
        patch(
            "custom_components.sungrow_modbus.continuous.ledger.awaited",
            return_value=[],
        ),
        patch(
            "custom_components.sungrow_modbus.continuous.ledger.forced_startup_awaited",
            return_value=False,
        ),
    ):
        runner.continuous._async_tick(start)
        runner.continuous._async_tick(start + OBSERVE_LIMIT - timedelta(minutes=1))
        assert runner.continuous.active
        runner.continuous._async_tick(start + OBSERVE_LIMIT)
    await hass.async_block_till_done()

    assert not runner.continuous.active
    waiting = hass.states.get(STATUS).attributes["continuous_waiting"]
    assert waiting.startswith("watched the readings for 3 days")
    assert "still open:" in waiting


async def test_the_tick_feeds_the_readings_and_the_counters_count_them(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Each tick is an observation; its checks join the test counters.

    The tick is the runner's own, not auto repeat's: observing writes nothing,
    so it does not wait on the leave to write.
    """
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    runner._async_observe_tick(dt_util.utcnow())
    observed = runner.plausibility.observations
    assert observed >= 1

    runner._async_observe_tick(dt_util.utcnow())
    await hass.async_block_till_done()
    assert runner.plausibility.observations == observed + 1

    rows = runner.plausibility.summary()
    assert rows
    view = runner.tests
    assert view is not None
    assert set(rows) <= set(view["summary"])
    # The runs' own block is not touched: a run publishes it alone.
    assert not set(rows) & set(
        (runner.state.capability_test or {}).get("summary") or {}
    )


async def test_an_inverter_that_does_not_answer_is_not_observed(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """It keeps its last values, and they are no new poll."""
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    observed = runner.plausibility.observations
    for coordinator in entry.runtime_data.coordinators.values():
        coordinator.last_update_success = False

    runner._async_observe_tick(dt_util.utcnow())
    assert runner.plausibility.observations == observed


async def test_clearing_the_runs_keeps_what_the_readings_gathered(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Two clears, because the two cost their owner differently.

    A run can be asked for again this evening; the readings' checks are fed
    every minute for days, and one clear for both meant starting the runs
    afresh discarded observations nothing could get back quickly.
    """
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    runner._async_observe_tick(dt_util.utcnow())
    observed = runner.plausibility.observations
    assert observed
    runner._set(capability_test={"summary": {"a check": {}}, "runs": [{}]})

    await runner.async_clear_ledger()

    assert runner.state.capability_test is None
    assert runner.plausibility.observations == observed
    view = runner.tests
    assert view is not None and view["summary"]  # the readings' rows remain


async def test_clearing_the_readings_keeps_the_runs(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The other half, and the expensive one to press."""
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    runner._async_observe_tick(dt_util.utcnow())
    assert runner.plausibility.observations
    kept = {"summary": {"a check": {}}, "runs": [{}]}
    runner._set(capability_test=kept)

    await runner.async_clear_readings()

    assert runner.plausibility.observations == 0
    assert not runner.plausibility.summary()
    assert runner.state.capability_test == kept


async def test_both_clears_are_offered_as_buttons(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """And both are held to the capability test's permission."""
    await setup_capability_entry(hass, ready_unit)
    registry = er.async_get(hass)
    for key in ("clear_capability_test_history", "clear_capability_test_readings"):
        assert registry.async_get_entity_id("button", DOMAIN, f"{SERIAL}_{key}")


# -- stopping a run -------------------------------------------------------------


async def test_stop_during_the_capability_test_puts_everything_back(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Stop ends part B at its next check, keeps the run and restores every word."""
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    before = dict(ready_unit.holding)
    stopped = False

    original = runner._on_progress

    def stop_in_part_b(fraction: float, step: str) -> None:
        nonlocal stopped
        original(fraction, step)
        if (
            not stopped
            and runner._capability_runner is not None
            and ", writing " in step
        ):
            stopped = True
            runner.async_stop()

    with patch.object(runner, "_on_progress", stop_in_part_b):
        await _press(hass, CONTROL_BUTTON)

    assert stopped
    assert runner.state.stopped is True
    assert runner.state.error is None
    run = runner.state.capability_test["runs"][-1]
    assert run["conditions"].get("stopped") is True
    assert not run.get("restart")
    # An unseeded address reads 0 on the mock, so a 0 written back is the word
    # the snapshot read.
    assert {
        address: word
        for address, word in ready_unit.holding.items()
        if before.get(address, 0) != word
    } == {}, "every word is back"
    assert hass.states.get(STEP).state == "stopped"


async def test_stop_during_the_reading_part_cancels_it(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Part A only reads, so Stop simply ends it, with no document."""
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    holding = asyncio.Event()

    async def _slow(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        await holding.wait()
        raise AssertionError("never reached")

    with patch(
        "custom_components.sungrow_modbus.diagnosis_document.async_build", _slow
    ):
        assert runner.async_start() is True
        await hass.async_block_till_done()
        assert hass.states.get(STOP).state != STATE_UNAVAILABLE
        await hass.services.async_call(
            "button", "press", {"entity_id": STOP}, blocking=True
        )
        await asyncio.wait([runner._task])
        await hass.async_block_till_done()

    assert runner.state.running is False
    assert runner.state.stopped is True
    assert runner.state.document is None
    assert hass.states.get(STEP).state == "stopped"


async def test_start_announces_the_run_in_a_notification(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A button shows no text, so Start says what to expect where it can."""
    await setup_capability_entry(hass, ready_unit)
    shown: list[str] = []
    with patch(
        "custom_components.sungrow_modbus.diagnosis.persistent_notification.async_create",
        side_effect=lambda _hass, message, **_kw: shown.append(message),
    ):
        await _press(hass, CONTROL_BUTTON)
    assert any("you can leave this page" in text for text in shown)
    assert any("do not restart Home Assistant" in text for text in shown)


# -- leaving out established checks ------------------------------------------

SKIP = "switch.sh10rt_diagnosis_skip_completed_tests"


async def test_skipping_established_checks_narrows_the_next_run(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Off, a run is the full test; on, it writes only for what is missing."""
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    assert hass.states.get(SKIP).state == "on"  # on by default
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": SKIP}, blocking=True
    )

    await _press(hass, CONTROL_BUTTON)
    established = ledger.established(runner.state.capability_test)
    assert established

    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": SKIP}, blocking=True
    )
    assert hass.states.get(SKIP).state == "on"
    await _press(hass, CONTROL_BUTTON)

    _first, second = runner.state.capability_test["runs"]
    assert set(second["conditions"]["skipped_established"]) == established
    assert not {row["field"] for row in second["readback"]} & established
    assert not {row["check"] for row in second["effects"]} & established
    # The fold keeps what the first run established.
    assert ledger.established(runner.state.capability_test) >= established


async def test_skipping_established_checks_survives_a_reload(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """It gives no leave to write, so unlike auto repeat it is kept."""
    entry = await setup_capability_entry(hass, ready_unit)
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": SKIP}, blocking=True
    )

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=ready_unit,
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    assert hass.states.get(SKIP).state == "off"
    assert not entry.runtime_data.diagnosis.skip_established


async def test_the_wait_is_what_the_last_run_was_worth(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Short after a run that settled something, longer after vain ones."""
    from custom_components.sungrow_modbus.continuous import (
        GAP_USEFUL,
        GAP_VAIN,
        INTERVAL,
    )

    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    continuous = runner.continuous
    assert continuous.next_start(dt_util.utcnow()) is None, "off"

    # The first run settles a lot of checks.
    await _auto_repeat(hass, True)
    ended = continuous._last_end
    assert ended is not None
    assert continuous._ready_at == ended + GAP_USEFUL

    awaited = [("one", "this"), ("two", "that")]
    starts: list[str] = []
    with (
        patch(
            "custom_components.sungrow_modbus.continuous.ledger.awaited",
            side_effect=lambda folded: awaited,
        ),
        patch(
            "custom_components.sungrow_modbus.continuous.ledger.forced_startup_awaited",
            return_value=False,
        ),
        patch.object(
            runner,
            "async_start",
            side_effect=lambda **kwargs: starts.append("run") or True,
        ),
        patch(
            "custom_components.sungrow_modbus.continuous.ledger.due",
            return_value=["one"],
        ) as due,
    ):

        def tick(at: Any) -> int:
            continuous._async_tick(at)
            return len(starts)

        now = ended + GAP_USEFUL
        assert tick(now - timedelta(seconds=1)) == 0
        assert tick(now) == 1
        # It settled nothing: half an hour, then an hour from the second on.
        assert tick(now := now + timedelta(minutes=1)) == 1
        assert continuous.next_start(now) == now + INTERVAL
        assert tick(now + INTERVAL - timedelta(seconds=1)) == 1
        assert tick(now := now + INTERVAL) == 2
        assert tick(now := now + timedelta(minutes=1)) == 2
        assert continuous.next_start(now) == now + GAP_VAIN

        # Another check becoming possible does not wait for that, but does
        # let the house settle first.
        # *Next attempt* names the earlier start while that check is due,
        # and the end of the wait again once it no longer is.
        due.return_value = ["one", "two"]
        assert tick(soon := now + timedelta(minutes=1)) == 2
        assert continuous.next_start(soon) == now + GAP_USEFUL
        assert continuous.waiting == (
            f"the next run at {dt_util.as_local(now + GAP_USEFUL):%H:%M}"
        )
        due.return_value = ["one"]
        assert tick(soon) == 2
        assert continuous.next_start(soon) == now + GAP_VAIN
        due.return_value = ["one", "two"]
        assert tick(now := now + GAP_USEFUL) == 3
        # Ended but not yet judged, it names no time rather than the old one.
        assert continuous.next_start(now + timedelta(seconds=30)) is None
        # It shortens the wait once: tried in vain, it waits like the first.
        assert tick(now := now + timedelta(minutes=1)) == 3
        assert tick(now + GAP_USEFUL) == 3
        assert tick(now := now + GAP_VAIN) == 4

        # A run that settles one starts the short wait again.
        awaited = [("two", "that")]
        assert tick(now := now + timedelta(minutes=1)) == 4
        assert continuous.next_start(now) == now + GAP_USEFUL
        assert tick(now + GAP_USEFUL) == 5
    await _auto_repeat(hass, False)


def test_an_empty_battery_is_not_asked_for_the_charge_limits_probes() -> None:
    """They have no safe value there, and each run for them writes the rest."""
    for name in ("battery_min_soc", "battery_reserved_soc_for_backup"):
        _words, due = ledger.NEEDS[name]
        assert not due(ledger.Live(pv=500.0, battery=0.0, export=0.0, soc=1.2))
        assert not due(ledger.Live(pv=500.0, battery=0.0, export=0.0, soc=None))
        assert due(ledger.Live(pv=500.0, battery=0.0, export=0.0, soc=20.0))


async def test_auto_repeat_waits_while_the_inverter_is_not_running(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Low-SoC Standby at night starts no run."""
    entry = await setup_capability_entry(hass, ready_unit)
    continuous = entry.runtime_data.diagnosis.continuous
    await _auto_repeat(hass, True)
    assert continuous.started_at is not None
    later = continuous.started_at + timedelta(minutes=31)

    with (
        patch.object(continuous, "_inverter_running", return_value=False),
        patch(
            "custom_components.sungrow_modbus.continuous.ledger.due",
            return_value=["another run"],
        ),
    ):
        continuous._async_tick(later)
    await hass.async_block_till_done()

    assert continuous.runs_started == 1
    assert continuous.waiting == "waiting for the inverter to run"


async def test_auto_repeat_runs_the_forced_startup_in_low_soc_standby(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The one check that needs the inverter asleep is run alone."""
    entry = await setup_capability_entry(hass, ready_unit)
    continuous = entry.runtime_data.diagnosis.continuous
    await _auto_repeat(hass, True)
    assert continuous.started_at is not None
    later = continuous.started_at + timedelta(minutes=31)
    starts: list[dict[str, bool]] = []

    with (
        patch.object(continuous, "_inverter_running", return_value=False),
        patch.object(continuous, "_forced_startup_wanted", return_value=True),
        patch.object(continuous, "_forced_startup_due", return_value=True),
        patch.object(
            entry.runtime_data.diagnosis,
            "async_start",
            side_effect=lambda **kwargs: starts.append(kwargs) or True,
        ),
    ):
        continuous._async_tick(later)

    assert starts == [{"capability_test": True, "forced_startup": True}]
    assert continuous.waiting == "running for forced startup under low SoC"
    await _auto_repeat(hass, False)


async def test_auto_repeat_waits_for_low_soc_standby_when_only_that_is_left(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """Nothing else missing: it says what it waits for and stays on."""
    entry = await setup_capability_entry(hass, ready_unit)
    continuous = entry.runtime_data.diagnosis.continuous
    await _auto_repeat(hass, True)
    assert continuous.started_at is not None
    later = continuous.started_at + timedelta(minutes=31)

    with (
        patch.object(continuous, "_inverter_running", return_value=False),
        patch.object(continuous, "_forced_startup_wanted", return_value=True),
        patch.object(continuous, "_forced_startup_due", return_value=False),
        patch(
            "custom_components.sungrow_modbus.continuous.ledger.awaited",
            return_value=[],
        ),
    ):
        continuous._async_tick(later)

    assert continuous.active
    assert continuous.waiting.startswith(
        "waiting for forced startup under low SoC: low-SoC standby"
    )
    await _auto_repeat(hass, False)
    # A second Stop has nothing left to stop, and says so.
    with pytest.raises(ServiceValidationError) as refused:
        await _auto_repeat(hass, False)
    assert refused.value.translation_key == "nothing_to_stop"


async def test_auto_repeat_keeps_quiet_after_a_run(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A wait that ends just after another run waits for the link to settle."""
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    continuous = runner.continuous
    await _auto_repeat(hass, True)
    assert continuous.started_at is not None
    slot = continuous.started_at + timedelta(minutes=30)
    runner.state = dataclasses.replace(
        runner.state, finished=slot - timedelta(seconds=30)
    )

    with patch(
        "custom_components.sungrow_modbus.continuous.ledger.due",
        return_value=["another run"],
    ):
        continuous._async_tick(slot)
    await hass.async_block_till_done()

    assert continuous.runs_started == 1
    assert "quiet" in continuous.waiting
    await _auto_repeat(hass, False)


def test_each_permission_sets_its_own_field_of_the_run() -> None:
    """One option per field, the options page's and no other."""
    from dataclasses import fields

    from custom_components.sungrow_modbus.const import CAPABILITY_TEST_OPTIONS
    from custom_components.sungrow_modbus.diagnosis_settings import permissions
    from sungrow_modbus.capability_test import Options

    names = {field.name for field in fields(Options)}
    nothing = permissions(dict.fromkeys(CAPABILITY_TEST_OPTIONS, False))
    assert set(nothing) <= names
    assert not any(nothing.values())
    turned_on = set()
    for key in CAPABILITY_TEST_OPTIONS:
        allowed = permissions(
            {**dict.fromkeys(CAPABILITY_TEST_OPTIONS, False), key: True}
        )
        (field,) = [name for name, on in allowed.items() if on]
        turned_on.add(field)
    assert turned_on == set(nothing)


@pytest.mark.parametrize("back", [True, False])
@pytest.mark.parametrize("error", [asyncio.CancelledError(), KeyError("a fault")])
async def test_a_run_cut_short_after_its_restore_keeps_only_what_did_not_go_back(
    hass: HomeAssistant, ready_unit: MockModbusUnit, back: bool, error: BaseException
) -> None:
    """A restart cancels the run, or the engine fails; its restore finished first.

    All back, no snapshot is left to become a repair at the next setup; one
    field not back, the snapshot holds that one alone.
    """
    from custom_components.sungrow_modbus.capability_test import (
        CapabilityTestRunner,
        async_leftover,
    )
    from custom_components.sungrow_modbus.repairs import issue_id
    from sungrow_modbus.capability_test import RestoreResult, Snapshot

    entry = await setup_capability_entry(hass, ready_unit)
    kept = {
        **KEPT,
        "values": {"battery_min_soc": 10.0, "battery_max_soc": 90.0},
        "raw": {"battery_min_soc": 100, "battery_max_soc": 900},
        "touched": ["battery_min_soc", "battery_max_soc"],
        "moved": ["battery_min_soc", "battery_max_soc"],
    }

    class EndedAfterItsRestore:
        def __init__(self, *_args: Any, on_snapshot: Any, **_kwargs: Any) -> None:
            self.on_snapshot = on_snapshot
            self.last_restores = None
            self.snapshot = Snapshot.from_dict(kept)

        def request_stop(self) -> None:
            pass

        async def async_run(self) -> Any:
            await self.on_snapshot(self.snapshot)
            self.last_restores = [
                RestoreResult("battery_min_soc", 10.0, 10.0, True, 1, None),
                RestoreResult("battery_max_soc", 90.0, 95.0, back, 5, "refused"),
            ]
            raise error

    runner = CapabilityTestRunner(hass, entry)
    with (
        patch(
            "custom_components.sungrow_modbus.capability_test.CapabilityTest",
            EndedAfterItsRestore,
        ),
        pytest.raises(type(error)),
    ):
        await runner.async_run()

    leftover = await async_leftover(hass, entry)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))
    if back:
        assert leftover is None
        assert issue is None
    else:
        assert leftover is not None
        assert list(leftover.values) == ["battery_max_soc"]
        assert issue is not None


async def test_a_run_whose_transport_is_unknown_never_wipes_the_ledger(
    hass: HomeAssistant,
) -> None:
    """One lost read of 6100 used to be filed as a dongle's run.

    On a cable house that started the ledger again and dropped up to 30 days
    of kept cable runs. An unknown transport folds with either; only a cable
    beside a dongle starts again.
    """
    from pytest_homeassistant.common import MockConfigEntry

    from custom_components.sungrow_modbus import capability_test as cct

    entry = MockConfigEntry(domain=DOMAIN, entry_id="ledger")
    read_at = dt_util.utcnow().isoformat()

    async def add(direct: bool | None) -> list[dict[str, Any]]:
        block = {"conditions": {"direct_connection": direct}}
        return await cct.async_ledger_add(
            hass,
            entry,  # type: ignore[arg-type]
            "firmware",
            {"read_at": read_at, "block": block},
        )

    assert len(await add(True)) == 1
    assert len(await add(None)) == 2
    assert len(await add(True)) == 3  # cable after cable and unknown keeps them
    kept = await add(None)
    assert len(kept) == 4
    ledger.fold(kept)
    assert len(await add(False)) == 1  # a dongle beside cable runs starts again
    assert len(await add(None)) == 2
    assert len(await add(False)) == 3


async def test_auto_repeat_sees_the_rating_and_the_discharge_cap(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The forced discharge's need asks PV against these, as the check does."""
    ready_unit.input[5000] = 100  # 5001: 10 kW
    ready_unit.holding[33047] = 50  # 33048: 500 W
    entry = await setup_capability_entry(hass, ready_unit)

    live = entry.runtime_data.diagnosis.continuous.live()

    assert live.rated == 10000.0
    assert live.discharge_cap == 500.0
