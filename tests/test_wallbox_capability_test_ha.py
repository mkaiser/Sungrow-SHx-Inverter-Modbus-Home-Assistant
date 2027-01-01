"""The wallbox capability test in Home Assistant: leave, snapshot, ledger, repeat.

Its own registers are written only from a wallbox entry of its own, at the
wallbox's own address: a wallbox an inverter entry reads through its dongle is
tested at that inverter, if at all (`test_wallbox_dongle_managed_ha.py`).

The procedure is tested in `test_wallbox_capability_test.py` against a wallbox
that behaves. This tests what only exists because it runs here: that nothing
is written without the owner's leave, that polling is held off and the
snapshot is on disk first, that a leftover snapshot is put back before
anything else, that a finished run is kept and counted with the inverter's, and
that auto repeat starts a wallbox run only when a car is charging, in a slot of
its own. The mock wallbox is static, so what it does with an offer is not
judged: only that every register is back where it was.
"""

from __future__ import annotations

import asyncio
import contextlib
from datetime import timedelta
from typing import Any, ClassVar
from unittest.mock import patch

from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import wallbox_capability_test as wbt
from custom_components.sungrow_modbus.const import (
    CONF_CAPABILITY_TEST_WALLBOX,
    CONF_WALLBOX_MAX_AMPS,
    DOMAIN,
)
from homeassistant.core import HomeAssistant
from sungrow_modbus.wallbox import capability_test as wct, ledger

from .conftest import SERIAL, InstantClock
from .flow_helpers import ENTRY_DATA
from .wallbox_capability_helpers import charging_wallbox, setup_wallbox_capability_entry


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pass every wait at once, in the library's own default clock."""
    monkeypatch.setattr(wct, "RealClock", InstantClock)


