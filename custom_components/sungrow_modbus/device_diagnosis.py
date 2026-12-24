"""The diagnosis of a device that is not an inverter: read it, publish it.

The inverter's `DiagnosisRunner` is built around the inverter: the block read
test, the capability test, auto repeat, a ledger. A wallbox at its own
address, an iHomeManager, a Logger or a microinverter has none of that.
Their diagnosis only reads: it dumps the device's bands, builds the library's
document for it -- the same document the terminal scripts write -- and offers
it for download.

The runner keeps the inverter runner's surface where the diagnosis entities
read it (`state`, `signal`, `mode`, `continuous`, `async_start`, `async_stop`,
`async_announce_start`, `entry`), so the start and stop buttons and the three
sensors work unchanged. The download view serves `state.document` as it does
for an inverter.

**An iHomeManager has a capability test of its own**, its documented table
(`documented_capability_test.IHOMEMANAGER`): an extended run reads it, then
runs the table and puts it back, and auto repeat is the inverter's scheduler
(`continuous.ContinuousCapabilityTest`) on its ledger. A wallbox at its own
address has its own runner, and a Logger only reads, until it has a table.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import datetime
import logging
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.util import dt as dt_util
from sungrow_modbus import (
    diagnosis_document as diagnosis,
    document_privacy,
    document_sections,
    dump as register_dump,
)

from . import recording
from .const import (
    CONF_DIAGNOSIS_COMMENT,
    CONF_PUBLISH_ADDRESS,
    CONF_REPORTER,
    DIAGNOSIS_ISSUE_URL,
    DIAGNOSIS_MODE_READ_ONLY,
    DOMAIN,
    LINK_VALID,
)
from .coordinator import SungrowConfigEntry
from .documented_runs import DocumentedRuns
from .kept_firmware import FOLLOW_EVERY, kept_for
from .network_records import async_network_names
from .texts import async_cached_texts

_LOGGER = logging.getLogger(__name__)

#: What a builder reports progress with: a fraction and the step's words.
Progress = Callable[[float, str], None]

#: Reads the device whole and returns its document, or raises.
Builder = Callable[[Progress], Awaitable[dict[str, Any]]]

#: Turns a finished document into the notification's summary lines.
Summary = Callable[[dict[str, Any]], str]


class _NeverRepeats:
    """Auto repeat, for a device that has nothing to repeat."""

    active = False
    waiting = ""

    def next_start(self, _now: datetime) -> None:
        return None

    def attributes(self) -> dict[str, Any]:
        return {}

    @callback
    def async_turn_off(self, _why: str) -> None:
        return None


class NoLink(Exception):
    """The device answered nothing: the link, not the device. No document."""


class DeviceDiagnosisRunner(DocumentedRuns):
    """Owns one non-inverter entry's diagnosis: starts it, tracks it, announces it."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: SungrowConfigEntry,
        build: Builder,
        summary: Summary,
    ) -> None:
        """Prepare a runner. Nothing runs until `async_start`."""
        # Imported here: `diagnosis.py` imports the platforms' helpers, and
        # the state class is all this needs from it.
        from .continuous import ContinuousCapabilityTest
        from .diagnosis import SIGNAL_DIAGNOSIS, DiagnosisState
        from .documented_capability_test import kind_of

        self.hass = hass
        self.entry = entry
        self.state = DiagnosisState()
        self.signal = SIGNAL_DIAGNOSIS.format(entry.entry_id)
        self.mode = DIAGNOSIS_MODE_READ_ONLY
        #: Whether this device has a capability test: a table of its own.
        self.documented_tests = kind_of(entry) is not None
        #: No inverter checks, no wallbox beside it: auto repeat here is the
        #: documented table's alone (`continuous._documented_tick`).
        self.inverter_tests = False
        self.wallbox_present = False
        #: Kept runs of its own test, for this firmware, oldest first.
        self.documented_runs: list[dict[str, Any]] = []
        #: As on the inverter's runner: leave out established checks in a
        #: single run; auto repeat always does. Set by its switch.
        self.skip_established = True
        self.continuous: Any = (
            ContinuousCapabilityTest(hass, entry, self)  # type: ignore[arg-type]
            if self.documented_tests
            else _NeverRepeats()
        )
        self._build = build
        self._summary = summary
        self._task: asyncio.Task[None] | None = None
        self._lapsed: CALLBACK_TYPE | None = None
        self._stop_requested = False

    @callback
    def _set(self, **changes: Any) -> None:
        ended = self.state.running and changes.get("running") is False
        self.state = replace(self.state, **changes)
        async_dispatcher_send(self.hass, self.signal)
        if ended and self.continuous.active:
            # As on the inverter's runner: say what it waits for now.
            self.continuous.async_run_ended()

    @callback
    def async_notify(self) -> None:
        """Tell the entities something changed that is not in the state."""
        async_dispatcher_send(self.hass, self.signal)

    async def async_load_ledger(self) -> None:
        """Take the runs kept from before a restart, for this firmware."""
        if not self.documented_tests:
            return

        if not self._has_device():
            return
        await self.async_load_documented_runs()
        self.entry.async_on_unload(
            async_track_time_interval(
                self.hass, self._async_follow_firmware, FOLLOW_EVERY
            )
        )

    async def _async_follow_firmware(self, _now: datetime) -> None:
        """Start the kept runs again once the device reports other firmware.

        Setup compares too, but a device is updated while Home Assistant runs,
        and until the next restart auto repeat would leave out every check the
        old firmware settled.
        """
        from . import documented_capability_test as documented

        if self.state.running or self._documented_firmware is None:
            return
        keep_under = kept_for(
            self._documented_firmware, documented.firmware_of(self.entry)
        )
        if keep_under is not None:
            self._documented_firmware = keep_under
            return
        _LOGGER.info("%s: new firmware, so its tests start again", self.entry.title)
        await self.async_load_documented_runs()
        self.async_notify()

    def _has_device(self) -> bool:
        from . import documented_capability_test as documented

        kind = documented.kind_of(self.entry)
        return kind is not None and kind.device(self.entry) is not None

    @property
    def has_capability_test(self) -> bool:
        """Whether the device has a test of its own: an iHomeManager, not a Logger."""
        return self.documented_tests and self._has_device()

    def worth_sending(self) -> list[dict[str, Any]]:
        """Return no reasons: an inverter's firmware table is all they weigh."""
        return []

    @callback
    def async_start(self, *, capability_test: bool = False, **_: Any) -> bool:
        """Begin a read, and the device's own test after it if asked and it has one."""
        if capability_test and not self.has_capability_test:
            _LOGGER.warning(
                "%s has no capability test; only the read-only diagnosis runs",
                self.entry.title,
            )
            return False
        if self._task is not None and not self._task.done():
            return False
        self._async_cancel_lapse()
        self._stop_requested = False
        self._set(
            running=True,
            fraction=0.0,
            step=None,
            started=dt_util.now(),
            finished=None,
            extended=capability_test,
            error=None,
            fields_read=None,
            part="diagnosis",
            stopped=False,
        )
        self._task = self.entry.async_create_background_task(
            self.hass,
            self._async_run(capability_test),
            name=f"sungrow diagnosis {self.entry.entry_id}",
        )
        return True

    @callback
    def async_stop(self) -> None:
        """End auto repeat and the run in flight.

        A read is simply cancelled. The capability test's engine finishes its
        restore before a cancellation reaches past it, as on an SG.
        """
        self.continuous.async_turn_off("stopped by the owner")
        if self._task is not None and not self._task.done():
            self._stop_requested = True
            self._task.cancel()

    @callback
    def async_announce_start(self, mode: str) -> None:
        """Say what started, until the result replaces it."""
        from .const import DIAGNOSIS_MODE_AUTO_REPEAT, DIAGNOSIS_MODE_EXTENDED

        texts = async_cached_texts(self.hass)
        if mode == DIAGNOSIS_MODE_EXTENDED:
            message = (
                f"{texts('notice_start_extended')}\n\n"
                f"{texts('notice_start_background')}"
            )
        elif mode == DIAGNOSIS_MODE_AUTO_REPEAT:
            message = (
                f"{texts('notice_start_auto_repeat')}\n\n"
                f"{texts('notice_start_background')}"
            )
        else:
            message = f"{texts('notice_start_read_only')} {texts('notice_start_tells')}"
        persistent_notification.async_create(
            self.hass,
            message,
            title=texts("notice_title_started", title=self.entry.title),
            notification_id=self._notification_id,
        )

    async def _async_run(self, capability_test: bool = False) -> None:
        try:
            async with self.entry.runtime_data.async_paused():
                document = await self._build(
                    lambda fraction, step: self._set(
                        fraction=fraction * (0.5 if capability_test else 1.0),
                        step=step,
                    )
                )
                if self.documented_tests and self._has_device():
                    await self._async_documented(document, capability_test)
            await recording.async_attach(document, self.entry)
        except asyncio.CancelledError:
            if not self._stop_requested:
                raise
            self._set(
                running=False,
                step=None,
                fraction=None,
                stopped=True,
                finished=dt_util.now(),
                part=None,
            )
            return
        except Exception as err:  # a button press must not crash the loop
            _LOGGER.exception("Diagnosis failed for %s", self.entry.title)
            self._set(
                running=False,
                step=None,
                fraction=None,
                finished=dt_util.now(),
                error=f"{type(err).__name__}: {err}",
                part=None,
            )
            return
        self._set(
            running=False,
            step=None,
            fraction=1.0,
            finished=dt_util.now(),
            error=None,
            document=document,
            part=None,
            fields_read=_fields(document),
        )
        self._async_offer(document)

    async def _async_documented(
        self, document: dict[str, Any], capability_test: bool
    ) -> None:
        """Run the device's own test after its read, or attach the kept runs."""
        from . import documented_capability_test as documented
        from .diagnosis import LEFT_CHANGED, PART_B

        kind = documented.kind_of(self.entry)
        assert kind is not None
        if capability_test:
            self._set(part=PART_B, fraction=0.5)
            section: dict[str, Any] | None = await documented.async_run(
                self.hass,
                self.entry,
                on_progress=lambda label: self._set(step=f"{PART_B}: {label}"),
                skip=self._documented_established(),
                futile=self._documented_futile(),
            )
        else:
            section = await documented.async_section(self.hass, self.entry)
        if section is None:
            return
        document[kind.document_key] = section
        self.documented_runs = list(section.get("runs") or [])
        if capability_test and documented.left_changed(section):
            # The next run would save the test's values as the owner's.
            self.continuous.async_turn_off(LEFT_CHANGED)

    @callback
    def _async_offer(self, document: dict[str, Any]) -> None:
        """Offer the document, as the inverter's diagnosis does (`diagnosis.py`)."""
        from .download import async_download_url

        url = async_download_url(self.hass, self.entry)
        lapses = dt_util.now() + LINK_VALID
        texts = async_cached_texts(self.hass)
        # Raw HTML with `target`: `DiagnosisRunner._async_offer_the_document`
        # says why a markdown link does nothing here.
        link = f'<a href="{url}" target="_blank">{texts("notice_download")}</a>'
        persistent_notification.async_create(
            self.hass,
            f"{self._summary(document)}\n\n"
            f"{texts('notice_link', link=link, time=lapses.strftime('%H:%M'))}\n\n"
            f"{texts('notice_send', url=DIAGNOSIS_ISSUE_URL)}",
            title=texts("notice_title_finished", title=self.entry.title),
            notification_id=self._notification_id,
        )
        self._lapsed = async_call_later(self.hass, LINK_VALID, self._async_mark_lapsed)

    @callback
    def _async_mark_lapsed(self, _now: datetime) -> None:
        self._lapsed = None
        if self.state.document is None:
            return
        texts = async_cached_texts(self.hass)
        persistent_notification.async_create(
            self.hass,
            f"{self._summary(self.state.document)}\n\n"
            f"{texts('notice_expired')}\n\n"
            f"{texts('notice_send', url=DIAGNOSIS_ISSUE_URL)}",
            title=texts("notice_title_finished", title=self.entry.title),
            notification_id=self._notification_id,
        )

    @property
    def _notification_id(self) -> str:
        return f"{DOMAIN}_diagnosis_{self.entry.entry_id}"

    @callback
    def _async_cancel_lapse(self) -> None:
        if self._lapsed is not None:
            self._lapsed()
            self._lapsed = None

    @callback
    def async_shutdown(self) -> None:
        """Drop the pending timer and any read in flight when the entry unloads."""
        self._async_cancel_lapse()
        self.continuous.async_turn_off("the entry was unloaded")
        if self._task is not None and not self._task.done():
            self._task.cancel()


