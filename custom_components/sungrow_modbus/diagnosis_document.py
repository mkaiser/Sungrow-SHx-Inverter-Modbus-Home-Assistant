"""A capability diagnosis, from a running integration rather than a terminal.

The evidence this project reasons from lives in `device-diagnosis/`, and
it comes from a handful of houses. Not because nobody else would help: a
terminal diagnosis needs a machine that can reach the inverter and a command
line, and most people who have a Sungrow have neither to hand.

Somebody who has set this integration up has the hard part already — a working,
identified connection to their inverter. This turns it into a document, in
exactly the format `device-diagnosis/scripts/python/sungrow_diagnosis.py` writes,
so one generator keeps building `doc/compatibility.md` from both and a reading
from somebody who only ever clicked a button counts the same as one from a
terminal.

Two callers build it. The **Diagnosis: start** button (`diagnosis.py`)
builds the full document in the background and offers it as a signed
download. The **diagnostics download** builds a cheaper one in its
`diagnosis` section: Home Assistant already has a button that produces a
JSON file a user attaches to an issue, it works on an entry with no entities,
and nothing here has to write to disk or ask for a path.

Three honest limits, each recorded *in* the document rather than left for a
reader to discover:

* **It may be taken under contention.** Home Assistant polls this inverter;
  that is what it is for, and contention and a register fault are hard to
  tell apart from the result. The button holds this entry's coordinators off
  for the run (`SungrowRuntimeData.async_paused`); the diagnostics download
  does not. Either way the document says which in a `contention` section of
  its own, as a measurement rather than as testimony: the integration knows
  precisely what it was doing.
* **The block read test runs from the button, never from the download.**
  That measurement is what `src/sungrow_modbus/hybrid_inverter/layout.py` is ever
  changed from, and it costs every block of the poll times three rounds plus
  narrowing -- fine for a background task with a progress bar, too long for a
  download somebody is waiting on. So a document from **Download diagnostics**
  carries none, and says so under `contention`.
* **Nothing is asked that the owner has not been asked.** The testimony no
  register can answer — which cable, whether a proxy is in the path, whether
  the address may be published — comes from the options flow and defaults to
  empty. Empty means *the question was not put*, which is a different
  statement from an answer of "unknown", and the format has always kept those
  apart.

The tables, the schema, the stand-in and the transport vocabulary all come
from `sungrow_modbus.diagnosis_document`, so this and the standalone diagnosis cannot
drift apart on what a probe is called or what a serial becomes.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
import json
import logging
from typing import Any, Protocol

from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from sungrow_modbus import (
    block_test,
    diagnosis as diagnosis_api,
    diagnosis_document as diagnosis,
    document_probes,
    document_sections,
    document_transport,
    dump as register_dump,
    read_framing,
    string_inverter,
    wallbox as wallbox_reader,
)
from sungrow_modbus.battery.device import PUBLISHED_NAMES as BATTERY_NAMES
from sungrow_modbus.diagnosis import render_summary, summary_lines

from . import recording
from .const import (
    CONF_DIAGNOSIS_BATTERY,
    CONF_DIAGNOSIS_COMMENT,
    CONF_DIAGNOSIS_DUMP,
    CONF_DIAGNOSIS_OTHER_INVERTER,
    CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL,
    CONF_DIAGNOSIS_POLLERS,
    CONF_DIAGNOSIS_PROXY,
    CONF_DIAGNOSIS_TRANSPORT,
    CONF_EXPORT_WRITE_SCALE_FIRMWARE,
    CONF_EXPORT_WRITE_SCALE_PROBE,
    CONF_REPORTER,
    DEFAULT_DIAGNOSIS_DUMP,
)
from .coordinator import SungrowConfigEntry
from .diagnosis import Progress
from .network_records import async_network_names
from .texts import Texts

_LOGGER = logging.getLogger(__name__)


class Step(Protocol):
    """What each read of a diagnosis reports: the label the step sensor shows.

    `counted` is False for a read `planned_steps` could not count up front,
    which moves the label and not the bar.
    """

    def __call__(self, label: str, counted: bool = True) -> None:
        """Report one read."""


def summarise(texts: Texts, document: dict[str, Any]) -> str:
    """Return the library's summary of a document, in the notification's words.

    The library says what the summary holds (`summary_lines`), and each line
    is its `summary_<key>` sentence here, so the bullets read in the language
    of the paragraphs around them.
    """
    return render_summary(
        summary_lines(document),
        lambda key, **values: texts(f"summary_{key}", **values),
    )


def planned_steps(
    dumping: bool,
    block_reads: int = 0,
    *,
    wallbox: bool = False,
    energybridge: bool = False,
) -> int:
    """Count the reads a diagnosis will report progress for, before it starts.

    Every probe, and one step for assembling what the
    coordinators already hold -- assembly is a single step because it does no
    reading and is the only part that cannot stall. `block_reads` is the block
    read test's countable share, from `block_test.planned_steps`; its
    narrowing is not counted, because how much there is depends on what
    fails.

    The dump's share is counted here rather than discovered as it goes, because
    a bar whose total grows halfway through is worse than no bar: with the dump
    on it is most of the bar, so getting it wrong would not be a rounding
    error. A caller sharing one bar between this and the capability test needs the
    number without starting a diagnosis, which is why it is a function.

    An inverter entry's wallbox is the one behind its dongle, read with the
    dongle's bands; a wallbox at its own address is an entry of its own, with a
    read of its own (`device_diagnosis.wallbox_builder`). An EnergyBridge's
    window is read whether or not the dump is on (`_async_meter`).
    """
    total = len(document_probes.PROBES) + 1 + block_reads
    if energybridge:
        total += register_dump.block_count(register_dump.METER_BANDS)
    if dumping:
        total += register_dump.block_count()
        if wallbox:
            total += register_dump.block_count(register_dump.WALLBOX_BANDS)
    return total


def _testimony(options: Mapping[str, Any]) -> dict[str, str]:
    """Return everything a person typed, so a claim cannot be misread as a reading.

    Kept together and named for what it is: the document separates what was
    *measured* from what was *said*, and a reader who cannot tell the two apart
    will eventually quote one as the other.

    `other_inverter` is the case that proves the distinction is not pedantry. A
    non-Sungrow inverter on the same meter makes `load_power` low by exactly
    its own output, because the Sungrow computes house load from its own output
    plus grid import -- while every register answers normally. The inverter
    cannot see the thing that is confusing it, so only the owner can say, and
    an empty answer means the question was not put rather than that the answer
    was no.
    """
    return {
        "reporter": options.get(CONF_REPORTER) or "anonymous",
        "comment": options.get(CONF_DIAGNOSIS_COMMENT, ""),
        "battery": options.get(CONF_DIAGNOSIS_BATTERY, ""),
        "transport": options.get(CONF_DIAGNOSIS_TRANSPORT, ""),
        "modbus_proxy": options.get(CONF_DIAGNOSIS_PROXY, ""),
        # What the owner says about anything *else* polling. What this Home
        # Assistant does is not testimony and is measured separately.
        "other_pollers": options.get(CONF_DIAGNOSIS_POLLERS, ""),
        "other_inverter": options.get(CONF_DIAGNOSIS_OTHER_INVERTER, ""),
        "other_inverter_detail": options.get(CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL, ""),
    }


async def async_build(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    options: dict[str, Any] | None = None,
    on_progress: Progress | None = None,
    *,
    allow_dump: bool = False,
    allow_block_test: bool = False,
    allow_network_names: bool = False,
) -> dict[str, Any]:
    """Return one publishable diagnosis document for this entry.

    `options` overrides the entry's own, for building a document from
    testimony that is not saved yet. Both callers use the entry's saved
    options; tests pass it, since changing an entry's options reloads it.

    `on_progress(fraction, step)` is called after each read that can be
    counted, so a device page can show how far along a diagnosis is and what it
    is reading. Counted rather than timed: the same diagnosis is under a second
    on a cable and a quarter of an hour over a VPN, and only the number of
    reads is known in advance. Optional, because diagnostics downloads build
    the same document with nobody watching.

    `allow_dump` is what makes the owner's `diagnosis_register_dump` option
    count, and it is a separate argument rather than being read straight from
    the options for one reason: **the caller decides whether it can afford
    five minutes.** The diagnosis button can -- it is a background task with a
    progress bar and a notification at the end. The diagnostics download
    cannot: it is a button somebody waits on, so it leaves this False and the
    option has no effect there, however the owner set it.

    `allow_network_names` adds what the device says about itself beside
    Modbus (`network_records`): a two-second mDNS browse, a reverse-DNS
    lookup and an ARP read. Both the button's and the download's, since two
    seconds is affordable and the two documents should not differ in it.

    `allow_block_test` is the same decision for the block read test, which is
    not an option at all: the diagnosis button always runs it and the download
    never does. It runs **first**, before the probes, because it is the
    measurement that only means anything on an idle link -- the probes and the
    dump are themselves reads.

    Nothing here writes, and part B's result is not an argument: the diagnosis
    runner attaches it after part A with `attach_capability_test`. So the
    diagnostics download, which builds this same document from this same
    code, cannot acquire the power to write by inheriting a default.
    """
    runtime = entry.runtime_data
    if options is None:
        options = dict(entry.options)
    if runtime.is_string_inverter:
        return await _async_build_string_inverter(
            hass, entry, options, on_progress, allow_network_names
        )
    device = next(iter(runtime.coordinators.values())).device

    # Asked for and affordable are two different things; see the docstring.
    dumping = allow_dump and bool(
        options.get(CONF_DIAGNOSIS_DUMP, DEFAULT_DIAGNOSIS_DUMP)
    )

    # The denominator, so a fraction means something; `planned_steps` says
    # what it counts and why it is counted up front.
    blocks = await block_test.inverter_blocks() if allow_block_test else []
    total = planned_steps(
        dumping,
        block_test.planned_steps(blocks) if blocks else 0,
        wallbox=runtime.wallbox is not None,
        energybridge=runtime.energybridge is not None,
    )
    done = 0

    def step(label: str, counted: bool = True) -> None:
        nonlocal done
        if counted:
            done += 1
        if on_progress is not None:
            on_progress(done / total, label)

    blocks_measured = (
        await block_test.measure(device.async_read_words, blocks, step=step)
        if blocks
        else None
    )
    collected = await diagnosis_api.async_capability_diagnosis(
        _EntrySource(runtime, device, dumping, step), on_failure=_lost
    )
    step("assembling the document")

    # Same keys and shapes as `sungrow_diagnosis.py` writes, through the same
    # builder, so `doc/compatibility.md` and anybody reading a document need
    # not know which producer made it. The builder masks the dump and checks
    # part B's block for the serial; a caller cannot hand it either unshaped.
    document = diagnosis.assemble_document(
        command_line=f"{diagnosis.COLLECTED_BY_INTEGRATION} diagnostics",
        read_at=recording.utc_stamp(),
        user_inputs=_testimony(options),
        host=entry.data.get(CONF_HOST, ""),
        device_type_code=device.device_type_code,
        output_type=device.output_type,
        serial=collected.serial or "",
        firmware=collected.firmware,
        connection=collected.connection,
        readings=collected.readings,
        capability_probes=collected.capability_probes,
        contention=_contention(runtime, block_test_run=blocks_measured is not None),
        register_dump=collected.register_dump,
        read_framing=collected.read_framing,
        wallbox=collected.wallbox,
        meter=collected.meter,
        block_read_test=(
            block_test.document(blocks_measured)
            if blocks_measured is not None
            else None
        ),
        battery_pack=collected.battery_pack,
        steps_lost={str(step): why for step, why in collected.failed.items()},
        network_names=(
            await async_network_names(hass, entry, [collected.serial])
            if allow_network_names
            else None
        ),
    )
    attach_export_scale(document, entry, device)
    return document


async def _async_build_string_inverter(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    options: Mapping[str, Any],
    on_progress: Progress | None,
    allow_network_names: bool,
) -> dict[str, Any]:
    """Return an SG's document: its own map read raw, as the terminal writes it.

    The dump always runs, download included: it is the evidence for a map
    nothing has measured, and `dump.SG_BANDS` is a dozen reads. No probes, no
    block test, no capability test: each asks the hybrid's map. The serial is
    read from the dump and masked out of it before anything else sees it.
    """
    device = entry.runtime_data.inverter_coordinator.device
    total = register_dump.block_count(string_inverter.BANDS) + 1

    def on_block(done: int, blocks: int, why: str) -> None:
        if on_progress is not None:
            on_progress(
                done / total, f"reading raw registers: {why} ({done} of {blocks})"
            )

    raw = await register_dump.async_dump(
        device.async_read_words, on_progress=on_block, bands=string_inverter.BANDS
    )
    if on_progress is not None:
        on_progress((total - 1) / total, "assembling the document")
    serial = string_inverter.serial(raw) or device.serial_number
    firmware = string_inverter.firmware(raw)
    dump = string_inverter.mask(raw)
    del raw
    return string_inverter.document(
        command_line=f"{diagnosis.COLLECTED_BY_INTEGRATION} diagnostics",
        read_at=recording.utc_stamp(),
        user_inputs=_testimony(options),
        host=entry.data.get(CONF_HOST, ""),
        device=string_inverter.device_block(dump, serial),
        firmware=firmware,
        connection={
            "protocol": "Modbus TCP",
            "port": entry.data.get(CONF_PORT),
            "unit": device.unit_id,
        },
        string_inverter=string_inverter.section(dump, unit=device.unit_id),
        network_names=(
            await async_network_names(hass, entry, [serial])
            if allow_network_names
            else None
        ),
    )


def attach_export_scale(document: dict[str, Any], entry: Any, device: Any) -> None:
    """Put the export limit's measured write scale into a document, if known.

    The export limit entity measures it on its first write and keeps the
    record in the entry's data; nothing here writes to ask. A record not
    measured on both firmware strings this document names (2582 and 13250)
    is left out, because a firmware update is what changes the answer (#763)
    -- the block would otherwise describe a firmware the document does not.
    Absent, it says "not asked", as it does in a terminal diagnosis run
    without `--export-scale`.
    """
    block = entry.data.get(CONF_EXPORT_WRITE_SCALE_PROBE)
    if not block:
        return
    measured_on = entry.data.get(CONF_EXPORT_WRITE_SCALE_FIRMWARE)
    if measured_on != list(device.firmware_strings):
        return
    serial = device.serial_number or ""
    # Anonymous by construction -- watts, a word, the reply -- and checked
    # anyway, as part B's block is at its door.
    if serial and serial in json.dumps(block, default=str):
        _LOGGER.error("Not publishing the export scale block: it carries the serial")
        return
    document["export_scale"] = dict(block)


class _EntrySource:
    """How a running entry collects each step of a diagnosis.

    The order is the library's (`async_capability_diagnosis`). The identity, the
    firmware and the decoded readings come from what the coordinators already
    polled: reading them again would spend requests on an inverter that grants
    very few sessions, and could disagree with the entities on the same page.
    """

    def __init__(self, runtime: Any, device: Any, dumping: bool, step: Step) -> None:
        self.runtime = runtime
        self.device = device
        self.dumping = dumping
        self.step = step

    async def identity(self) -> tuple[str | None, dict[str, str | None]]:
        return self.device.serial_number, document_sections.firmware_section(
            self.device
        )

    async def readings(self) -> dict[str, Any]:
        return _readings(self.runtime, self.device)

    async def probes(self) -> tuple[dict[str, list[int]], dict[str, str]]:
        return await _async_probe_words(
            self.device,
            self.step,
            document_probes.probes_without(self.device.skipped_components()),
        )

    async def connection(self, collected: Any) -> dict[str, Any]:
        answered_6100 = collected.probe_states.get(
            document_probes.DIRECT_ONLY_LABEL, document_probes.State.NO_ANSWER
        )
        module = collected.firmware.get("communication_module")
        return document_transport.connection_block(str(answered_6100), module)

    async def register_dump(self) -> dict[str, Any] | None:
        return await _async_dump(self.device, self.step) if self.dumping else None

    async def read_framing(self, collected: Any) -> dict[str, Any]:
        return await _async_read_framing(self.device, collected, self.step)

    async def battery(self, _collected: Any) -> dict[str, Any] | None:
        return await _async_battery_pack(self.runtime)

    async def wallbox(self, _collected: Any) -> dict[str, Any] | None:
        return await _async_wallbox(self.runtime, self.dumping, self.step)

    async def meter(self, _collected: Any) -> dict[str, Any] | None:
        return await _async_meter(self.runtime, self.step)


def _lost(step: diagnosis_api.Step, error: BaseException) -> None:
    """Log a step the link lost; the document is published without it."""
    _LOGGER.warning(
        "Diagnosis step %s lost to %s; the document is written without it",
        step,
        type(error).__name__,
    )


def attach_capability_test(
    document: dict[str, Any], block: dict[str, Any], device: Any
) -> None:
    """Put part B's result into a document part A already built.

    The diagnosis runs part B *after* part A, so the block does not exist yet
    when `async_build` is called. The package's door checks it for the
    serial on the way in, exactly as `assemble_document` does.
    """
    diagnosis.attach_capability_test(document, block, serial=device.serial_number or "")


async def _async_dump(device: Any, step: Step) -> dict[str, Any]:
    """Sweep the raw address bands, reporting each block as a step.

    The band's reason -- "the block a WiNet-S does not forward" -- is what the
    step sensor shows, rather than an address. Somebody watching a five-minute
    bar wants to know what is being looked for, and an address tells them
    nothing they can check.
    """

    def on_block(done: int, total: int, why: str) -> None:
        step(f"reading raw registers: {why} ({done} of {total})")

    return await register_dump.async_dump(device.async_read_words, on_progress=on_block)


async def _async_read_framing(
    device: Any, collected: Any, step: Step
) -> dict[str, Any]:
    """Read the dump's holding words alone, through the module, as a step.

    `read_framing.wanted` decides it runs; the step sensor counts the words.
    The bar does not: how many there are is known only once the dump has
    answered, after `planned_steps` set its total.
    """
    holding = (collected.register_dump or {}).get("holding") or {}

    def on_word(done: int, total: int) -> None:
        step(f"reading settings one at a time ({done} of {total})", counted=False)

    return await read_framing.async_compare(
        device.async_read_words, holding, on_progress=on_word
    )


async def _async_probe_words(
    device: Any,
    step: Step | None = None,
    probes: Iterable[tuple[str, str, int, int, str]] | None = None,
) -> tuple[dict[str, list[int]], dict[str, str]]:
    """Read every curated probe once: raw words and states.

    One attempt each, unlike the terminal diagnosis's three: this connection is
    shared with the coordinators, and a probe that retries holds every one of
    them off for as long as it waits.
    """
    return await diagnosis_api.async_probe_words(
        device.async_read_words, probes, attempts=lambda _label: 1, on_probe=step
    )


def _contention(runtime: Any, *, block_test_run: bool = False) -> dict[str, Any]:
    """State what this Home Assistant was doing while the document was made.

    The standalone diagnosis asks an owner whether anything else was polling.
    Here the answer is known: this entry's coordinators poll the same
    connection, and `coordinators_paused` says whether the run held them off
    -- the diagnosis button does, the diagnostics download does not. Saying
    which components and how often lets a reader judge a dropped block when
    they were not held off: a component on a five-second tier is a very
    different neighbour to one on ten minutes.
    """
    paused = bool(getattr(runtime, "polling_paused", False))
    return {
        "polled_by": (
            "this Home Assistant, held off for the run"
            if paused
            else "this Home Assistant, throughout"
        ),
        "components": len(runtime.coordinators),
        "intervals_seconds": sorted(
            {
                interval
                for component in runtime.coordinators
                if (interval := runtime.interval_of(component)) is not None
            }
        ),
        # Read at the time of the run, not assumed: the diagnosis button holds
        # the tiers off, a diagnostics download does not.
        "coordinators_paused": paused,
        "block_read_test": (
            "run, before the probes, with this entry's polling held off; see "
            "block_read_test"
            if block_test_run
            else "not run: it reads every block of the poll three times plus "
            "narrowing, which the diagnosis button affords and a diagnostics "
            "download does not"
        ),
    }


def _readings(runtime: Any, device: Any) -> dict[str, Any]:
    """Every decoded value, and what did not read, in the diagnosis's shape."""
    return document_sections.readings_section(
        device,
        (
            component
            for component, coordinator in runtime.coordinators.items()
            if coordinator.data is not None and component in coordinator.data.failed
        ),
    )


async def _async_battery_pack(runtime: Any) -> dict[str, Any] | None:
    """Return the pack's own registers, when one answered on this endpoint.

    The poll leaves the per-module block unread, so the diagnosis reads it here,
    once, and with the poll's own components reports what failed -- the
    terminal diagnosis's section, whichever producer wrote it.
    """
    coordinator = runtime.battery
    if coordinator is None:
        return None
    section = await _async_pack_section(coordinator.device)
    if section is None:
        return None
    # The packs after the first, which no device maps yet: this reading is
    # what confirms their map (T-347 (Second battery pack)).
    further = [
        more
        for pack in runtime.further_packs
        if (more := await _async_pack_section(pack)) is not None
    ]
    if further:
        section["further_packs"] = further
    return section


async def _async_pack_section(device: Any) -> dict[str, Any] | None:
    """Read one pack whole, module block included, into its section."""
    report = await device.async_update(diagnosis=True)
    failed = [
        f"{BATTERY_NAMES[attribute]} ({type(error).__name__})"
        for attribute, error in report.failed.items()
    ]
    return document_sections.battery_pack_section(
        device,
        device.unit_id,
        failed,
        unanswered_fields=device.fields_of(report.failed),
    )


async def _async_wallbox(
    runtime: Any, dumping: bool, step: Step
) -> dict[str, Any] | None:
    """Return the wallbox's section, when one answered behind this endpoint.

    The diagnosis's shape, from the library's decoder, so a document from the
    device page and one from `sungrow_diagnosis.py` read the same: `unit` and
    per-field `readings`, plus the masked `register_dump` of its 206 addresses
    when the owner's dump option is on. Without it, one read per component
    -- the spans the poll already covers, which no serial is in.

    Masking and the stand-in are the package's, in `document_sections.wallbox_section`
    and `wallbox_from_dump`, so they cannot drift from the terminal diagnosis's.
    """
    coordinator = runtime.wallbox
    if coordinator is None:
        return None
    device = coordinator.device
    # An inverter entry reads its wallbox through the dongle, never directly.
    path = "dongle"
    if not dumping:
        found = wallbox_reader.readings(
            await wallbox_reader.async_mapped_words(device.async_read_words)
        )
        if not found:
            return None
        return document_sections.wallbox_section(
            device.unit_id,
            readings=found,
            serial_stand_in=await wallbox_reader.async_serial_stand_in(
                device.async_read_words
            ),
            path=path,
        )

    def on_block(done: int, total: int, why: str) -> None:
        step(f"reading the wallbox's raw registers: {why} ({done} of {total})")

    raw = await register_dump.async_dump(
        device.async_read_words,
        on_progress=on_block,
        bands=register_dump.WALLBOX_BANDS,
    )
    return document_sections.wallbox_from_dump(device.unit_id, raw, path=path)


async def _async_meter(runtime: Any, step: Step) -> dict[str, Any] | None:
    """Return the EnergyBridge's section, when this entry polls one.

    Its whole window, 4096-4300, read raw as the terminal diagnosis reads it
    (`dump.METER_BANDS`), with or without the owner's dump option: the map
    is from the point table, and this reading is what confirms it. Masked
    and given its stand-in by the package (`meter_from_dump`).
    """
    coordinator = runtime.energybridge
    if coordinator is None:
        return None
    device = coordinator.device

    def on_block(done: int, total: int, why: str) -> None:
        step(f"reading the EnergyBridge's registers: {why} ({done} of {total})")

    raw = await register_dump.async_dump(
        device.async_read_words,
        on_progress=on_block,
        bands=register_dump.METER_BANDS,
    )
    return document_sections.meter_from_dump(device.unit_id, raw)
