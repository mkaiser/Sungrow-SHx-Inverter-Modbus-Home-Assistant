"""The diagnoses as `generate_firmware_support.py` reads them: one `Reading` each.

The raw dump replayed through the integration's own decoding, and the column a
reading belongs in.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field as dataclass_field
from pathlib import Path
import sys
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent / "tables"))

from document_route import route_of
from generate_compatibility import _model, _pack_decoded, _reports
from modbus_connection import ModbusExceptionError
from schema_releases import releases_of

from sungrow_modbus import Capability
from sungrow_modbus.addresses import device_components, fields_of
from sungrow_modbus.capability_test import coverage, probes, verdicts
from sungrow_modbus.diagnosis_document import capability_test_block
from sungrow_modbus.document_sections import OUTPUT_TYPES
from sungrow_modbus.dump import DUMP_MASKED, no_answer_addresses
from sungrow_modbus.hybrid_inverter import capabilities, layout
from sungrow_modbus.model import SETTLES_NOTHING, present


@dataclass(frozen=True)
class Reading:
    """One diagnosis, reduced to what the table needs."""

    label: str
    model: str
    platform: str
    firmware: str
    dongle: bool
    dump: dict[str, dict[str, int | None]]
    capabilities: frozenset[Capability]
    #: The parts of `PART_FIELDS` this house has.
    parts: frozenset[str]
    #: Fields whose write the capability test read back as written, over a cable.
    written: frozenset[str]
    #: Fields a check of the capability test wrote and saw work (`watched`).
    watched: frozenset[str] = frozenset()
    #: The document's capability test block, empty where the run only read.
    capability_test: dict[str, Any] = dataclass_field(default_factory=dict)
    #: The document's `export_scale` block, empty where it was not asked.
    export_scale: dict[str, Any] = dataclass_field(default_factory=dict)
    #: The dump's addresses that got no answer (`dump.no_answer_addresses`),
    #: None before schema 31, where a None word cannot say which it was.
    lost: frozenset[tuple[str, int]] | None = None
    #: Whether the module in the path is a Logger (`behind_logger`).
    logger: bool = False
    #: The inverter's stand-in serial, and when the document was read: together
    #: they tell a run from its copy in a later document (`distinct_runs`).
    serial: str | None = None
    read_at: str | None = None
    #: The build, from version 1 (2582): one firmware name can cover several.
    build: str = ""
    #: The oldest and newest integration release it can have come from
    #: (`schema_releases.releases_of`).
    integration: tuple[str, str | None] = ("", "")


@dataclass(frozen=True)
class Column:
    """One platform and firmware, over one kind of link."""

    platform: str
    firmware: str
    dongle: bool
    #: A Logger is a module as a WiNet-S is, and forwards fewer registers: in
    #: one column the two read as models on one firmware disagreeing.
    logger: bool = False

    @property
    def link(self) -> str:
        """Return the kind of link: direct, dongle or Logger."""
        if self.logger:
            return "Logger"
        return "dongle" if self.dongle else "direct"

    @property
    def heading(self) -> str:
        """Return the short heading, the firmware and the link."""
        return f"{self.firmware} {self.link}"


def _fields() -> dict[str, tuple[str, Any]]:
    """Return {field name: (register space, field)} over every inverter component."""
    return {
        name: (declared.klass.register_space, declared.field)
        for name, declared in fields_of(device_components()["inverter"]).items()
    }


FIELDS = _fields()


class NotRead(Exception):
    """An address the diagnosis's dump never reached: no evidence either way."""


def masked(space: str, address: int) -> bool:
    """Whether the dump blanks this address, as it does the serial's words."""
    return any(
        space == masked_space and start <= address < start + count
        for masked_space, start, count in DUMP_MASKED
    )


def dump_words(dump: dict[str, dict[str, int | None]], name: str) -> list[int | None]:
    """Return the raw words a field occupies, or raise `NotRead`.

    `NotRead` too where the dump cannot speak for the field: an address it
    masks, and a field whose frame comes padded (`layout.COUNTS`), which only
    a read of exactly that count decodes -- a dump's 32-word block and its
    single-address fallback both fail there, on a device that has the data.
    """
    space, field = FIELDS[name]
    band = dump.get(space) or {}
    addresses = range(field.address, field.address + field.count)
    if name in layout.COUNTS or any(masked(space, a) for a in addresses):
        raise NotRead(name)
    keys = [str(address) for address in addresses]
    if not all(key in band for key in keys):
        raise NotRead(name)
    return [band[key] for key in keys]