def _fields(document: dict[str, Any]) -> int:
    """Count the decoded readings in whichever section the document carries."""
    for key in ("wallbox", "ihomemanager", "logger", "micro_inverter"):
        section = document.get(key)
        if isinstance(section, dict):
            return len(section.get("readings") or {})
    return 0


def testimony(entry: SungrowConfigEntry) -> tuple[dict[str, str], str]:
    """Return what the owner said, and the address tail they allowed."""
    options = entry.options
    said = {
        "reporter": options.get(CONF_REPORTER) or "anonymous",
        "comment": options.get(CONF_DIAGNOSIS_COMMENT, ""),
    }
    tail = document_privacy.address_tail(
        entry.data.get(CONF_HOST, ""), bool(options.get(CONF_PUBLISH_ADDRESS, False))
    )
    return said, tail


def wallbox_builder(entry: SungrowConfigEntry) -> Builder:
    """Return the read of a wallbox at its own address, over TLS.

    The bands are cut to measured starts (`dump.WALLBOX_TLS_BANDS`): over TLS a
    read must start on a data point's first register. Masked and stood in by
    the library (`document_sections.wallbox_from_dump`), so this document and
    the one `wallbox_direct.py` writes cannot differ in what they publish.
    """

    async def build(progress: Progress) -> dict[str, Any]:
        coordinator = entry.runtime_data.wallbox
        assert coordinator is not None
        device = coordinator.device
        bands = register_dump.WALLBOX_TLS_BANDS
        total = register_dump.block_count(bands)

        def on_block(done: int, _total: int, why: str) -> None:
            progress(done / max(total, 1), f"reading {why} ({done} of {total})")

        raw = await register_dump.async_dump(
            device.async_read_words, on_progress=on_block, bands=bands
        )
        section = document_sections.wallbox_from_dump(device.unit_id, raw, path="tls")
        # Counted after the mask: a lone word of the serial is no reading, and
        # the document would hold nothing (wiki: device-wallbox).
        if not register_dump.answered(section["register_dump"]):  # type: ignore[arg-type]
            raise NoLink(
                "the wallbox gave no reading; another client, such as an "
                "iHomeManager, may hold its port. Try Diagnosis: start again "
                "in a few minutes"
            )
        port = entry.data.get(CONF_PORT)
        said, tail = testimony(entry)
        return diagnosis.wallbox_document(
            command_line=f"{diagnosis.COLLECTED_BY_INTEGRATION} diagnosis",
            read_at=recording.utc_stamp(),
            user_inputs=said,
            address_tail=tail,
            connection={"protocol": "Modbus TCP inside TLS", "port": port},
            wallbox=section,
            network_names=await async_network_names(coordinator.hass, entry),
        )

    return build


