"""The capability test of an SG, on the documented-device engine.

The library's `capability_test.documented` runs a table and puts it back; the
SG's table is `string_inverter.capability_test`. This keeps what has to
outlive a run, as `wallbox_capability_test.py` does for the wallbox:

* **the snapshot**, saved before the first write and removed only once every
  control is back. One left at setup is a house still carrying a test's
  values: it is reported in Repairs, never written at setup, and put back
  first by the next run or by the repair.
* **the ledger**: every run kept for the SG's firmware -- its type code, ARM
  and DSP -- for 30 days, folded per check into the diagnosis document.
* **the consents**: the limitation checks until switched off, start/stop only
  once switched on, from the entry's options.

The run itself is part B of the diagnosis (`diagnosis.py`), under the entry's
polling pause and with its controls held (`write_owner`).
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Mapping, Sequence
from datetime import timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from sungrow_modbus.capability_test import documented, documented_ledger as ledger
from sungrow_modbus.string_inverter import capability_test as sg

from .const import (
    CONF_CAPABILITY_TEST_SG_LIMITATION,
    CONF_CAPABILITY_TEST_SG_START_STOP,
    DEFAULT_CAPABILITY_TEST_SG_LIMITATION,
    DEFAULT_CAPABILITY_TEST_SG_START_STOP,
    DOMAIN,
)
from .coordinator import SungrowConfigEntry
from .write_owner import async_test_owns_writes

_LOGGER = logging.getLogger(__name__)

SNAPSHOT_KEY = f"{DOMAIN}.sg_capability_snapshot"
LEDGER_KEY = f"{DOMAIN}.sg_capability_ledger"
STORE_VERSION = 1

#: How many runs, and how old, the ledger keeps for one firmware.
LEDGER_MAX_RUNS = 50
LEDGER_MAX_AGE = timedelta(days=30)

#: The document's key for the folded runs.
DOCUMENT_KEY = "sg_capability_test"


def _store(hass: HomeAssistant, entry: SungrowConfigEntry, key: str) -> Store[Any]:
    return Store(hass, STORE_VERSION, f"{key}.{entry.entry_id}")


def snapshot_store(hass: HomeAssistant, entry: SungrowConfigEntry) -> Store[Any]:
    """Return this entry's SG snapshot store."""
    return _store(hass, entry, SNAPSHOT_KEY)


def ledger_store(hass: HomeAssistant, entry: SungrowConfigEntry) -> Store[Any]:
    """Return this entry's SG ledger store."""
    return _store(hass, entry, LEDGER_KEY)


class DevicePort:
    """The entry's own connection to its SG, as the engine's port."""

    #: One connection, no second session: a readback is read twice.
    fresh = False

    def __init__(self, device: Any) -> None:
        """Bind the SG the coordinators poll."""
        self._device = device

    async def read(self, space: str, address: int, count: int) -> list[int]:
        """Read on the entry's connection."""
        words: list[int] = await self._device.async_read_words(space, address, count)
        return words

    async def read_fresh(self, space: str, address: int, count: int) -> list[int]:
        """Read as `read`: `fresh` says there is no second session."""
        return await self.read(space, address, count)

    async def write(self, address: int, words: Sequence[int]) -> None:
        """Write raw holding words."""
        await self._device.async_write_words(address, list(words))


def consented(entry: SungrowConfigEntry) -> frozenset[str]:
    """Return the checks the owner allows, from the entry's options."""
    options = entry.options
    allowed: set[str] = set()
    if options.get(
        CONF_CAPABILITY_TEST_SG_LIMITATION, DEFAULT_CAPABILITY_TEST_SG_LIMITATION
    ):
        allowed |= sg.LIMITATION_CHECKS
    if options.get(
        CONF_CAPABILITY_TEST_SG_START_STOP, DEFAULT_CAPABILITY_TEST_SG_START_STOP
    ):
        allowed |= sg.START_STOP_CHECKS
    return frozenset(allowed)