@pytest.fixture
def standalone(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run as on a wallbox declared standalone, which no option can say yet.

    The write machinery -- polling held off, the snapshot first, the restore --
    is what these tests are about, and it is the same once it may write.
    """
    monkeypatch.setattr(wbt, "declared_standalone", lambda _entry: True)


async def _setup_inverter(
    hass: HomeAssistant,
    inverter: MockModbusUnit,
    wallbox: MockModbusUnit,
    **options: Any,
) -> MockConfigEntry:
    """Set up an inverter entry that reads the wallbox through its dongle."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data=ENTRY_DATA,
        options=options,
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    empty = MockModbusConnection().for_unit(9)

    def units(_hass: Any, _entry: Any, _params: Any, unit_id: int) -> MockModbusUnit:
        if unit_id == 1:
            return inverter
        return wallbox if unit_id == 3 else empty

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", side_effect=units
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def _run(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    runner = entry.runtime_data.diagnosis
    assert runner.async_start_wallbox()
    assert runner._task is not None
    await runner._task
    await hass.async_block_till_done()


async def test_without_the_owners_leave_a_wallbox_run_is_refused(
    hass: HomeAssistant,
) -> None:
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(hass, box)
    before = dict(box.holding)

    assert not entry.runtime_data.diagnosis.async_start_wallbox()
    assert entry.runtime_data.diagnosis.wallbox_awaited() == []
    assert box.holding == before


async def test_a_wallbox_leave_an_older_version_stored_is_dropped(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Minor version 3 takes it off an inverter entry: no old leave writes."""
    box = charging_wallbox(charging=True)
    entry = await _setup_inverter(
        hass, sungrow_unit, box, **{CONF_CAPABILITY_TEST_WALLBOX: True}
    )
    before = dict(box.holding)

    assert entry.runtime_data.wallbox is not None
    assert CONF_CAPABILITY_TEST_WALLBOX not in entry.options
    assert not wbt.consented(entry)
    assert not entry.runtime_data.diagnosis.async_start_wallbox()
    assert entry.runtime_data.diagnosis.wallbox_awaited() == []
    assert box.holding == before


async def test_a_run_from_home_assistant_never_writes_to_the_wallbox(
    hass: HomeAssistant,
) -> None:
    """With the owner's leave too: the entry cannot tell it no inverter manages it."""
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass,
        box,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    before = dict(box.holding)
    writes: list[tuple[int, int]] = []
    real_write = box.write_register

    async def watching(address: int, value: int) -> Any:
        writes.append((address, value))
        return await real_write(address, value)

    assert wbt.consented(entry)
    assert not wbt.run_options(entry).standalone
    with patch.object(box, "write_register", watching):
        await _run(hass, entry)

    assert writes == []
    assert box.holding == before
    assert await wbt.async_leftover(hass, entry) is None


@pytest.mark.usefixtures("standalone")
async def test_a_run_writes_with_polling_held_off_and_puts_everything_back(
    hass: HomeAssistant,
) -> None:
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass,
        box,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    original = dict(box.holding)
    paused: list[bool] = []
    real_write = box.write_register

    async def watching(address: int, value: int) -> Any:
        paused.append(entry.runtime_data.polling_paused)
        return await real_write(address, value)

    with patch.object(box, "write_register", watching):
        await _run(hass, entry)

    assert paused and all(paused)
    assert not entry.runtime_data.polling_paused
    assert {k: box.holding[k] for k in original} == original
    # The snapshot was cleared once everything was back.
    assert await wbt.async_leftover(hass, entry) is None
    runner = entry.runtime_data.diagnosis
    assert runner.state.error is None
    assert runner._wallbox_folded is not None
    assert runner._wallbox_folded["runs"] == 1
    # A static wallbox cannot be judged, but the ledger knows what ran.
    assert "output current" in runner._wallbox_folded["checks"]


@pytest.mark.usefixtures("standalone")
async def test_a_wallbox_run_the_owner_stops_ends_stopped_with_everything_back(
    hass: HomeAssistant,
) -> None:
    """Auto repeat's wallbox run, stopped mid-write: no run left showing as running."""
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass,
        box,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    original = dict(box.holding)
    runner = entry.runtime_data.diagnosis
    writing = asyncio.Event()
    real_write = box.write_register

    async def first_write_hangs(address: int, value: int) -> Any:
        if not writing.is_set():
            writing.set()
            await asyncio.Event().wait()
        return await real_write(address, value)

    with patch.object(box, "write_register", first_write_hangs):
        assert runner.async_start_wallbox()
        await writing.wait()
        runner.async_stop()
        assert runner._task is not None
        with contextlib.suppress(asyncio.CancelledError):
            await runner._task
        await hass.async_block_till_done()

    assert not runner.state.running
    assert runner.state.stopped
    assert runner.state.error is None
    assert {k: box.holding[k] for k in original} == original
    # Everything is back, so nothing is left for a repair to write again.
    assert await wbt.async_leftover(hass, entry) is None


@pytest.mark.usefixtures("standalone")
async def test_home_assistant_s_stop_cancels_a_wallbox_run_and_everything_goes_back(
    hass: HomeAssistant,
) -> None:
    """Home Assistant stopping mid-run cancels the run; its restore goes first.

    Core closes every connection once its shutdown jobs are done or 20 s have
    passed. The run's shutdown job cancels the run's own task, whose restore
    is shielded, so it runs on the link still open; before, the job waited
    on a run nobody had asked to end, here for ever.
    """
    from .capability_test_helpers import async_run_shutdown_jobs

    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass,
        box,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    original = dict(box.holding)
    runner = entry.runtime_data.diagnosis
    writing = asyncio.Event()
    real_write = box.write_register

    async def first_write_lands_and_hangs(address: int, value: int) -> Any:
        if not writing.is_set():
            await real_write(address, value)
            writing.set()
            await asyncio.Event().wait()
        return await real_write(address, value)

    with patch.object(box, "write_register", first_write_lands_and_hangs):
        assert runner.async_start_wallbox()
        await writing.wait()
        assert {k: box.holding[k] for k in original} != original
        await async_run_shutdown_jobs(hass)
        assert runner._task is not None
        assert runner._task.done()
        assert runner._task.cancelled()
        await hass.async_block_till_done()

    assert {k: box.holding[k] for k in original} == original
    assert await wbt.async_leftover(hass, entry) is None


@pytest.mark.usefixtures("standalone")
async def test_a_stopped_run_that_left_a_setting_changed_raises_the_repair_now(
    hass: HomeAssistant,
) -> None:
    """Stopped by the owner, the restore failing: the repair is up at once.

    Not at the next restart -- the car may not charge tonight.
    """
    from modbus_connection import ModbusConnectionError

    from custom_components.sungrow_modbus.repairs import wallbox_issue_id
    from homeassistant.helpers import issue_registry as ir

    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass,
        box,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    runner = entry.runtime_data.diagnosis
    writing = asyncio.Event()
    real_write = box.write_register

    async def lands_then_link_goes(address: int, value: int) -> Any:
        if not writing.is_set():
            await real_write(address, value)
            writing.set()
            await asyncio.Event().wait()
        raise ModbusConnectionError("the link went away")

    with patch.object(box, "write_register", lands_then_link_goes):
        assert runner.async_start_wallbox()
        await writing.wait()
        runner.async_stop()
        with contextlib.suppress(asyncio.CancelledError):
            await runner._task
        await hass.async_block_till_done()

    assert await wbt.async_leftover(hass, entry) is not None
    assert ir.async_get(hass).async_get_issue(DOMAIN, wallbox_issue_id(entry))


@pytest.mark.usefixtures("standalone")
async def test_the_snapshot_is_on_disk_before_the_first_write(
    hass: HomeAssistant,
) -> None:
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass, box, **{CONF_CAPABILITY_TEST_WALLBOX: True}
    )
    seen: list[Any] = []
    real_write = box.write_register

    async def watching(address: int, value: int) -> Any:
        if not seen:
            seen.append(await wbt.async_leftover(hass, entry))
        return await real_write(address, value)

    with patch.object(box, "write_register", watching):
        await _run(hass, entry)

    assert seen[0] is not None
    assert wct.OUTPUT_CURRENT in seen[0]["touched"]
    assert seen[0]["raw"][wct.OUTPUT_CURRENT] == 160


@pytest.mark.usefixtures("standalone")
async def test_a_leftover_snapshot_is_put_back_before_a_new_run_takes_its_own(
    hass: HomeAssistant,
) -> None:
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass, box, **{CONF_CAPABILITY_TEST_WALLBOX: True}
    )
    # A run that died: the register holds its 6 A, the snapshot holds the house's.
    box.holding[wct.OUTPUT_CURRENT] = 60
    await wbt.snapshot_store(hass, entry).async_save(
        {"raw": {str(wct.OUTPUT_CURRENT): 160}, "touched": [wct.OUTPUT_CURRENT]}
    )
    writes: list[tuple[int, int]] = []
    real_write = box.write_register

    async def watching(address: int, value: int) -> Any:
        writes.append((address, value))
        return await real_write(address, value)

    with patch.object(box, "write_register", watching):
        await _run(hass, entry)

    assert writes[0] == (wct.OUTPUT_CURRENT, 160)
    assert box.holding[wct.OUTPUT_CURRENT] == 160


async def test_the_cap_is_never_above_the_rating_and_a_default_is_not_consent(
    hass: HomeAssistant,
) -> None:
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass, box, **{CONF_CAPABILITY_TEST_WALLBOX: True}
    )
    options = wbt.run_options(entry)

    assert options.leave
    assert options.max_amps == wbt.DEFAULT_WALLBOX_MAX_AMPS
    assert not options.cap_explicit

    with patch.object(wbt, "declared_standalone", lambda _entry: True):
        await _run(hass, entry)
    checks = entry.runtime_data.diagnosis._wallbox_folded["checks"]
    for name in ("below minimum", "above rating", "fallback"):
        assert checks[name]["verdict"] == wct.SKIPPED


