"""A recording of one entry: its readings every minute, its raw words now and then.

The library's `sungrow_modbus.recording` turns samples and dumps into records;
this keeps them. It runs while *Diagnosis: recording* is on, writes nothing to
any device, and **resumes after a restart**: the switch remembers it was on,
and the records already kept are read back so the next one is a change
rather than a repeat. That is the difference from auto repeat, which never
switches itself back on because it is leave to write; a recording is not.

**Readings** come from what the entry's coordinators last polled, so a
sample costs no Modbus traffic. **Dumps** read the device's own bands raw,
under the entry's polling pause, so they never compete with a poll for a
link that takes few sessions -- and an iHomeManager's or a Logger's over the
entry's own connection, because each of their ports takes one. A Logger has
no coordinator; its readings are decoded from its dump.

**The file** is `.storage/sungrow_modbus/recording.<entry_id>.jsonl`, one
record a line, appended in the executor. It stops at `CAP_BYTES` and says so,
and is deleted with the entry or by *Diagnosis: clear recording*. The
diagnosis document carries it under `recording`, so *Diagnosis: start* and
*Download diagnostics* both hand it over.

Nothing here is published unmasked: readings leave out serial fields and any
serial's text, each dump is masked by its package and then cleared of any run
of words that spells a serial (`document_privacy.mask_serial_words`).
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
import logging
from pathlib import Path
from typing import Any

from modbus_connection import ModbusError

from homeassistant.components import persistent_notification
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.util import dt as dt_util
from sungrow_modbus import document_privacy, dump as register_dump, recording as library
from sungrow_modbus.model import Silent

from .const import DOMAIN
from .texts import async_cached_texts

_LOGGER = logging.getLogger(__name__)

#: How often the readings are sampled.
SAMPLE_EVERY = timedelta(minutes=1)

#: How often the raw bands are dumped, by kind. A hybrid's bands are large and
#: its dongle grants few sessions; a Logger's dump is also its readings.
DUMP_EVERY: dict[str, timedelta] = {
    "hybrid": timedelta(minutes=60),
    "string_inverter": timedelta(minutes=15),
    "wallbox": timedelta(minutes=15),
    "ihomemanager": timedelta(minutes=15),
    "logger": timedelta(minutes=5),
    "micro_inverter": timedelta(minutes=15),
}

#: The first dump waits this long after a start, so setup's own reads finish.
FIRST_DUMP_AFTER = timedelta(seconds=30)

#: The longest one recording dump holds the polling off. Bands it does not
#: reach are left out of that dump, never recorded as refused, and the next
#: dump starts from the beginning again.
DUMP_BUDGET = 120.0

#: Where a recording stops: big enough for weeks of an SG, a week of a hybrid.
CAP_BYTES = 50 * 1024 * 1024

#: Read raw words: (space, address, count) -> words.
Read = Callable[[str, int, int], Awaitable[list[int]]]


@dataclass
class Source:
    """What one entry is recorded from; built by `source_for`."""

    kind: str
    #: The devices sampled, by the prefix their fields are recorded under.
    devices: Callable[[], Mapping[str, Any]]
    #: Read words for a dump; None where nothing is dumped.
    read: Read | None
    #: The bands a dump reads.
    bands: tuple[tuple[str, int, int, str], ...] = ()
    #: Masks a raw dump the way the kind's own document does.
    mask: Callable[[dict[str, Any]], dict[str, Any]] = field(
        default=lambda raw: register_dump.masked(raw)
    )
    #: Readings decoded from a masked dump, where there is no coordinator.
    readings_of_dump: Callable[[dict[str, Any]], dict[str, Any]] | None = None
    #: The coordinators that poll the devices sampled.
    polled_by: Callable[[], Iterable[Any]] = tuple


def _flat(decoded: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Return a document's readings (`{name: {value, means, unit}}`) as values."""
    return {
        name: entry.get("means", entry.get("value"))
        for name, entry in decoded.items()
        if isinstance(entry, Mapping)
    }