def _device(entry: SungrowConfigEntry) -> Any:
    return entry.runtime_data.inverter_coordinator.device


def polled_sample(entry: SungrowConfigEntry) -> dict[str, Any]:
    """Return the SG as its coordinators last polled it, in `sg.sample`'s shape.

    What auto repeat judges `sg.NEEDS` against between runs: no read of its
    own. A field not polled yet is None, and no need is met by None.
    """
    device = _device(entry)

    def field(name: str) -> Any:
        try:
            return device.field(name)
        except AttributeError:
            return None

    rated = getattr(device.identity, "nominal_output_power", None)
    power = field("total_active_power")
    return {
        "state": field("work_state_raw"),
        "power": None if power is None else int(power),
        "rated_w": None if rated is None else int(rated),
    }


def left_changed(section: Mapping[str, Any] | None) -> bool:
    """Whether the latest run in a document's section left settings changed."""
    runs = (section or {}).get("runs") or []
    return bool(runs) and bool(
        runs[-1].get("not_restored") or runs[-1].get("code") == 5
    )


# -- the snapshot ---------------------------------------------------------------


async def async_leftover(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> dict[str, Any] | None:
    """Return a snapshot a run never finished with, or None."""
    data = await snapshot_store(hass, entry).async_load()
    if not data or not (data.get("touched") or data.get("stopped_at") is not None):
        return None
    return dict(data)


async def async_put_back(
    hass: HomeAssistant, entry: SungrowConfigEntry, leftover: dict[str, Any]
) -> documented.Outcome:
    """Put a leftover snapshot back on the SG, and return what came back."""
    restorer = documented.DocumentedCapabilityTest(DevicePort(_device(entry)), sg.TABLE)
    restorer.load_snapshot(leftover)
    return await restorer.async_restore()


async def async_restore_leftover(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> bool:
    """Put back what an unfinished run left, for the repair; True when done."""
    from .repairs import async_clear_documented

    leftover = await async_leftover(hass, entry)
    if leftover is None:
        async_clear_documented(hass, entry)
        return True
    async with (
        entry.runtime_data.async_paused(),
        async_test_owns_writes([entry], entry.title),
    ):
        outcome = await async_put_back(hass, entry, leftover)
    if outcome.code == 5:
        return False
    await snapshot_store(hass, entry).async_remove()
    async_clear_documented(hass, entry)
    return True


async def async_check_leftover(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """At setup: report a leftover in Repairs, and write nothing."""
    from .repairs import async_raise_documented

    leftover = await async_leftover(hass, entry)
    if leftover is not None:
        _LOGGER.warning(
            "%s: an SG capability test did not finish putting its settings back; "
            "see Repairs",
            entry.title,
        )
        async_raise_documented(hass, entry, leftover)


# -- the ledger ------------------------------------------------------------------


async def async_ledger_runs(
    hass: HomeAssistant, entry: SungrowConfigEntry, firmware: str
) -> list[dict[str, Any]]:
    """Return the kept runs for this firmware, oldest first, within the bounds."""
    data = await ledger_store(hass, entry).async_load()
    if not data or data.get("firmware") != firmware:
        return []
    cutoff = dt_util.utcnow() - LEDGER_MAX_AGE
    runs = [
        run
        for run in data.get("runs") or []
        if (when := dt_util.parse_datetime(str(run.get("read_at")))) is not None
        and when >= cutoff
    ]
    return runs[-LEDGER_MAX_RUNS:]


async def _async_ledger_add(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    firmware: str,
    block: dict[str, Any],
) -> list[dict[str, Any]]:
    """Keep a run that wrote; a dry run is shown, never kept."""
    runs = await async_ledger_runs(hass, entry, firmware)
    if not block.get("leave"):
        return [*runs, block]
    runs = [*runs, block][-LEDGER_MAX_RUNS:]
    await ledger_store(hass, entry).async_save({"firmware": firmware, "runs": runs})
    return runs


async def async_section(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> dict[str, Any] | None:
    """Return the kept runs as the document's section, or None if there are none."""
    runs = await async_ledger_runs(hass, entry, sg.firmware_key(_device(entry)))
    return ledger.document(runs) if runs else None


async def async_clear(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Forget the kept runs (the entry is being removed)."""
    await ledger_store(hass, entry).async_remove()


# -- the run ---------------------------------------------------------------------


def _all_back(test: documented.DocumentedCapabilityTest) -> bool:
    snapshot = test.snapshot
    return not snapshot["touched"] and snapshot["stopped_at"] is None


async def async_run(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    on_progress: Callable[[str], None] | None = None,
    skip: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Run the SG's checks the owner allows, and return the document's section.

    Called inside the diagnosis's polling pause. A leftover is put back first;
    one that will not go back refuses the run, because a new snapshot would
    record the test's values as the owner's. `skip` names checks kept runs
    already established, which auto repeat and *skip completed tests* leave
    out; nothing is left out of what the owner allows otherwise.
    """
    from .repairs import async_clear_documented, async_raise_documented

    device = _device(entry)
    firmware = sg.firmware_key(device)
    port = DevicePort(device)
    store = snapshot_store(hass, entry)
    options = documented.Options(leave=True, checks=consented(entry), skip=skip)

    async def keep(snapshot: dict[str, Any]) -> None:
        # Awaited before the write it precedes: a snapshot that reaches the
        # disk after the write describes a house already changed.
        await store.async_save({**snapshot, "taken_at": dt_util.utcnow().isoformat()})

    async with async_test_owns_writes([entry], entry.title):
        leftover = await async_leftover(hass, entry)
        if leftover is not None:
            _LOGGER.warning(
                "%s: an earlier SG capability test left settings changed; putting "
                "them back before this run",
                entry.title,
            )
            back = await async_put_back(hass, entry, leftover)
            if back.code == 5:
                async_raise_documented(hass, entry, leftover)
                outcome = documented.Outcome(
                    5,
                    (),
                    back.restores,
                    {"guard": "an earlier run's settings are not back"},
                )
                return await _async_finish(hass, entry, firmware, outcome, options)
            await store.async_remove()
            async_clear_documented(hass, entry)
        test = documented.DocumentedCapabilityTest(
            port, sg.TABLE, options, on_snapshot=keep, on_step=on_progress
        )
        _LOGGER.warning(
            "%s: running the SG capability test (%s). It writes the documented "
            "controls and puts each one back.",
            entry.title,
            ", ".join(sorted(options.checks)) or "nothing allowed: a dry run",
        )
        try:
            outcome = await test.async_run()
        except asyncio.CancelledError:
            # The engine finished its restore before this arrives.
            if _all_back(test):
                await store.async_remove()
            raise
    if outcome.code == 5:
        _LOGGER.error(
            "%s: the SG capability test could not put %s back; the snapshot is "
            "kept and the next run restores it first",
            entry.title,
            ", ".join(row.control for row in outcome.not_restored) or "the start",
        )
        leftover = await async_leftover(hass, entry)
        if leftover is not None:
            async_raise_documented(hass, entry, leftover)
    else:
        await store.async_remove()
        async_clear_documented(hass, entry)
    return await _async_finish(hass, entry, firmware, outcome, options)


async def _async_finish(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    firmware: str,
    outcome: documented.Outcome,
    options: documented.Options,
) -> dict[str, Any]:
    block = ledger.block(
        outcome,
        options,
        device=sg.TABLE.device,
        firmware=firmware,
        read_at=dt_util.utcnow().isoformat(timespec="seconds"),
    )
    runs = await _async_ledger_add(hass, entry, firmware, block)
    return ledger.document(runs)
