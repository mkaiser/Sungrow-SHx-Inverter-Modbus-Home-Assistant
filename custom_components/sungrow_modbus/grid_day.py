"""Keep the day's import and export over a restart, where they come from the totals.

`sungrow_modbus.hybrid_inverter.grid_day` watches the daily registers and works
the day out where one stands still. The total at midnight is known to nobody
else, so it is kept in `.storage/`, only while a register is at 0 beside a
rising total: an inverter whose counters work writes no file.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store
from sungrow_modbus import SungrowInverter

from .const import DOMAIN
from .coordinator import SungrowDataUpdateCoordinator
from .lazy_save import LazySave

STORAGE_VERSION = 1

#: How long a change may wait to be written, in seconds. What a crash loses is
#: the last total, which only matters across midnight.
SAVE_DELAY = 900


def store(hass: HomeAssistant, entry: ConfigEntry) -> Store[dict[str, Any]]:
    """Return the entry's file."""
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.grid_day.{entry.entry_id}")


async def async_restore(
    hass: HomeAssistant, entry: ConfigEntry, inverter: SungrowInverter
) -> None:
    """Take up what was kept, before the first poll adds to it."""
    if (kept := await store(hass, entry).async_load()) is not None:
        inverter.grid_day.restore(kept)


@callback
def async_keep(
    hass: HomeAssistant,
    entry: ConfigEntry,
    inverter: SungrowInverter,
    coordinator: SungrowDataUpdateCoordinator,
) -> None:
    """Write it after the polls that read the counters, and at unload."""
    save = LazySave(store(hass, entry), SAVE_DELAY)

    @callback
    def _polled() -> None:
        if inverter.grid_day.worth_keeping:
            save.async_later(inverter.grid_day.as_dict)

    entry.async_on_unload(coordinator.async_add_listener(_polled))
    entry.async_on_unload(save.async_now)
    _polled()