def wallbox_summary(document: dict[str, Any]) -> str:
    """Say what a wallbox document holds, in the notification's words."""
    section = document.get("wallbox") or {}
    readings = section.get("readings") or {}
    model = (readings.get("model_name") or {}).get("value") or "wallbox"
    stand_in = section.get("serial_anonymized_hashed") or "anon-…"
    return (
        f"- **{model}**, read at its own address over TLS.\n"
        f"- {len(readings)} values decoded.\n"
        f"- Published as `{stand_in}` — a stand-in, not its serial number."
    )


def unit_247_builder(entry: SungrowConfigEntry, unit: Any, package: Any) -> Builder:
    """Return the read of an iHomeManager or Logger at unit 247, or a microinverter.

    `package` is the library's `ihomemanager`, `logger` or `micro_inverter`:
    its `BANDS`, `section` and `document` are what `ihomemanager_direct.py`
    writes, so a
    document from here and one from the terminal cannot differ. Any text in a
    register no field reads is masked there, in case it is a serial.
    """
    from sungrow_modbus.diagnosis import word_reader

    from .const import CONF_TLS

    async def build(progress: Progress) -> dict[str, Any]:
        bands = package.BANDS
        total = register_dump.block_count(bands)

        def on_block(done: int, _total: int, why: str) -> None:
            progress(done / max(total, 1), f"reading {why} ({done} of {total})")

        raw = await register_dump.async_dump(
            word_reader(unit), on_progress=on_block, bands=bands
        )
        if not register_dump.answered(raw):
            raise NoLink(f"the {package.DOCUMENT} answered none of its registers")
        port = entry.data.get(CONF_PORT)
        section = package.section(raw, port=port)
        del raw
        said, tail = testimony(entry)
        tls = bool(entry.data.get(CONF_TLS, False))
        document: dict[str, Any] = package.document(
            command_line=f"{diagnosis.COLLECTED_BY_INTEGRATION} diagnosis",
            read_at=recording.utc_stamp(),
            user_inputs=said,
            address_tail=tail,
            connection={
                "protocol": "Modbus TCP inside TLS" if tls else "Modbus TCP",
                "port": port,
            },
            **{package.DOCUMENT: section},
        )
        return document

    return build