def source_for(entry: Any, unit: Any = None) -> Source:
    """Return what this entry is recorded from, whatever its kind.

    `unit` is the Modbus unit of an iHomeManager, Logger or microinverter
    entry, which holds
    no device a dump could read through otherwise.
    """
    from homeassistant.const import CONF_PORT

    from .const import CONF_KIND, KIND_IHOMEMANAGER, KIND_MICRO_INVERTER

    runtime = entry.runtime_data

    if runtime.is_device_only and entry.data.get(CONF_KIND) == KIND_MICRO_INVERTER:
        from sungrow_modbus import micro_inverter
        from sungrow_modbus.diagnosis import word_reader

        micro_port = entry.data.get(CONF_PORT) or 0

        def devices_micro() -> dict[str, Any]:
            polled = runtime.micro_inverter
            return (
                {"micro_inverter": next(iter(polled.values())).device} if polled else {}
            )

        return Source(
            kind="micro_inverter",
            devices=devices_micro,
            polled_by=lambda: runtime.micro_inverter.values(),
            read=word_reader(unit) if unit is not None else None,
            bands=micro_inverter.BANDS,
            mask=lambda raw: micro_inverter.section(raw, port=micro_port)[
                "register_dump"
            ],
        )
    if runtime.is_device_only:
        from sungrow_modbus import ihomemanager, logger
        from sungrow_modbus.diagnosis import word_reader

        is_ihm = entry.data.get(CONF_KIND) == KIND_IHOMEMANAGER
        package = ihomemanager if is_ihm else logger
        port = entry.data.get(CONF_PORT) or 0

        def devices_247() -> dict[str, Any]:
            polled = runtime.ihomemanager
            return (
                {"ihomemanager": next(iter(polled.values())).device} if polled else {}
            )

        return Source(
            kind="ihomemanager" if is_ihm else "logger",
            devices=devices_247,
            polled_by=lambda: runtime.ihomemanager.values(),
            read=word_reader(unit) if unit is not None else None,
            bands=package.BANDS,
            mask=lambda raw: package.section(raw, port=port)["register_dump"],
            readings_of_dump=None
            if is_ihm
            else (lambda masked: _flat(package.readings(masked))),
        )
    if runtime.is_wallbox_only:
        wallbox = runtime.wallbox
        return Source(
            kind="wallbox",
            devices=lambda: {"wallbox": wallbox.device},
            polled_by=lambda: (wallbox,),
            read=wallbox.device.async_read_words,
            bands=register_dump.WALLBOX_TLS_BANDS,
            mask=lambda raw: register_dump.masked(raw, register_dump.WALLBOX_MASKED),
        )
    inverter = runtime.inverter_coordinator.device

    def devices() -> dict[str, Any]:
        found: dict[str, Any] = {"inverter": inverter}
        if runtime.battery is not None:
            found["battery"] = runtime.battery.device
        if runtime.wallbox is not None:
            found["wallbox"] = runtime.wallbox.device
        return found

    if runtime.is_string_inverter:
        from sungrow_modbus import string_inverter

        return Source(
            kind="string_inverter",
            devices=devices,
            polled_by=lambda: runtime.string_inverter.values(),
            read=inverter.async_read_words,
            bands=string_inverter.BANDS,
            mask=string_inverter.mask,
        )
    return Source(
        kind="hybrid",
        devices=devices,
        polled_by=lambda: runtime.coordinators.values(),
        read=inverter.async_read_words,
        bands=register_dump.DUMP_BANDS,
    )


def utc_stamp() -> str:
    """Return now in UTC to the second, as documents write it: `...T20:15:00Z`."""
    return dt_util.utcnow().isoformat(timespec="seconds").replace("+00:00", "Z")


