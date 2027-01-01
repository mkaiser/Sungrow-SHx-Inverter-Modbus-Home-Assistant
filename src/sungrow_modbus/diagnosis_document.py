"""What a capability diagnosis reads, and how to publish it.

One definition of the document format, and two producers of it. The diagnosis in
`device-diagnosis/` imports these tables to read a device from a
terminal; the integration imports them to write the same document from Home
Assistant's diagnostics download, because a user who has already set the
integration up has a working connection and otherwise no way to turn it into
evidence. Every document in `device-diagnosis/` is read by one
generator, whichever of the two wrote it.

Nothing here talks to a device. `document_probes.PROBES` says which addresses
answer the question, its `classify()` says what an answer means, and
`document_privacy.stand_in()` is how a serial leaves the building. The
reading itself belongs to whoever has the connection.
"""

from __future__ import annotations

from collections.abc import Mapping
from importlib.metadata import PackageNotFoundError, version
import json
from typing import Any, cast

from .document_privacy import (
    address_fields,
    carries_serial,
    mask_serial_words,
    without_targets,
)
from .document_sections import (
    capability_registers,
    device_block,
    meter_from_dump,
    wallbox_from_dump,
)
from .document_transport import measured_connection

#: The document format both producers write. Bumped when the *shape* changes,
#: not when a producer does, and never for a key whose absence tells a reader
#: nothing. What each number means for reading an older document is
#: `device-diagnosis/reference.md`, *What each schema number means*: add the
#: new number there.
#:
#: Home Assistant keeps test runs and the readings' checks under this number
#: and the minor part of `LIBRARY_VERSION` (`kept_firmware.py`): a minor
#: release starts them again anyway, so a raise costs a house its kept results
#: only in a patch, which then should be a minor release (the release skill).
SCHEMA = 37


def _library_version() -> str:
    try:
        return version("sungrow-modbus")
    except PackageNotFoundError:
        return "unknown"


#: The library release that wrote a document, beside `SCHEMA` at the top of
#: every document. The integration pins the library to its own version
#: (`scripts/release/sync_version.py`) and the diagnosis's PEP 723 header pins
#: the wheel, so this one value says which release of either produced the
#: reading; `command_line` says which of the two it was. Not a shape change:
#: a document without it is one written before it existed.
LIBRARY_VERSION = _library_version()

#: The key part B's block is under, by schema: `control_test` before 25.
CAPABILITY_TEST_KEY = "capability_test"
CAPABILITY_TEST_KEY_BEFORE_25 = "control_test"