def decode(dump: dict[str, dict[str, int | None]], name: str) -> object:
    """Return a field's value as the integration would see it, or None.

    None where any word went unanswered, where the field's `nan` matched, or
    where a string is all NUL -- the three ways a device says it has nothing
    there. `NotRead` where the dump never asked.
    """
    words = dump_words(dump, name)
    if any(word is None for word in words):
        return None
    return present(FIELDS[name][1].decode([int(w) for w in words if w is not None]))


def _reader(dump: dict[str, dict[str, int | None]]) -> Callable[[str], object]:
    """Return `capabilities.probe`'s `read`, skipping a field never read."""

    def read(name: str) -> object:
        try:
            return decode(dump, name)
        except (NotRead, KeyError) as err:
            # probe() skips a capability whose read raises AttributeError.
            raise AttributeError(name) from err

    return read


def version_1(document: Mapping[str, Any]) -> str:
    """Return version 1 (2582) from the document's dump, else its reading.

    A Home Assistant diagnostics download has no dump, and where 13250 is
    refused the reading's 2582 is the only firmware it names.
    """
    try:
        value = decode(document.get("register_dump") or {}, "sungrow_version_1")
    except NotRead:
        value = None
    if not value:
        value = ((document.get("readings") or {}).get("values") or {}).get(
            "sungrow_version_1"
        )
    return str(value).strip() if value else ""


def _firmware(document: dict) -> str:
    """Return the platform-prefixed firmware, from 13250 or else from 2582."""
    inverter = (document.get("firmware") or {}).get("inverter")
    return str(inverter) if inverter else version_1(document)


def document_capabilities(
    document: dict, dump: dict[str, dict[str, int | None]], firmware: str
) -> frozenset[Capability]:
    """Return what the integration would grant this device, from its dump."""
    device = document.get("device") or {}
    # Published as words ("single phase"), and 5002 decides THREE_PHASE, so
    # it has to reach `resolve` as a code.
    codes = {text: code for code, text in OUTPUT_TYPES.items()}
    output_type = codes.get(str(device.get("output_type")))
    found = capabilities.resolve(
        output_type, capabilities.probe(_reader(dump)), firmware
    )
    try:
        capacity = decode(dump, "battery_capacity_high_precision")
    except NotRead:
        capacity = None
    try:
        battery_firmware = decode(dump, "battery_firmware_version")
    except NotRead:
        battery_firmware = None
    return capabilities.with_sungrow_battery(
        found,
        # A pack on its own unit, 200 or (behind a dongle) 2.
        pack_found=_pack_decoded(document),
        capacity_kwh=float(capacity) if isinstance(capacity, int | float) else None,
        battery_firmware=battery_firmware,
    )


def _dongle(document: dict) -> bool | None:
    """Return whether a communication module was in the path, None if unknown.

    The measured verdict first, then the owner's answer (`route_of`): a
    Logger is a module as a WiNet-S is.
    """
    claim = route_of(document).claim
    return None if claim is None else claim == "module"


def behind_logger(document: dict) -> bool:
    """Return whether the module in the path is a Logger, by the owner's answer.

    Nothing read says it: a WiNet-S and a Logger refuse the same probe
    (`MEASURED_TRANSPORT_WORDS`). The answer stands only where the measurement
    does not contradict it (`route_of`), so a Logger said is a module found.
    """
    return route_of(document).said == "logger"


def _parts(
    document: dict, dongle: bool, granted: frozenset[Capability]
) -> frozenset[str]:
    """Return which parts of `PART_FIELDS` the house has, as far as can be told.

    A communication module from the verdict, which names one fitted beside a
    cable; a Sungrow pack from its own unit answering.
    """
    verdict = str((document.get("connection") or {}).get("verdict") or "")
    found = set()
    if Capability.METER_DIRECT in granted:
        found.add("meter")
    if Capability.BATTERY in granted:
        found.add("battery")
    if dongle or "communication module fitted" in verdict:
        found.add("communication module")
    if _pack_decoded(document):
        found.add("Sungrow pack")
    return frozenset(found)


def written(document: dict, dongle: bool) -> frozenset[str]:
    """Return the fields the capability test wrote and read back as written.

    Over a cable only: through a WiNet-S a read-back can be stale, so only
    the behavioural leg is evidence there, and that is `CONFIRMED_ON_FIRMWARE`.
    """
    test = capability_test_block(document) or {}
    conditions = test.get("conditions") or {}
    if dongle or conditions.get("simulated") or conditions.get("dry_run"):
        return frozenset()
    return frozenset(
        str(entry["field"])
        for entry in test.get("readback") or []
        if entry.get("verdict") == verdicts.MATCH and entry.get("field")
    )