class RecordingRunner:
    """Keeps one entry's recording: its timers, its file, its state."""

    def __init__(self, hass: HomeAssistant, entry: Any, source: Source) -> None:
        """Prepare a runner; nothing is read or written until `async_start`."""
        self.hass = hass
        self.entry = entry
        self.source = source
        self.path = Path(
            hass.config.path(".storage", DOMAIN, f"recording.{entry.entry_id}.jsonl")
        )
        self.active = False
        #: Why the last stretch stopped on its own (the cap), or None.
        self.stopped_why: str | None = None
        self.size = 0
        self._recording = library.Recording()
        self._loaded = False
        self._lock = asyncio.Lock()
        self._unsubs: list[CALLBACK_TYPE] = []
        self._dumping: asyncio.Task[None] | None = None
        #: Registers that went quiet in an earlier dump, so a later one does
        #: not wait out their timeout again while the polling is held off.
        self._silent = Silent()

    # -- state, for the entities -------------------------------------------

    @property
    def signal(self) -> str:
        """The diagnosis entities' signal: they show the recording too."""
        diagnosis = getattr(self.entry.runtime_data, "diagnosis", None)
        return getattr(diagnosis, "signal", f"{DOMAIN}_recording_{self.entry.entry_id}")

    def attributes(self) -> dict[str, Any]:
        """Return what the switch shows beside on and off."""
        return {
            "started": self._recording.started,
            "last": self._recording.last,
            "samples": self._recording.samples,
            "dumps": self._recording.dumps,
            "size_mb": round(self.size / 1024 / 1024, 2),
            "stopped_because": self.stopped_why,
        }

    @callback
    def _changed(self) -> None:
        async_dispatcher_send(self.hass, self.signal)

    # -- the file -----------------------------------------------------------

    def _read_records(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        records = []
        with self.path.open(encoding="utf-8") as lines:
            for line in lines:
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    # The line a crash cut short; everything before it stands.
                    continue
        return records

    def _append_lines(self, lines: list[str]) -> int:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as out:
            out.writelines(lines)
        return self.path.stat().st_size

    async def _async_load(self) -> None:
        if self._loaded:
            return
        records = await self.hass.async_add_executor_job(self._read_records)
        self._recording = library.Recording()
        self._recording.replay(records)
        self.size = (
            (await self.hass.async_add_executor_job(self.path.stat)).st_size
            if records
            else 0
        )
        self._loaded = True

    async def _async_write(self, *records: dict[str, Any] | None) -> None:
        kept = [record for record in records if record is not None]
        if not kept:
            return
        lines = [json.dumps(record, separators=(",", ":")) + "\n" for record in kept]
        async with self._lock:
            self.size = await self.hass.async_add_executor_job(
                self._append_lines, lines
            )
        if self.active and self.size >= CAP_BYTES:
            await self.async_stop("the recording reached its size limit")
            self._async_notify_cap()
        self._changed()

    # -- starting and stopping ----------------------------------------------

    async def async_start(self) -> None:
        """Start, or resume what the file already holds."""
        if self.active:
            return
        await self._async_load()
        if self.size >= CAP_BYTES:
            self.stopped_why = "the recording reached its size limit"
            self._changed()
            return
        self.active = True
        self.stopped_why = None
        await self._async_write(
            self._recording.start(
                utc_stamp(),
                {
                    "device": self.source.kind,
                    "sample_every_s": int(SAMPLE_EVERY.total_seconds()),
                    "dump_every_s": int(DUMP_EVERY[self.source.kind].total_seconds()),
                },
            )
        )
        self._unsubs.append(
            async_track_time_interval(self.hass, self._async_sample_tick, SAMPLE_EVERY)
        )
        if self.source.read is not None:
            self._unsubs.append(
                async_track_time_interval(
                    self.hass, self._async_dump_tick, DUMP_EVERY[self.source.kind]
                )
            )
            self._unsubs.append(
                async_call_later(self.hass, FIRST_DUMP_AFTER, self._async_dump_tick)
            )
        await self._async_sample_tick()

    async def async_stop(self, why: str = "stopped by the owner") -> None:
        """Stop, closing the stretch with a record; the file is kept."""
        if not self.active:
            return
        self._cancel_timers()
        self.active = False
        if why != "stopped by the owner":
            self.stopped_why = why
        await self._async_write(self._recording.stop(utc_stamp(), why))

    async def async_clear(self) -> None:
        """Delete everything recorded; a running recording starts afresh."""
        was_active = self.active
        self._cancel_timers()
        self.active = False
        async with self._lock:
            await self.hass.async_add_executor_job(self._delete)
        self._recording = library.Recording()
        self.size = 0
        self.stopped_why = None
        self._loaded = True
        if was_active:
            await self.async_start()
        self._changed()

    def _delete(self) -> None:
        self.path.unlink(missing_ok=True)

    @callback
    def _cancel_timers(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._dumping is not None and not self._dumping.done():
            self._dumping.cancel()
        self._dumping = None

    @callback
    def async_shutdown(self) -> None:
        """Stop the timers when the entry unloads, leaving no stop record.

        A restart is not the owner stopping it: the switch comes back on and
        the next start record marks the gap.
        """
        self._cancel_timers()
        self.active = False

    async def async_remove(self) -> None:
        """Delete the file, for an entry that is being removed."""
        await self.hass.async_add_executor_job(self._delete)

    # -- what is read ---------------------------------------------------------

    def _busy(self) -> bool:
        """Whether a diagnosis or capability test has the link to itself."""
        return bool(getattr(self.entry.runtime_data, "polling_paused", False))

    def _serials(self, devices: Mapping[str, Any]) -> list[str]:
        found: list[str] = []
        for device in devices.values():
            for name in ("serial_number", "own_serial"):
                value = getattr(device, name, None)
                if isinstance(value, str):
                    found.append(value)
            for name in getattr(device, "field_names", ()):
                if "serial" in name:
                    try:
                        value = device.field(name)
                    except (AttributeError, KeyError, TypeError, ValueError):
                        continue
                    if isinstance(value, str):
                        found.append(value)
        wallbox = getattr(self.entry.runtime_data, "wallbox", None)
        if wallbox is not None and isinstance(wallbox.own_serial, str):
            found.append(wallbox.own_serial)
        return found

    def _values(self) -> dict[str, Any]:
        devices = self.source.devices()
        values: dict[str, Any] = {}
        for prefix, device in devices.items():
            for name in sorted(getattr(device, "field_names", ())):
                try:
                    values[f"{prefix}.{name}"] = device.field(name)
                except (AttributeError, KeyError, TypeError, ValueError):
                    continue
        return library.masked_readings(values, self._serials(devices))

    async def _async_sample_tick(self, _now_: datetime | None = None) -> None:
        if not self.active or self._busy() or self.source.readings_of_dump is not None:
            return
        if not any(one.last_update_success for one in self.source.polled_by()):
            # The device keeps its last values, and they are no new reading.
            return
        await self._async_write(self._recording.sample(utc_stamp(), self._values()))

    async def _async_dump_tick(self, _now_: datetime | None = None) -> None:
        if not self.active or self._busy():
            return
        if self._dumping is not None and not self._dumping.done():
            return
        self._dumping = self.hass.async_create_background_task(
            self._async_dump(), f"{DOMAIN} recording dump {self.entry.entry_id}"
        )

    async def _async_dump(self) -> None:
        read = self.source.read
        assert read is not None
        try:
            async with self.entry.runtime_data.async_paused():
                raw = await register_dump.async_dump(
                    read,
                    bands=self.source.bands,
                    budget=DUMP_BUDGET,
                    silent=self._silent,
                )
        except (ModbusError, TimeoutError, OSError) as err:
            _LOGGER.debug("%s: a recording dump failed: %s", self.entry.title, err)
            return
        if not register_dump.answered(raw):
            # The link, not the device: a dump of nothing records nothing.
            return
        masked = document_privacy.mask_serial_words(
            self.source.mask(dict(raw)), self._serials(self.source.devices())
        )
        del raw
        at = utc_stamp()
        records = [self._recording.dump(at, masked)]
        if self.source.readings_of_dump is not None:
            records.append(
                self._recording.sample(
                    at,
                    library.masked_readings(
                        self.source.readings_of_dump(masked), self._serials({})
                    ),
                )
            )
        if self.active:
            await self._async_write(*records)

    # -- handing it over -------------------------------------------------------

    async def async_section(self) -> dict[str, Any] | None:
        """Return the `recording` section of a document, or None if empty."""
        records = await self.hass.async_add_executor_job(self._read_records)
        if not records:
            return None
        return library.document(records)

    @callback
    def _async_notify_cap(self) -> None:
        texts = async_cached_texts(self.hass)
        persistent_notification.async_create(
            self.hass,
            texts("notice_recording_full"),
            title=texts("notice_title_recording", title=self.entry.title),
            notification_id=f"{DOMAIN}_recording_{self.entry.entry_id}",
        )

    @callback
    def async_notify_stopped(self) -> None:
        """Say where the recording went, once the owner stopped it."""
        texts = async_cached_texts(self.hass)
        persistent_notification.async_create(
            self.hass,
            texts("notice_recording_stopped"),
            title=texts("notice_title_recording", title=self.entry.title),
            notification_id=f"{DOMAIN}_recording_{self.entry.entry_id}",
        )


async def async_attach(document: dict[str, Any], entry: Any) -> None:
    """Put the entry's recording into a document, where there is one."""
    runner = getattr(getattr(entry, "runtime_data", None), "recording", None)
    if runner is None:
        return
    section = await runner.async_section()
    if section is not None:
        document["recording"] = section


@callback
def async_setup(hass: HomeAssistant, entry: Any, unit: Any = None) -> RecordingRunner:
    """Give an entry its recording runner; the switch starts it."""
    runner = RecordingRunner(hass, entry, source_for(entry, unit))
    entry.runtime_data.recording = runner
    entry.async_on_unload(runner.async_shutdown)
    return runner
