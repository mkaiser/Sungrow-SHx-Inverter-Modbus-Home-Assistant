"""The name a diagnosis document is filed under, from the document itself."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .addresses import declared_field
from .battery import family_of, model_for_capacity
from .const import model_for
from .diagnosis_document import WALLBOX_DOCUMENT
from .document_privacy import STAND_IN_PREFIX, filename_part
from .document_probes import (
    BATTERY_CAPACITY_LABEL,
    METER_VOLTAGE_LABEL,
    WALLBOX_PROBES,
    State,
    battery_pack_unit,
)
from .document_transport import MEASURED_TRANSPORT_WORDS, TRANSPORT_WORDS, claim_of


def wallbox_label_for(document: Mapping[str, Any]) -> str:
    """Name a wallbox document: model, reporter, stand-in, and the path.

    The same order as an inverter's label, so the files sort the same way:
    what it is, who read it, which unit it was.
    """
    section = document.get("wallbox") or {}
    readings = section.get("readings") or {}
    model = str((readings.get("model_name") or {}).get("value") or "wallbox")
    parts = [model.lower().replace("-", "").replace(".", "")]
    reporter = str((document.get("user_inputs") or {}).get("reporter") or "")
    if reporter:
        parts.append(filename_part(reporter))
    serial = str(section.get("serial_anonymized_hashed") or "")
    if serial.startswith(STAND_IN_PREFIX):
        parts.append(serial)
    parts += ["wallbox", str(section.get("path") or "tls")]
    return "-".join(part for part in parts if part)


def slug(text: str) -> str:
    """Return text safe to put in a filename, or "anonymous" if nothing is left.

    Contributor names arrive as free text and land in a filename that goes
    into a public repository, so anything outside a-z, 0-9 and a dash becomes
    a dash.
    """
    kept = filename_part(text.strip())
    return "-".join(part for part in kept.split("-") if part) or "anonymous"


def _probe(document: dict[str, Any], name: str) -> dict[str, Any]:
    """Return one capability probe's published entry, or an empty one."""
    probes = document.get("capability_probes") or {}
    entry = probes.get(name)
    return entry if isinstance(entry, dict) else {}


def _answered(document: dict[str, Any], *names: str) -> bool:
    """Whether any of these probes came back with a value."""
    return any(_probe(document, name).get("state") == State.PRESENT for name in names)


#: The reading of the register the meter's probe asks (`METER_VOLTAGE_LABEL`).
METER_READING = "meter_phase_a_voltage"


def _has_meter(document: dict[str, Any]) -> bool:
    """Whether a meter answers: its probe, or its reading where the probe got nothing.

    A probe without an answer is no refusal: peter-sm's meter, answering in
    every other reading, timed out once while the same document read 235.9 V
    from it. So a probe left at *no answer* defers to the poll's reading of
    the same register; a refusal or an unavailable word does not, and a 0 is
    no meter in the probe or the reading (a dongle answers 0 for what is not
    there, and so does a Logger whose meter is its own).
    """
    probe = _probe(document, METER_VOLTAGE_LABEL)
    if probe.get("state") == State.PRESENT:
        # `present` only says the word was not the sentinel, and a 0 is one.
        return any(int(word) != 0 for word in probe.get("values") or ())
    if probe.get("state") != State.NO_ANSWER:
        return False
    readings = document.get("readings")
    values = readings.get("values") if isinstance(readings, dict) else None
    value = values.get(METER_READING) if isinstance(values, dict) else None
    return isinstance(value, int | float) and not isinstance(value, bool) and value > 0


