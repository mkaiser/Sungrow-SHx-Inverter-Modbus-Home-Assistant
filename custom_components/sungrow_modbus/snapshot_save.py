"""Save a capability test's snapshot, or raise: the write it precedes must not happen.

Core's `Store.async_save` logs a failed write -- a full disk, a read-only
mount -- and returns as if the file were there, and while Home Assistant stops
it only schedules the write. The test engines write to the device as soon as a
save returns, so a snapshot that is not on the disk would leave a house with
changed settings and nothing to put them back from. So it is read back.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.json import json_bytes
from homeassistant.helpers.storage import Store
from homeassistant.util.json import json_loads


class SnapshotNotOnDiskError(HomeAssistantError):
    """The snapshot did not reach the disk; the log has core's reason."""


async def async_save_snapshot(
    hass: HomeAssistant, store: Store[Any], data: dict[str, Any]
) -> None:
    """Save `data` and return only once the file holds it.

    Read through a store of its own: the one that saved answers with what it
    has still to write, where that is pending.
    """
    await store.async_save(data)
    try:
        kept = await Store[Any](hass, store.version, store.key).async_load()
    except (HomeAssistantError, OSError) as err:
        raise SnapshotNotOnDiskError(
            f"the snapshot could not be read back ({type(err).__name__})"
        ) from err
    # Compared as JSON keeps it: a tuple comes back as a list.
    if kept != json_loads(json_bytes(data)):
        raise SnapshotNotOnDiskError("the snapshot did not reach the disk")