@pytest.mark.usefixtures("standalone")
async def test_established_checks_are_left_out_of_the_next_run(
    hass: HomeAssistant,
) -> None:
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass, box, **{CONF_CAPABILITY_TEST_WALLBOX: True}
    )

    options = wbt.run_options(entry, frozenset({"output current", "phase"}))
    assert not options.current
    assert not options.phase
    assert options.start_stop


@pytest.mark.usefixtures("standalone")
async def test_the_counters_count_the_wallbox_with_the_inverters_checks(
    hass: HomeAssistant,
) -> None:
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass, box, **{CONF_CAPABILITY_TEST_WALLBOX: True}
    )
    runner = entry.runtime_data.diagnosis
    await _run(hass, entry)

    rows = runner.tests["summary"]
    assert any(name.startswith("wallbox ") for name in rows)


@pytest.mark.usefixtures("standalone")
async def test_auto_repeat_starts_a_wallbox_run_only_while_a_car_charges(
    hass: HomeAssistant,
) -> None:
    box = charging_wallbox(charging=False)
    entry = await setup_wallbox_capability_entry(
        hass, box, **{CONF_CAPABILITY_TEST_WALLBOX: True}
    )
    runner = entry.runtime_data.diagnosis
    from homeassistant.util import dt as dt_util

    with patch(
        "custom_components.sungrow_modbus.continuous.ledger.awaited", return_value=[]
    ):
        runner.continuous.async_turn_on()
        await hass.async_block_till_done()
        assert runner.continuous.runs_started == 0
        assert "waiting for the wallbox" in runner.continuous.waiting

        # A car plugs in and starts to charge.
        box.input[wct.CHARGING_STATUS_ADDRESS] = 3
        for address in (wct.PHASE_A_CURRENT, wct.PHASE_B_CURRENT, wct.PHASE_C_CURRENT):
            box.input[address] = 100
        await runner.entry.runtime_data.wallbox.async_refresh()
        runner.continuous._async_tick(dt_util.utcnow() + timedelta(minutes=3))
        assert runner._task is not None
        await runner._task
        await hass.async_block_till_done()

    assert runner.continuous.runs_started == 1
    assert runner._wallbox_folded is not None
    # The wallbox's slot is its own: the same slot starts no second run.
    assert runner.continuous._last_wallbox_slot == 0
    # And it sets no wait for the inverter's runs.
    assert runner.continuous._ready_at is None


