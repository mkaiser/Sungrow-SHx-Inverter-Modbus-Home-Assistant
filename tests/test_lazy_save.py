"""Data that changes every minute is written at most once per delay.

Home Assistant's delayed save starts its delay again on every call, and its
pending write belongs to one `Store` object (`lazy_save`).
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.sungrow_modbus.capability_test import plausibility_store
from custom_components.sungrow_modbus.lazy_save import LazySave
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .capability_test_helpers import setup_capability_entry

KEY = "sungrow_modbus.test_lazy_save"


@pytest.fixture
def written() -> Any:
    """Count the writes that reach a store's file, by key."""
    keys: list[str] = []
    original = Store._async_handle_write_data

    async def _count(self: Store[Any], *args: Any) -> None:
        keys.append(self.key)
        await original(self, *args)

    with patch.object(Store, "_async_handle_write_data", _count):
        yield keys


async def test_a_change_every_minute_is_written_every_ten(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, written: list[str]
) -> None:
    save = LazySave(Store(hass, 1, KEY), 600)
    for minute in range(31):
        save.async_later(lambda minute=minute: {"minute": minute})
        freezer.tick(timedelta(minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    assert 2 <= written.count(KEY) <= 3
    kept = await Store[dict[str, Any]](hass, 1, KEY).async_load()
    assert kept is not None and kept["minute"] >= 18


async def test_what_is_removed_is_not_written_afterwards(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, written: list[str]
) -> None:
    save = LazySave(Store(hass, 1, KEY), 600)
    save.async_later(lambda: {"old": True})
    await save.async_remove()
    await save.async_now()
    freezer.tick(timedelta(minutes=20))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert KEY not in written


async def test_an_unload_writes_the_readings_for_the_next_setup(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    runner._async_observe_tick(dt_util.utcnow())
    observed = runner.plausibility.observations
    assert observed

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    kept = await plausibility_store(hass, entry).async_load()
    assert kept is not None
    assert kept["state"]["observations"] == observed