def watched(document: dict, dongle: bool) -> frozenset[str]:
    """Return the fields whose write a behavioural check confirmed.

    What the inverter did holds through any link. A write-path check is judged
    by the register's answer, so it counts over a cable only, and an upper
    bound that held is a write refused, which confirms none.
    """
    test = capability_test_block(document) or {}
    conditions = test.get("conditions") or {}
    if conditions.get("simulated") or conditions.get("dry_run"):
        return frozenset()
    bounds = {probes.bound_check(p.field) for p in probes.bounded_probes()}
    return frozenset(
        field
        for effect in test.get("effects") or []
        if effect.get("verdict") == verdicts.CONFIRMED
        and (check := coverage.effect_check(effect)) not in bounds
        and not (dongle and check in coverage.WRITE_PATH_CHECKS)
        for field in coverage.EFFECT_FIELDS.get(check, ())
    )


def tested(document: dict) -> bool:
    """Whether the document holds a capability test's results, off hardware."""
    test = capability_test_block(document) or {}
    conditions = test.get("conditions") or {}
    return bool(test.get("readback") or test.get("effects")) and not (
        conditions.get("simulated") or conditions.get("dry_run")
    )


#: What a NUL and the bytes after it become in a column label.
#:
#: An SBR's BCU string at 13280 can carry bytes **after** its terminating NUL
#: -- measured on `SUNSTONE-H` P065 and P067, and on three pack firmwares here
#: -- and those bytes are part of the reading: two packs whose strings differ
#: only there are two columns, not one. Written through verbatim they put raw
#: NULs in this page, which makes it a binary file to `grep` and renders as
#: `22011.04.0832` wherever Markdown is shown. So the NUL is printed, the
#: label stays unique, and the suffix stays visible as what it is.
TRAILING = "+"


def printable(version: str) -> str:
    """Return a firmware string safe to put in a Markdown table.

    Only the NUL is replaced: everything else in these strings is ASCII that
    a table can hold, and replacing more would merge two readings that the
    device kept apart.
    """
    return version.replace("\x00", TRAILING)


def _build(document: Mapping[str, Any]) -> str:
    """Return version 1 without its platform, `01011.95.14`, or nothing."""
    # From the reading, not the dump: a dump masks or misses 2582 in documents
    # whose reading has it.
    values = (document.get("readings") or {}).get("values") or {}
    return printable(str(values.get("sungrow_version_1") or "")).rpartition("_")[2]


def all_readings() -> tuple[list[Reading], list[str]]:
    """Return every diagnosis that can be placed, and the labels of the rest."""
    readings: list[Reading] = []
    skipped: list[str] = []
    for label, document in _reports():
        dump = document.get("register_dump") or {}
        dongle = _dongle(document)
        firmware = _firmware(document)
        platform, _, version = firmware.partition("_")
        version = printable(version)
        evidence = dump.get("input") or tested(document)
        if not evidence or dongle is None or not version:
            skipped.append(label)
            continue
        granted = document_capabilities(document, dump, firmware)
        readings.append(
            Reading(
                label=label,
                model=_model(document)[0],
                platform=platform,
                firmware=version,
                dongle=dongle,
                dump=dump,
                capabilities=granted,
                parts=_parts(document, dongle, granted),
                written=written(document, dongle),
                watched=watched(document, dongle),
                capability_test=dict(capability_test_block(document) or {}),
                export_scale=document.get("export_scale") or {},
                lost=no_answer_addresses(dump),
                logger=behind_logger(document),
                serial=(document.get("device") or {}).get("serial_anonymized_hashed"),
                read_at=document.get("read_at"),
                build=_build(document),
                integration=releases_of(document),
            )
        )
    return readings, skipped


def _exception_names(klass: type) -> set[str]:
    """Return the names of `klass` and every subclass of it."""
    names = {klass.__name__}
    for child in klass.__subclasses__():
        names |= _exception_names(child)
    return names


#: The exception names a diagnosis records that are the device declining, and so
#: evidence the register is not there. Anything else -- a link failure, a busy
#: device, or an older diagnosis that did not record the type -- settles nothing
#: (`.wiki/wiki/concepts/failed-read-is-not-refusal.md`).
REFUSALS = frozenset(
    _exception_names(ModbusExceptionError)
    - {klass.__name__ for klass in SETTLES_NOTHING}
    - {ModbusExceptionError.__name__}
)
