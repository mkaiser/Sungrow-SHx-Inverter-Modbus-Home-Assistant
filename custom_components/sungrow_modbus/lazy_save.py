"""A store written at most once per delay, however often its data changes.

Home Assistant's own `Store.async_delay_save` starts its delay again on every
call, so data that changes every minute and waits ten would reach the disk only
when Home Assistant stops, and a crash would lose days of it. Its pending write
belongs to one `Store` object, too: a new object per save writes every time,
and removing the file through another one leaves the old data's write pending.
So the owner of such data holds one of these for as long as it lives.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.core import callback
from homeassistant.helpers.storage import Store


class LazySave:
    """One store, and the data waiting to be written to it."""

    def __init__(self, store: Store[dict[str, Any]], delay: float) -> None:
        """Hold the store, and how long a change may wait, in seconds."""
        self._store = store
        self._delay = delay
        self._data: Callable[[], dict[str, Any]] | None = None

    @callback
    def async_later(self, data: Callable[[], dict[str, Any]]) -> None:
        """Have the data written once the delay is over, with what it is then.

        Also when Home Assistant stops before that.
        """
        waiting = self._data is not None
        self._data = data
        if not waiting:
            self._store.async_delay_save(self._take, self._delay)

    def _take(self) -> dict[str, Any]:
        """Return the waiting data, which is then no longer waiting."""
        data, self._data = self._data, None
        assert data is not None
        return data()

    async def async_now(self) -> None:
        """Write what is waiting, if anything is: the entry unloads."""
        if self._data is not None:
            await self._store.async_save(self._take())

    async def async_remove(self) -> None:
        """Delete the file, and drop what was waiting for it."""
        self._data = None
        await self._store.async_remove()
