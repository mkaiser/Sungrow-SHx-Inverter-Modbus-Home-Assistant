"""Interactive diagnosis of one entry: run them, keep them, put them in the document.

The library's `sungrow_modbus.interactive_diagnosis` says what each step watches and
how it is judged; this runs one at a time for an entry, from the dashboard
(`websocket.py`). **Read only**: one short read every `Step.interval` over
the entry's own connection, beside the coordinators' polls, which the link
serialises. A step never pauses polling: ten minutes of frozen entities
would cost more than the extra read.

**Refused** while a diagnosis runs or anything holds the entry's writes
(`write_owners`): a capability test's writes would be read as the owner's
change. A refusal is one of `REFUSALS`, a key of `strings.json`'s exceptions,
which the dashboard shows in the reader's language. A tick is skipped while
polling is paused, which a diagnosis or recording dump does to have the link
alone.

**A timeout or a lost link is a gap, an exception response is `refused`**
(`.wiki/wiki/concepts/failed-read-is-not-refusal.md`); after a gap the next
read waits by the contention back-off (`dump.CONTENTION_BACKOFF`).

**Kept** in `.storage/sungrow_modbus.interactive_diagnosis.<entry_id>`, per firmware
(`kept_firmware`): a firmware update starts the steps again, as it does the
capability test's runs. Every run is kept, up to `MAX_RUNS`; each goes into
the document's `interactive_diagnosis` section, behind the serial guard.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
import contextlib
import json
import logging
from typing import Any

from modbus_connection import ModbusError, ModbusExceptionError

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from sungrow_modbus import document_privacy, interactive_diagnosis as library
from sungrow_modbus.diagnosis import word_reader
from sungrow_modbus.dump import CONTENTION_BACKOFF

from .const import CONF_KIND, DOMAIN
from .kept_firmware import kept_under, to_keep

_LOGGER = logging.getLogger(__name__)

STORE_VERSION = 1

#: How many runs are kept for a firmware, newest last.
MAX_RUNS = 50


#: Why a step cannot start now, each a key of `strings.json`'s exceptions.
STEP_RUNNING = "interactive_step_running"
DIAGNOSIS_RUNNING = "interactive_step_during_diagnosis"
WRITING = "interactive_step_during_write"
REFUSALS = frozenset({STEP_RUNNING, DIAGNOSIS_RUNNING, WRITING})


class Refused(HomeAssistantError):
    """A step cannot start now; `translation_key`, one of `REFUSALS`, says why."""

    def __init__(self, key: str) -> None:
        """Carry the key, which the websocket command passes on to the card."""
        super().__init__(translation_domain=DOMAIN, translation_key=key)


def signal(entry_id: str) -> str:
    """Return the dispatcher signal a runner sends on every change."""
    return f"{DOMAIN}_interactive_diagnosis_{entry_id}"


def store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Return the store an entry's runs are kept in; removed with the entry."""
    return Store(hass, STORE_VERSION, f"{DOMAIN}.interactive_diagnosis.{entry_id}")