def battery_word(document: dict[str, Any]) -> str:
    """Return what can honestly be said about the battery, in one word.

    Every state is prefixed `battery-` so the words sort together and read as
    one field. Only a Sungrow pack is named from the wire: a pack decoded at a
    unit of its own (`battery_pack`, which Home Assistant's document carries)
    or a pack unit answering a sibling probe. Battery registers answering
    without one are `battery-unknown`, whatever the pack is: no register names
    a battery's make, an inverter without a pack behind a unit id drops the
    connection rather than refusing (the maintainer's SH10RT), and a lost read
    at unit 200 looks the same -- peter-sm's SBR160 was once published as
    third-party from a document whose pack units were never asked. The make
    is the owner's answer (`user_inputs`).

    The model is named in the family the battery's firmware string names
    (`family_of`, register 13280, `firmware.battery`), as the power limit and
    the battery device's name are: an SBR160 beside an SBR192 reads 35.2 kWh,
    inside an SBH350's tolerance, and bleughb's SBH reads 25.34 kWh, between
    SBH250 and SBR256. Where 13280 did not read, by the capacity alone. A
    document before schema 37 was named by the capacity alone and keeps its
    name (`tests/test_document_filenames.py`).
    """
    probe_states = {
        label: entry.get("state")
        for label, entry in (document.get("capability_probes") or {}).items()
        if isinstance(entry, dict)
    }
    pack = document.get("battery_pack")
    pack_decoded = isinstance(pack, dict) and pack.get("unit") is not None
    if pack_decoded or battery_pack_unit(probe_states) is not None:
        values = _probe(document, BATTERY_CAPACITY_LABEL).get("values")
        if values:
            # Decoded by the field that declares it, not by a copy of its scale.
            capacity = declared_field("battery_capacity_high_precision")
            family = family_of((document.get("firmware") or {}).get("battery"))
            model = model_for_capacity(values[0] * capacity.scale, family)
            if model is not None:
                return f"battery-{model.name.lower()}"
        return "battery-sungrow"

    pair = ("battery voltage", "battery level")
    read = [_probe(document, name) for name in pair]
    if read and all(entry.get("values") and not any(entry["values"]) for entry in read):
        # Zeros rather than the sentinel, which is how a cluster slave says it
        # has no battery of its own. Checked before "present", because a zero
        # decodes as a value and would otherwise read as a third-party pack.
        return "battery-none"
    states = [entry.get("state") for entry in read]
    if any(state == State.UNAVAILABLE for state in states):
        # The sentinel on either one is the device saying it has none. Checked
        # before "present", because a cluster slave on SAPPHIRE-H B001.V000.P023
        # answers voltage 0 beside level 0xFFFF, and the zero decodes as a value.
        return "battery-none"
    if any(state == State.PRESENT for state in states):
        return "battery-unknown"
    return "battery-unreadable"


def firmware_word(firmware: Mapping[str, object]) -> str:
    """Return the inverter firmware as a filename word, or "" if it did not read.

    `SAPPHIRE-H_B001.V000.P022` becomes `b001v000p022`. The family prefix goes
    because the model word already says `sh80rt`, and the punctuation goes
    because a filename reads better without it -- the document keeps the
    string exactly as the device gave it. Everything after the first
    underscore is the version; a string with no underscore is taken whole.
    """
    value = str(firmware.get("inverter") or "")
    if not value:
        return ""
    return slug(value.split("_", 1)[-1]).replace("-", "")