def micro_inverter_summary(document: dict[str, Any]) -> str:
    """Say what a microinverter document holds."""
    section = document.get("micro_inverter") or {}
    readings = section.get("readings") or {}
    model = (readings.get("model") or {}).get("value") or "Microinverter"
    stand_in = section.get("serial_anonymized_hashed") or "anon-…"
    answered = register_dump.answered(section.get("register_dump") or {})
    return (
        f"- **{model}**, read raw at unit {section.get('unit')}: "
        f"{answered} registers answered.\n"
        f"- Published as `{stand_in}` — a stand-in, not its serial number.\n"
        f"- {len(section.get('masked_text') or [])} other text field(s) masked, "
        "in case one is a serial number."
    )


def unit_247_summary(document: dict[str, Any]) -> str:
    """Say what an iHomeManager or Logger document holds."""
    kind = str(document.get("document") or "device")
    section = document.get(kind) or {}
    readings = section.get("readings") or {}
    masked = section.get("masked_text") or []
    name = "iHomeManager" if kind == "ihomemanager" else "Logger"
    return (
        f"- **{name}** at unit 247, port {section.get('port')}.\n"
        f"- {len(readings)} values decoded.\n"
        f"- {len(masked)} undocumented text field(s) masked, in case one is a "
        "serial number."
    )