class InteractiveDiagnosisRunner:
    """One entry's interactive diagnosis: its steps, the one running, the kept runs."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: Any,
        device: Callable[[], Any],
        firmware: Callable[[], str | None],
        unit: Any = None,
    ) -> None:
        """Bind the entry, how to reach its device, and its firmware key."""
        self.hass = hass
        self.entry = entry
        self.steps = library.catalogue(str(entry.data.get(CONF_KIND)))
        self._device = device
        self._firmware = firmware
        self._unit = unit
        self._store = store(hass, entry.entry_id)
        self.results: list[dict[str, Any]] = []
        self.run: library.Run | None = None
        self._task: asyncio.Task[None] | None = None
        self._ending: str | None = None

    # ------------------------------------------------------------ kept runs

    async def async_load(self) -> None:
        """Read back the runs kept for the firmware the device has now."""
        data = await self._store.async_load()
        firmware = self._firmware() or ""
        if data is not None and kept_under(data, firmware) is not None:
            self.results = list(data.get("runs") or [])

    async def _async_save(self) -> None:
        await self._store.async_save(
            to_keep(self._firmware(), runs=self.results[-MAX_RUNS:])
        )

    def section(self) -> dict[str, Any] | None:
        """Return the document's section, or None where no step ran.

        Behind the serial guard: a typed number or a register's value is no
        serial, but nothing leaves this door unchecked.
        """
        if not self.results:
            return None
        section = library.section(self.results)
        device = self._device()
        serials = (self.entry.unique_id, getattr(device, "serial_number", None))
        if document_privacy.carries_serial(json.dumps(section), serials):
            _LOGGER.warning(
                "The interactive diagnosis steps carried a serial and were left out"
            )
            return None
        return section

    # ------------------------------------------------------------ the view

    def view(self) -> dict[str, Any]:
        """Return what the dashboard shows: each step, its runs, the one running."""
        running = self.run
        return {
            "steps": [
                {
                    **step.view(),
                    "status": (
                        "running"
                        if running is not None and running.step is step
                        else "done"
                        if any(result["id"] == step.id for result in self.results)
                        else "wanted"
                    ),
                    "runs": [
                        result for result in self.results if result["id"] == step.id
                    ][-3:],
                }
                for step in self.steps
            ],
            "running": None
            if running is None
            else {
                "id": running.step.id,
                "started": running.started,
                "typed": running.typed,
                "elapsed_s": round(self._elapsed(running)),
                "samples": [
                    {
                        "t_s": round(sample.t_s),
                        "values": sample.values,
                        "error": sample.error,
                        "refused": list(sample.refused),
                    }
                    for sample in running.samples[-60:]
                ],
                "changes": running.changes(),
            },
        }

    # ------------------------------------------------------------ running

    def _refusal(self) -> str | None:
        runtime = self.entry.runtime_data
        if self.run is not None:
            return STEP_RUNNING
        diagnosis = getattr(runtime, "diagnosis", None)
        if diagnosis is not None and diagnosis.state.running:
            return DIAGNOSIS_RUNNING
        if getattr(runtime, "write_owners", None):
            return WRITING
        return None

    def async_start(self, step_id: str, values: dict[str, Any]) -> None:
        """Start a step; raise Refused, or ValueError for a wrong value."""
        step = next((step for step in self.steps if step.id == step_id), None)
        if step is None:
            raise ValueError(f"No interactive diagnosis step {step_id} for this device")
        if (why := self._refusal()) is not None:
            raise Refused(why)
        typed = step.typed(values)
        self.run = library.Run(
            step,
            dt_util.utcnow().isoformat(timespec="seconds"),
            typed,
            self._firmware(),
        )
        self._ending = None
        self._task = self.entry.async_create_background_task(
            self.hass,
            self._async_watch(self.run),
            f"{DOMAIN} interactive diagnosis step {step_id}",
        )
        self._changed()

    def async_end(self, ended_by: str) -> None:
        """End the running step early: `done` or `cancelled`."""
        if self.run is None or self._task is None:
            return
        self._ending = ended_by
        self._task.cancel()

    async def async_shutdown(self) -> None:
        """End a running step as `restart`, kept."""
        if self.run is None or self._task is None:
            return
        self._ending = "restart"
        self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task

    def _elapsed(self, run: library.Run) -> float:
        started = dt_util.parse_datetime(run.started)
        return 0.0 if started is None else (dt_util.utcnow() - started).total_seconds()

    def _read(self) -> Callable[[str, int, int], Awaitable[list[int]]]:
        device = self._device()
        if device is not None:
            read: Callable[[str, int, int], Awaitable[list[int]]] = (
                device.async_read_words
            )
            return read
        if self._unit is not None:
            return word_reader(self._unit)
        raise ConnectionError("no connection to the device")

    async def _async_tick(self, run: library.Run) -> library.Sample:
        """Read each of the step's spans; a refused one leaves only its fields out."""
        t_s = self._elapsed(run)
        reads: list[list[int] | None] = []
        refused: list[str] = []
        for space, address, count in run.step.spans:
            try:
                reads.append(await self._read()(space, address, count))
            except ModbusExceptionError:
                reads.append(None)
                refused.extend(watch.field for watch in run.step.watching(space))
            except (ModbusError, TimeoutError, OSError):
                return library.Sample(t_s, error="gap")
        if all(words is None for words in reads):
            return library.Sample(t_s, error="refused")
        return library.Sample(t_s, run.step.decode(reads), refused=tuple(refused))

    async def _async_watch(self, run: library.Run) -> None:
        ended_by = "time"
        gaps = 0
        try:
            while self._elapsed(run) < run.step.limit.total_seconds():
                if getattr(self.entry.runtime_data, "polling_paused", False):
                    await asyncio.sleep(run.step.interval.total_seconds())
                    continue
                sample = await self._async_tick(run)
                run.samples.append(sample)
                self._changed()
                if sample.error == "gap":
                    if gaps >= len(CONTENTION_BACKOFF):
                        ended_by = "lost"
                        break
                    await asyncio.sleep(CONTENTION_BACKOFF[gaps])
                    gaps += 1
                    continue
                gaps = 0
                await asyncio.sleep(run.step.interval.total_seconds())
        except asyncio.CancelledError:
            ended_by = self._ending or "cancelled"
            if ended_by == "done":
                # The owner saw the change; the last reading is read now.
                run.samples.append(await self._async_tick(run))
        finally:
            self.results.append(
                run.result(dt_util.utcnow().isoformat(timespec="seconds"), ended_by)
            )
            self.run = None
            self._task = None
            await self._async_save()
            self._changed()

    def _changed(self) -> None:
        async_dispatcher_send(self.hass, signal(self.entry.entry_id))


def async_setup(
    hass: HomeAssistant,
    entry: Any,
    unit: Any = None,
    firmware_key: str | None = None,
) -> InteractiveDiagnosisRunner | None:
    """Give an entry its runner, where its kind has steps; None elsewhere.

    A kind with a documented capability test names its device and firmware
    through it; one without (a microinverter) is read over `unit`, and its
    firmware is the one read at setup (`firmware_key`).
    """
    from . import documented_capability_test as documented

    if not library.catalogue(str(entry.data.get(CONF_KIND))):
        return None
    kind = documented.kind_of(entry)
    if kind is None and unit is None:
        return None

    def device() -> Any:
        return None if kind is None else kind.device(entry)

    def firmware() -> str | None:
        if kind is None:
            return firmware_key
        polled = device()
        return None if polled is None else kind.firmware_key(polled)

    runner = InteractiveDiagnosisRunner(hass, entry, device, firmware, unit)
    entry.runtime_data.interactive_diagnosis = runner
    entry.async_on_unload(runner.async_shutdown)
    return runner


async def async_attach(document: dict[str, Any], entry: Any) -> None:
    """Put the entry's interactive diagnosis into a document, where it ran."""
    runner = getattr(
        getattr(entry, "runtime_data", None), "interactive_diagnosis", None
    )
    if runner is not None and (section := runner.section()) is not None:
        document["interactive_diagnosis"] = section