def label_for(document: dict[str, Any]) -> str:
    """Return the filename this document should carry, without its extension.

    **Derived from the published document alone**, which is the whole point:
    the standalone diagnosis builds the same name from the structures it holds
    before publishing, and this reaches the identical answer from the file
    itself. `tests/test_document_filenames.py` asserts that over every
    diagnosis this repository has committed, which is a stronger check than
    any pair of unit tests -- the corpus is the specification.

    Order is `model-firmware-phases-contributor-standin`, then the battery,
    meter, wallbox and transport words. The stand-in comes before everything
    attached so that every document from one machine shares a prefix and they
    group when a directory is sorted: one inverter read directly and through
    its dongle differs only in the words *after* it.

    Nothing here can leak: the model, the firmware and the phases are
    properties of a product line, the stand-in is the document's own and is
    required to say so, and the contributor's name is one they typed.

    A wallbox's, an iHomeManager's, a Logger's, an SG's and a microinverter's
    document says what
    it is in `"document"`, and is named by its own package's deriver: one
    entry point, so no caller can name one as though it were an inverter's
    (which gives `unknown-...-battery-unreadable`).
    """
    kind = document.get("document")
    if kind == WALLBOX_DOCUMENT:
        return wallbox_label_for(document)
    if kind is not None:
        # Imported here: each package's document module imports this one.
        from . import ihomemanager, logger, micro_inverter, string_inverter

        if kind == ihomemanager.DOCUMENT:
            return ihomemanager.label_for(document)
        if kind == logger.DOCUMENT:
            return logger.label_for(document)
        if kind == string_inverter.DOCUMENT:
            return string_inverter.label_for(document)
        if kind == micro_inverter.DOCUMENT:
            return micro_inverter.label_for(document)
    device = document.get("device") or {}
    said = document.get("user_inputs") or {}

    code = str(device.get("device_type_code") or "")
    model = "unknown"
    if code.startswith("0x"):
        try:
            model = (model_for(int(code, 16)) or "unknown").lower().replace(".", "")
        except ValueError:
            model = "unknown"
    parts = [model]

    # Directly after the model, because it qualifies the model and nothing
    # else: which registers a device answers moves between versions, so
    # `sh80rt` alone does not say what to expect and `sh80rt-b001v000p022`
    # does. Omitted rather than filled in when it did not read -- a name
    # silent about firmware is honest, where `fw-unknown` would sort as
    # though it were a version.
    firmware = firmware_word(document.get("firmware") or {})
    if firmware:
        parts.append(firmware)

    parts += _phase_word(device)

    parts.append(slug(str(said.get("reporter") or "")))

    # Only ever a value that says it is a stand-in. Putting the string in
    # unchecked is how a real serial would reach a filename, and `anon-`
    # cannot occur in a Sungrow serial -- which makes the mistake
    # unrepresentable rather than merely unlikely.
    stand_in = str(device.get("serial_anonymized_hashed") or "")
    if stand_in.startswith(STAND_IN_PREFIX):
        parts.append(slug(stand_in))

    parts.append(battery_word(document))
    if _has_meter(document):
        parts.append("meter")
    if _answered(document, *WALLBOX_PROBES.values()):
        parts.append("wallbox")

    parts += _transport_word(document, said)

    return "-".join(parts)


def _phase_word(device: dict[str, Any]) -> list[str]:
    """Name the supply: the phase count always, the wiring only where unusual.

    3P4L is an ordinary domestic three-phase supply and is just `3p`. **3P3L
    has to be named** (`3p3w`): it has no neutral, and the same registers then
    report line voltages rather than phase voltages -- about 1.73x higher --
    so a reader comparing two documents needs the warning before they compare
    the numbers.

    A list rather than a string so the caller stays a sequence of parts, and so
    "say nothing" is the empty list rather than a falsy value to test for.
    """
    phases = str(device.get("output_type") or "")
    if "3P3L" in phases:
        return ["3p3w"]
    if "3P4L" in phases:
        return ["3p"]
    if "single" in phases:
        return ["1p"]
    return []


def _transport_word(document: dict[str, Any], said: dict[str, Any]) -> list[str]:
    """Name how the diagnosis reached the inverter: what was said, else what showed.

    Testimony first, because the owner knows what is plugged in and no register
    reports it. Where they did not say, the connection verdict is the
    measurement -- input 6100 answers on a cable and is refused through a
    WiNet-S or a Logger alike -- and that is worth a word in the filename
    because a dongle forwards less than a cable does, so two documents from one
    machine can legitimately disagree about which registers exist. A measured
    module is `module`: which one it is, `winet` or `logger`, only its owner
    can say.
    """
    word = TRANSPORT_WORDS.get(str(said.get("transport") or ""), "")
    if not word:
        verdict = str((document.get("connection") or {}).get("verdict") or "")
        word = MEASURED_TRANSPORT_WORDS.get(claim_of(verdict) or "", "")
    return [word] if word else []
