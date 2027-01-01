"""No snapshot on the disk, no write: a failed save in Home Assistant stops the test.

Core's `Store.async_save` logs a full disk and returns, so the engines, which
write as soon as a save returns, would have written with nothing to put the
house back from (`custom_components/sungrow_modbus/snapshot_save.py`).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest

from custom_components.sungrow_modbus import (
    capability_test,
    documented_capability_test as dct,
    wallbox_capability_test as wbt,
)
from custom_components.sungrow_modbus.const import CONF_CAPABILITY_TEST_WALLBOX
from custom_components.sungrow_modbus.snapshot_save import (
    SnapshotNotOnDiskError,
    async_save_snapshot,
)
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.helpers import storage
from homeassistant.util.file import WriteError
from sungrow_modbus.capability_test import base
from sungrow_modbus.string_inverter import capability_test as sg
from sungrow_modbus.wallbox import capability_test as wct

from .capability_test_helpers import setup_capability_entry
from .conftest import InstantClock
from .test_sg_capability_test import Clock, _sg_with_a_leftover
from .wallbox_capability_helpers import charging_wallbox, setup_wallbox_capability_entry

KEY = "sungrow_modbus.test_snapshot"


def _full_disk(failing: Callable[[str], bool]) -> Any:
    """Fail core's write of the stores `failing` names, as a full disk does."""
    real = storage.Store._async_write_data

    async def write(self: storage.Store[Any], data: dict[str, Any]) -> None:
        if failing(self.key):
            raise WriteError("No space left on device")
        await real(self, data)

    return patch.object(storage.Store, "_async_write_data", write)


def _store(hass: HomeAssistant) -> storage.Store[dict[str, Any]]:
    return storage.Store(hass, 1, KEY)


async def test_a_save_that_reached_the_disk_returns(hass: HomeAssistant) -> None:
    """A tuple and an integer key come back as JSON keeps them, and still match."""
    data = {"raw": {5: 1}, "touched": ("a", "b"), "value": 0.1}
    await async_save_snapshot(hass, _store(hass), data)
    assert await _store(hass).async_load() == {
        "raw": {"5": 1},
        "touched": ["a", "b"],
        "value": 0.1,
    }


@pytest.mark.parametrize("earlier", [None, {"touched": []}])
async def test_a_save_core_only_logged_raises(
    hass: HomeAssistant, earlier: dict[str, Any] | None
) -> None:
    """Also over an earlier snapshot, which the failed write leaves in place."""
    if earlier is not None:
        await async_save_snapshot(hass, _store(hass), earlier)
    with _full_disk(KEY.__eq__), pytest.raises(SnapshotNotOnDiskError):
        await async_save_snapshot(hass, _store(hass), {"touched": ["ems_mode"]})


async def test_a_save_only_scheduled_while_stopping_raises(hass: HomeAssistant) -> None:
    store = _store(hass)
    hass.set_state(CoreState.stopping)
    try:
        with pytest.raises(SnapshotNotOnDiskError):
            await async_save_snapshot(hass, store, {"touched": ["ems_mode"]})
    finally:
        hass.set_state(CoreState.running)
        store._async_cleanup_final_write_listener()


async def test_the_inverters_test_writes_nothing_on_a_full_disk(
    hass: HomeAssistant, ready_unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(base, "RealClock", InstantClock)
    entry = await setup_capability_entry(hass, ready_unit)
    sent: list[Any] = []
    ready_unit.on_write(sent.append)

    key = capability_test._store(hass, entry).key
    with _full_disk(key.__eq__):
        block = await capability_test.CapabilityTestRunner(hass, entry).async_run()

    assert sent == []
    assert "SnapshotNotOnDiskError" in block["conditions"]["snapshot_not_saved"]


async def test_the_wallboxs_test_writes_nothing_on_a_full_disk(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(wct, "RealClock", InstantClock)
    monkeypatch.setattr(wbt, "declared_standalone", lambda _entry: True)
    box = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(
        hass, box, **{CONF_CAPABILITY_TEST_WALLBOX: True}
    )
    sent: list[Any] = []
    box.on_write(sent.append)

    with _full_disk(wbt.snapshot_store(hass, entry).key.__eq__):
        runner = entry.runtime_data.diagnosis
        assert runner.async_start_wallbox()
        assert runner._task is not None
        await runner._task
        await hass.async_block_till_done()

    assert sent == []


async def test_an_sgs_test_writes_nothing_on_a_full_disk(hass: HomeAssistant) -> None:
    entry, unit, written = _sg_with_a_leftover(hass)
    unit.holding = {5005: 0xCF, 5006: 0x55, 5007: 1000}
    with (
        patch(
            "custom_components.sungrow_modbus.entry_setup.async_get_unit",
            return_value=unit,
        ),
        patch("sungrow_modbus.capability_test.documented.RealClock", Clock),
        patch.object(
            dct, "consented", return_value=frozenset(c.name for c in sg.TABLE.checks)
        ),
        _full_disk(dct.snapshot_store(hass, entry).key.__eq__),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        block = await dct.async_run(hass, entry)

    assert "did not reach the disk" in str(block)
    assert written == []
