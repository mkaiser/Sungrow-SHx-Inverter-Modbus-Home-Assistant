"""The shield every capability test's restore runs behind.

The restore is never budgeted, never deadlined and never skipped
(`.wiki/wiki/concepts/capability-test-restore.md`). Home Assistant cancels a
background task when an entry unloads or the instance stops, and the owner's
*Diagnosis: stop* is a cancellation too; a restore cut short there is the one
outcome the tests exist to prevent. So the restore runs as its own task, and
this end absorbs **every** cancellation until it is done -- a bounded number
gives way on the next one and left a restore half done -- then passes the
cancellation on, so a run cancelled in its restore stops there and does not
go on into a restart.

One place for it: the inverter's engine, the documented-device engine and
both wallbox tests await their restores through `shielded`.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable
import logging

_LOGGER = logging.getLogger(__name__)


async def shielded[T](coro: Awaitable[T], name: str) -> T:
    """Await `coro` to its end, however often the caller is cancelled meanwhile.

    `name` says whose restore it is, in the warning each absorbed cancellation
    logs. Returns what `coro` returned; raises `CancelledError` afterwards if
    any cancellation arrived while it ran.
    """
    task = asyncio.ensure_future(coro)
    cancelled = False
    while True:
        try:
            result = await asyncio.shield(task)
        except asyncio.CancelledError:
            if task.done():
                raise
            cancelled = True
            _LOGGER.warning("%s: cancelled, but the restore continues", name)
            continue
        if cancelled:
            raise asyncio.CancelledError
        return result