def capability_test_block(document: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """Return a document's capability test block, under either schema's key.

    Committed documents are never rewritten, so one from schema 24 or before
    keeps the block under its old key.
    """
    block = document.get(CAPABILITY_TEST_KEY)
    schema = document.get("schema")
    if block is None and isinstance(schema, int) and schema < 25:
        block = document.get(CAPABILITY_TEST_KEY_BEFORE_25)
    return block if isinstance(block, Mapping) else None


#: How a document says it was collected, when no command line could repeat it.
#:
#: `command_line` exists to reproduce a reading. A diagnostics download cannot
#: be reproduced by running anything, so it says what produced it and stops
#: there rather than printing an invocation nobody could type. The guard in
#: `tests/test_diagnosis_document_label.py` accepts this exact prefix and no other
#: non-invocation.
COLLECTED_BY_INTEGRATION = "home assistant"

#: The values `user_inputs.other_inverter` may hold, with the same
#: empty-means-unasked rule as the two above.
#:
#: The question is whether the installation holds a **non-Sungrow** inverter,
#: and it is worth a field of its own because of what it does to a reading
#: that otherwise looks like a fault. A Sungrow computes house load from its
#: own output plus grid import, so a second inverter feeding the same meter
#: makes `load_power` low by exactly that inverter's output -- silently, with
#: every register answering normally. A maintainer reading a document whose
#: load figures do not add up has no way to tell that from a decoding bug,
#: and no register can answer it: the inverter cannot see the thing that is
#: confusing it. `external.py` in the integration corrects for this from
#: entities another integration owns, which is the only value in the project
#: that comes from Home Assistant rather than from Modbus.
#:
#: Two answers rather than three. An owner knows what is on their own roof,
#: where "is a proxy in the path" is genuinely a thing somebody may not know.
OTHER_INVERTER_CLAIMS: tuple[str, ...] = ("yes", "no")

#: The one of those two that opens the follow-up question, named rather than
#: written out at the three places that compare against it. A literal "yes" in
#: a flow, a scanner and a document builder is three chances to disagree about
#: a string that decides whether anybody is asked what the other inverter is.
OTHER_INVERTER_YES = OTHER_INVERTER_CLAIMS[0]


#: The `document` key of a wallbox read at its own address, which is a
#: document of its own: no `device` section, and its own filename. Inverter
#: documents carry no `document` key, so the corpus tells the two apart by
#: this value rather than by folder.
WALLBOX_DOCUMENT = "wallbox"


def device_document_head(
    kind: str,
    *,
    command_line: str,
    read_at: str,
    user_inputs: Mapping[str, object],
    host: str,
) -> dict[str, object]:
    """Return what opens the document of a device that is not a hybrid inverter.

    The wallbox's, the SG's, the iHomeManager's, the Logger's and the
    microinverter's: schema, library release, which `kind` of document, how
    and when it was read, what was answered, and the LAN address as far as it
    may be published. `user_inputs` keeps only what was answered: an empty
    key would claim a question was put. Each builder adds its own sections.
    """
    return {
        "schema": SCHEMA,
        "library_version": LIBRARY_VERSION,
        "document": kind,
        "command_line": command_line,
        "read_at": read_at,
        "user_inputs": {key: value for key, value in user_inputs.items() if value},
        **address_fields(host),
    }


def wallbox_document(
    *,
    command_line: str,
    read_at: str,
    user_inputs: Mapping[str, object],
    host: str,
    connection: Mapping[str, object],
    wallbox: Mapping[str, object],
    network_names: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build the document for a wallbox read at its own address.

    `wallbox` is a `wallbox_section`, already masked. `user_inputs` keeps only
    what was answered: a wallbox diagnosis asks two questions, not the inverter's
    seven, and an empty key would claim a question was put. `network_names`
    is a finished `network_section`, which owns its stand-ins.
    """
    document: dict[str, object] = {
        **device_document_head(
            WALLBOX_DOCUMENT,
            command_line=command_line,
            read_at=read_at,
            user_inputs=user_inputs,
            host=host,
        ),
        "connection": dict(connection),
        "wallbox": dict(wallbox),
    }
    if network_names:
        document["network_names"] = dict(network_names)
    return document


def assemble_document(
    *,
    command_line: str,
    read_at: str,
    user_inputs: Mapping[str, object],
    host: str,
    device_type_code: int | str | None,
    output_type: object,
    serial: str,
    firmware: object,
    connection: object,
    readings: object,
    capability_probes: Mapping[str, object],
    contention: Mapping[str, object] | None = None,
    register_dump: Mapping[str, Any] | None = None,
    read_framing: Mapping[str, Any] | None = None,
    wallbox: Mapping[str, object] | None = None,
    meter: Mapping[str, object] | None = None,
    block_read_test: object = None,
    battery_pack: Mapping[str, Any] | None = None,
    capability_test: Mapping[str, object] | None = None,
    steps_lost: Mapping[str, str] | None = None,
    network_names: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build the publishable document from sections already collected.

    The one builder: the terminal diagnosis reaches it through
    `publish_document`, Home Assistant directly. Each caller owns how a
    section was collected; this owns which sections exist, their order, and
    what is removed before anything is published.

    `user_inputs` is everything a person typed, in one section and first: the
    only values in the file not read off a wire, kept apart so a claim is
    never quoted back as a measurement. Each exists because Modbus cannot
    answer it -- no register names a battery's make, a master reads exactly
    like a lone inverter, and a WiNet-S answers the same wired as over WiFi.
    An empty answer means the question was not put, which is a different
    statement from `unknown`. For the same reason `connection` loses any
    testimony a caller left in it.

    `capability_probes` follows the measured sections because it is four
    lines per register, and somebody opening a document wants to know *which
    setup it is* first. `contention` is what the producer itself was doing to
    the link, which only Home Assistant can measure.

    `register_dump` is the raw bands and is masked here, never by a caller:
    the serial's ten registers sit inside the identity band and would
    otherwise be published as words. `read_framing` (`read_framing.async_compare`)
    is published only beside a dump, without any register the masked dump
    blanks. `wallbox` is a finished section, from
    `wallbox_section` or `wallbox_from_dump`, which own its mask, and `meter`
    one from `meter_from_dump`, which owns the meter's. A
    `battery_pack` with no value read is left out: a pack that answered its
    presence probe already says so under `capability_probes`.
    """
    from . import dump as dump_module, read_framing as read_framing_module

    document: dict[str, object] = {
        "schema": SCHEMA,
        "library_version": LIBRARY_VERSION,
        "command_line": command_line,
        "read_at": read_at,
        "user_inputs": dict(user_inputs),
        **address_fields(host),
        "device": device_block(device_type_code, output_type, serial),
        "firmware": firmware,
        "connection": (
            measured_connection(connection)
            if isinstance(connection, Mapping)
            else connection
        ),
        "readings": _without_serial(readings, serial),
        "capability_probes": capability_probes,
    }
    # First of the optional sections, because it says which of the others
    # are missing for want of a link rather than for want of anything to say.
    if steps_lost:
        document["steps_lost"] = {
            str(step): str(why) for step, why in steps_lost.items()
        }
    if contention is not None:
        document["contention"] = dict(contention)
    if register_dump:
        # The block the serial is documented at, then every run of words that
        # spells it anywhere else: no reading shows an inverter repeating it,
        # and a document is published on nothing having shown it yet.
        published_dump = mask_serial_words(
            dump_module.masked(dict(register_dump)), [serial]
        )
        document["register_dump"] = published_dump
        # The dump's holding words read alone, through a module: what the
        # published dump masks is dropped here too, by the same rule.
        if read_framing:
            holding = published_dump.get("holding")
            document["read_framing"] = read_framing_module.published(
                read_framing, holding if isinstance(holding, Mapping) else {}
            )
    if wallbox:
        document["wallbox"] = dict(wallbox)
    if meter:
        document["meter"] = dict(meter)
    # What the block read test measured, when one ran. A maintainer reading a
    # submitted document needs it to see which blocks the integration would
    # fail on; the transcript, which also has it, is the file a contributor
    # keeps because it holds their real address.
    if block_read_test:
        document["block_read_test"] = without_targets(block_read_test)
    if battery_pack and (battery_pack.get("readings") or {}).get("values"):
        document["battery_pack"] = dict(battery_pack)
    # A finished section from `network_section`, which owns its stand-ins;
    # checked here all the same, as the capability test's block is.
    if network_names:
        if serial and serial in json.dumps(network_names, default=str):
            raise ValueError("refusing to publish network_names: it carries the serial")
        document["network_names"] = dict(network_names)
    if capability_test:
        attach_capability_test(document, capability_test, serial=serial)
    attach_features(document)
    return document


def _without_serial(readings: object, serial: str) -> object:
    """Return the readings without any value whose text contains the serial.

    The callers leave out the fields named for it. This is for one that is
    not: a text register, or a name the owner gave the device.
    """
    if not isinstance(readings, Mapping):
        return readings
    values = readings.get("values")
    if not isinstance(values, Mapping):
        return readings
    return {
        **readings,
        "values": {
            name: value
            for name, value in values.items()
            if not carries_serial(value, [serial])
        },
    }


def attach_features(document: dict[str, Any] | dict[str, object]) -> None:
    """Put the feature report into a document, from what the document holds."""
    from .features import feature_report

    document["features"] = feature_report(document)


def attach_capability_test(
    document: dict[str, Any] | dict[str, object],
    block: Mapping[str, object],
    *,
    serial: str,
) -> None:
    """Put part B's result into a document, having checked it may be published.

    Its own function because part B runs *after* part A -- part A is what
    establishes that this device answers and what it is -- so a caller may
    attach the block to a document that already exists. Attaching it
    afterwards must not mean attaching it unchecked, and one guarded door is
    the only way to be sure it does not.

    The block is anonymous by construction -- register numbers, chosen values,
    words that came back -- so the check should never fire. It is here
    because "should never" is what a serial in raw words slips past. A
    refusal costs somebody a run they can repeat; publishing costs somebody
    else their serial number in a public repository, permanently.
    """
    if serial and serial in json.dumps(block, default=str):
        raise ValueError(
            "refusing to publish the capability test block: it carries the serial"
        )
    document[CAPABILITY_TEST_KEY] = without_targets(dict(block))
    attach_features(document)


def publish_document(
    raw: Mapping[str, object],
    probed: Mapping[str, object],
    *,
    command_line: str,
    host: str,
    user_inputs: Mapping[str, object],
    serial: str,
) -> dict[str, object]:
    """Build the document from the terminal diagnosis's collected dicts.

    ``raw`` holds the measurements -- read words, decoded sections and the
    optional dumps, block test, battery and capability test -- and
    ``probed`` the identity and the probe states, as `probe.py`
    collects them. This only unpacks them for `assemble_document`; the
    wallbox arrives as a raw dump and is shaped by `wallbox_from_dump`, the
    meter likewise by `meter_from_dump`.
    """
    raw_data = cast(dict[str, Any], raw)
    probed_data = cast(dict[str, Any], probed)
    wallbox_raw = raw_data.get("wallbox") or {}
    meter_raw = raw_data.get("meter") or {}
    return assemble_document(
        command_line=command_line,
        read_at=str(raw_data["read_at"]),
        user_inputs=user_inputs,
        host=host,
        device_type_code=probed_data.get("device_type_code"),
        output_type=probed_data.get("output_type"),
        serial=serial,
        firmware=raw_data.get("firmware", {}),
        connection=raw_data.get("connection", {}),
        readings=raw_data.get("readings", {}),
        capability_probes=capability_registers(
            probed_data.get("registers", {}),
            raw_data.get("registers", {}),
        ),
        register_dump=raw_data.get("register_dump"),
        read_framing=raw_data.get("read_framing"),
        wallbox=(
            wallbox_from_dump(
                wallbox_raw["unit"],
                wallbox_raw["register_dump"],
                # Found behind the inverter's endpoint, so not at its own
                # address over TLS: "dongle", as the integration writes it.
                path=wallbox_raw.get("path") or "dongle",
                connection=wallbox_raw.get("connection"),
            )
            if wallbox_raw.get("register_dump")
            else None
        ),
        meter=(
            meter_from_dump(meter_raw["unit"], meter_raw["register_dump"])
            if meter_raw.get("register_dump")
            else None
        ),
        block_read_test=raw_data.get("block_read_test"),
        battery_pack=raw_data.get("battery_pack"),
        capability_test=raw_data.get("capability_test"),
        steps_lost=raw_data.get("steps_lost"),
        network_names=raw_data.get("network_names"),
    )


def collected_nothing(document: Mapping[str, Any]) -> bool:
    """Whether a document holds no value read from the device at all.

    No decoded reading and no answered address in the raw bands. Either one
    is a reading worth keeping, however thin; neither is a document of
    nothing, which is the link failing and not worth sending.
    """
    from . import dump as register_dump

    values = (document.get("readings") or {}).get("values") or {}
    if any(value is not None for value in values.values()):
        return False
    return not register_dump.answered(document.get("register_dump") or {})
