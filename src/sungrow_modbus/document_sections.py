"""The sections of a diagnosis document, each built from what was read."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, Protocol, cast

from .const import model_for
from .document_privacy import mask_serial_words, publishable, stand_in
from .document_probes import FIRMWARE_FIELDS

#: What register 5002 reports, in words.
OUTPUT_TYPES = {0: "single phase", 1: "three phase 3P4L", 2: "three phase 3P3L"}


def meter_from_dump(unit: int, raw_dump: Mapping[str, Any]) -> dict[str, object]:
    """Return a meter's section from its unmasked register dump.

    Masked with the meter's own mask (`dump.METER_MASKED`, its serial at
    4097-4106) -- the inverter's would leave it published -- and the serial
    replaced by its stand-in, hashed before the mask, so one meter is
    recognisable across readings. No stand-in where the words are not text.
    """
    from . import dump as register_dump
    from .model import words_text

    _space, start, count = register_dump.METER_MASKED[0]
    found = [(raw_dump.get("input") or {}).get(str(start + i)) for i in range(count)]
    section: dict[str, object] = {"unit": unit}
    serial = None
    if all(word is not None for word in found):
        text = words_text(int(word) for word in found if word is not None).strip()
        if text and all(32 <= ord(character) < 127 for character in text):
            serial = text
            section["serial_anonymized_hashed"] = stand_in(text)
    # Its documented block, then wherever else the meter spells it.
    section["register_dump"] = mask_serial_words(
        register_dump.masked(dict(raw_dump), register_dump.METER_MASKED), [serial]
    )
    return section


def device_block(
    device_type_code: int | str | None,
    output_type: object,
    serial: str,
) -> dict[str, object]:
    """Build the privacy-safe device section shared by diagnosis producers."""
    if isinstance(device_type_code, str):
        try:
            numeric_code = int(device_type_code, 16)
        except ValueError:
            numeric_code = None
    else:
        numeric_code = device_type_code
    mapped_output: object = (
        OUTPUT_TYPES.get(output_type, output_type)
        if isinstance(output_type, int)
        else output_type
    )
    return {
        "device_type_code": (
            f"0x{numeric_code:04X}" if numeric_code is not None else None
        ),
        "device_type": model_for(numeric_code) if numeric_code is not None else None,
        "output_type": mapped_output,
        "serial_anonymized_hashed": stand_in(serial),
    }


def capability_registers(
    probe_registers: Mapping[str, object],
    raw_registers: Mapping[str, object],
) -> dict[str, dict[str, object]]:
    """Build the privacy-safe capability register section."""
    registers: dict[str, dict[str, object]] = {}
    for label, state in probe_registers.items():
        entry: dict[str, object] = {"state": state}
        values = raw_registers.get(label)
        if values is not None and publishable(label):
            entry["values"] = values
        registers[label] = entry
    return registers


class FieldSource(Protocol):
    """A library device that can enumerate and return its decoded fields."""

    @property
    def field_names(self) -> frozenset[str]:
        """Every field name `field()` accepts."""
        ...

    def field(self, name: str) -> object:
        """Return one decoded value, or None when it did not read."""
        ...


def _published_fields(device: FieldSource) -> dict[str, object]:
    """Return every publishable field of a device, None where it did not read."""
    values: dict[str, object] = {}
    for name in sorted(device.field_names):
        if not publishable(name):
            continue
        try:
            values[name] = device.field(name)
        except (AttributeError, KeyError):
            continue
    return values


def readings_section(
    device: FieldSource,
    failed_components: Iterable[str] = (),
    *,
    salvaged: Mapping[str, object] | None = None,
    unreadable: Iterable[str] = (),
) -> dict[str, object]:
    """Every decoded value of a device, and what did not read.

    `values` holds every publishable field, **None included**: None is the
    specification's unavailable sentinel, or a field whose component failed,
    and `components_that_did_not_answer` says which. Two lists appear only
    when a producer read fields one at a time after a component failed:
    `fields_read_individually` for what that recovered -- from a different
    moment than its neighbours, which is why it is named -- and
    `fields_that_did_not_read` for what did not answer even alone. Not
    "refused": that is a claim about the device, and this is only what did
    not read after several separated attempts.

    `NEVER_PUBLISH` applies to the lists as well as the values: a field
    *name* is not a serial, but the rule is kept absolute.
    """
    values = _published_fields(device)
    recovered = dict(salvaged or {})
    # The recovered values live in throwaway components, not the device's
    # stores; overlay them only where the component read left nothing.
    for name, value in recovered.items():
        if publishable(name) and values.get(name) is None:
            values[name] = value
    report: dict[str, object] = {
        "values": values,
        # Sorted, so two readings of one machine differ only where it did.
        "components_that_did_not_answer": sorted(failed_components),
    }
    named = sorted(name for name in recovered if publishable(name))
    if named:
        report["fields_read_individually"] = named
    silent = sorted(name for name in unreadable if publishable(name))
    if silent:
        report["fields_that_did_not_read"] = silent
    return report


def firmware_section(device: FieldSource) -> dict[str, str | None]:
    """Return the five published firmware strings, from a polled device."""
    values: dict[str, str | None] = {}
    for name, field in FIRMWARE_FIELDS.items():
        try:
            value = device.field(field)
        except (AttributeError, KeyError):
            value = None
        values[name] = None if value is None else str(value)
    return values


def battery_readings(
    device: FieldSource,
    failed_components: Iterable[str] = (),
    *,
    unanswered_fields: Iterable[str] = (),
) -> dict[str, object]:
    """Return a pack's readings: every field that answered, and what failed.

    The pack's components are read and reported separately because they fail
    separately -- through a dongle the cell block refuses while the pack
    block answers -- so one failing must not make the pack look unreadable.
    `unanswered_fields` are the failed components' fields, left out rather
    than published as None: None is the pack saying a point is unavailable,
    which a block that never answered did not say.
    """
    omitted = set(unanswered_fields)
    return {
        "values": {
            name: value
            for name, value in _published_fields(device).items()
            if name not in omitted
        },
        "components_that_did_not_answer": list(failed_components),
    }


def battery_pack_section(
    device: FieldSource,
    unit: int,
    failed_components: Iterable[str] = (),
    *,
    unanswered_fields: Iterable[str] = (),
) -> dict[str, object] | None:
    """Return a battery pack's section, or None when nothing decoded.

    `battery_pack` and never `battery`: that key holds what the owner *typed*
    about their battery, and a measurement must not overwrite testimony.
    None rather than a section of Nones, which
    would say the pack was read and reported nothing.
    """
    readings = battery_readings(
        device, failed_components, unanswered_fields=unanswered_fields
    )
    values = cast(dict[str, object], readings["values"])
    if all(value is None for value in values.values()):
        return None
    return {"unit": unit, "readings": readings}


def wallbox_section(
    unit: int,
    *,
    readings: Mapping[str, object],
    serial_stand_in: str | None = None,
    block_stand_ins: Mapping[str, Mapping[str, str]] | None = None,
    path: str | None = None,
    register_dump: Mapping[str, object] | None = None,
    connection: object = None,
) -> dict[str, object]:
    """Return a wallbox's section, from readings the caller has decoded.

    The readings must come from **masked** words, so none can come from a
    register the document refuses to publish: the serial sits two registers
    below the model name, and raw words carry it past any string check.
    `wallbox_from_dump` does that for a raw dump.
    """
    section: dict[str, object] = {"unit": unit}
    if path is not None:
        # Which way it was reached, because the two do not read alike: a
        # dongle answers 0 for several registers the wallbox's own address
        # answers with values.
        section["path"] = path
    if connection is not None:
        section["connection"] = connection
    if serial_stand_in:
        section["serial_anonymized_hashed"] = serial_stand_in
    if block_stand_ins:
        # The other masked blocks, each as a short stand-in
        # (`wallbox.block_stand_ins`): whether they tell one unit from another.
        section["masked_stand_ins"] = {
            space: dict(blocks) for space, blocks in block_stand_ins.items()
        }
    section["readings"] = dict(readings)
    if register_dump is not None:
        section["register_dump"] = dict(register_dump)
    return section


def wallbox_from_dump(
    unit: int,
    raw_dump: Mapping[str, Any],
    *,
    path: str | None = None,
    connection: object = None,
) -> dict[str, object]:
    """Return a wallbox's section from its unmasked register dump.

    Masked with the wallbox's own mask rather than the inverter's -- the two
    serials live at different addresses, and using the wrong one publishes a
    serial while looking careful. The stand-in is hashed from the raw words
    before the mask, as are the other masked blocks' (`masked_stand_ins`); the
    readings and the dump come from after it.
    """
    from . import dump as register_dump, wallbox

    # Its documented blocks, then wherever else the wallbox spells its serial.
    masked = mask_serial_words(
        register_dump.masked(dict(raw_dump), register_dump.WALLBOX_MASKED),
        [wallbox.serial(raw_dump)],
    )
    return wallbox_section(
        unit,
        readings=wallbox.readings(masked),
        serial_stand_in=wallbox.serial_stand_in(raw_dump),
        block_stand_ins=wallbox.block_stand_ins(raw_dump),
        path=path,
        register_dump=masked,
        connection=connection,
    )