async def test_a_wallbox_run_and_an_inverter_run_never_overlap(
    hass: HomeAssistant,
) -> None:
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass, box, **{CONF_CAPABILITY_TEST_WALLBOX: True}
    )
    runner = entry.runtime_data.diagnosis

    assert runner.async_start_wallbox()
    assert not runner.async_start_wallbox()
    assert not runner.async_start(capability_test=True)
    await runner._task
    await hass.async_block_till_done()


async def test_clearing_the_history_forgets_the_wallbox_runs(
    hass: HomeAssistant,
) -> None:
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass, box, **{CONF_CAPABILITY_TEST_WALLBOX: True}
    )
    runner = entry.runtime_data.diagnosis
    await _run(hass, entry)
    firmware = wbt.firmware_of(runner._wallbox_device())
    assert await wbt.async_ledger_runs(hass, entry, firmware)

    from homeassistant.util import dt as dt_util

    runner._async_observe_tick(dt_util.utcnow())
    observed = runner.wallbox_plausibility.observations
    assert observed

    await runner.async_clear_ledger()

    assert runner._wallbox_folded is None
    assert not await wbt.async_ledger_runs(hass, entry, firmware)
    # The readings' own evidence is not a run's, and waits for a car: it
    # stays, and `async_clear_readings` is what drops it.
    assert runner.wallbox_plausibility.observations == observed

    await runner.async_clear_readings()

    assert runner.wallbox_plausibility.observations == 0


def test_a_path_is_named_by_where_the_wallbox_is_read() -> None:
    class Entry:
        data: ClassVar[dict[str, Any]] = {}
        options: ClassVar[dict[str, Any]] = {}

    assert wbt.transport_of(Entry()) == "dongle"  # type: ignore[arg-type]
    # A wallbox entry of its own is always at its own address.
    Entry.data = {"kind": "wallbox"}
    assert wbt.transport_of(Entry()) == "tls"  # type: ignore[arg-type]


def test_a_dongle_gets_no_fresh_session() -> None:
    assert not wbt.EntryWallboxPort(object()).fresh
    assert ledger.fold_key({"transport": "dongle", "fresh_session": False}) == (
        "dongle",
        False,
        False,
    )


@pytest.mark.usefixtures("standalone")
async def test_a_wallbox_run_that_fails_on_a_fault_leaves_nothing_behind(
    hass: HomeAssistant,
) -> None:
    """The library put everything back first, so no snapshot refuses the next run."""
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass,
        box,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    original = dict(box.holding)
    runner = entry.runtime_data.diagnosis
    real_write = box.write_register
    faults = [KeyError("a fault")]

    async def lands_then_faults(address: int, value: int) -> Any:
        await real_write(address, value)
        if faults:
            raise faults.pop()

    with patch.object(box, "write_register", lands_then_faults):
        assert runner.async_start_wallbox()
        await runner._task
    await hass.async_block_till_done()

    assert "a fault" in runner.state.error
    assert box.holding == original
    assert await wbt.async_leftover(hass, entry) is None
    assert await wbt.snapshot_store(hass, entry).async_load() is None
