"""What a capability diagnosis reads, and how to publish it.

One definition of the document format, and two producers of it. The diagnosis in
`device-diagnosis/` imports these tables to read a device from a
terminal; the integration imports them to write the same document from Home
Assistant's diagnostics download, because a user who has already set the
integration up has a working connection and otherwise no way to turn it into
evidence. Every document in `device-diagnosis/` is read by one
generator, whichever of the two wrote it.

Nothing here talks to a device. `PROBES` says which addresses answer the
question, `classify()` says what an answer means, and `stand_in()` is how a
serial leaves the building. The reading itself belongs to whoever has the
connection.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
import json
from typing import Any, cast

from .document_privacy import address_tail, without_targets
from .document_sections import (
    capability_registers,
    device_block,
    meter_from_dump,
    wallbox_from_dump,
)
from .document_transport import measured_connection

#: The document format both producers write. Bumped when the *shape* changes,
#: not when a producer does.
#:
#: 17 allows a document collected through Home Assistant's diagnostics
#: download rather than by running the script. Everything else is identical;
#: what changes is that `command_line` may name a *tool* instead of an
#: invocation, because there is no command to repeat.
#:
#: 19 admits an optional **`control_test`** block (`capability_test` from 25),
#: written by
#: `sungrow_modbus.capability_test` through either of its two drivers: the result
#: of writing each control, reading it back and watching what the inverter did
#: with it. That is the one question a diagnosis made entirely of reads cannot
#: answer, and the block is anonymous by construction -- register numbers, the
#: values a run chose, the words that came back -- so it publishes the way the
#: block read test already does.
#:
#: A bump rather than a silent addition, for the reason 18 was one: **its
#: absence is not evidence.** Almost every document will lack the block,
#: because producing it means writing to somebody's inverter, so a reader has
#: to be able to tell "this run did not do that" from "this document predates
#: the possibility".
#:
#: `connection.latency_ms` went **without** a bump: nothing read it, so its
#: absence tells a reader nothing.
#:
#: 20 admits an optional **`export_scale`** block: how this firmware writes
#: register 13074, as `sungrow_modbus.hybrid_inverter.export_scale` asked it --
#: multiplied by ten, or stored as handed -- with the one write that asked. A
#: bump for the same reason as 19: almost no document will carry it, and "not
#: asked" has to be told apart from "predates the question".
#:
#: 21 admits **`wallbox.serial_anonymized_hashed`**: the wallbox's serial
#: treated as the inverter's is, a `stand_in` hashed from it, so one wallbox
#: is recognisable across readings. Before 21 the serial was only masked, and
#: a reader has to tell "no stand-in could be read" from "predates it".
#:
#: 22 gives **`readings` one meaning whichever producer wrote it**, the
#: terminal diagnosis's: an unavailable field is a None *inside* `values`, and
#: `fields_that_did_not_read` names only fields that failed a read of their
#: own. A document from Home Assistant at 21 or below used that key for the
#: None fields instead and left them out of `values`, so its readings are
#: read by the producer (`command_line` says which) and its number. The same
#: bump widens Home Assistant's `battery_pack` to the terminal diagnosis's: the
#: module block and the unpacked cell and module positions, which an older
#: document from Home Assistant lacks because it never read them, not because
#: the pack withheld them. And `connection.winet_restricted_block_6100` says
#: `answered` for any answer, as the terminal diagnosis always has: Home
#: Assistant wrote the probe's state, and read a sentinel answer as "not
#: reached" -- a cable-connected inverter reported behind a dongle. Its
#: `ip_address_last_two_octets` is zero-filled now too (`107.005`, not
#: `107.5`), as every terminal document's always was.
#:
#: 23 admits **`connection.link_drops`**: how many times the device closed
#: the connection while the terminal diagnosis read it, each re-opened by the
#: backend. Before 23 the count reached only the terminal, and a reader has to
#: tell "none" from "not counted". Home Assistant's documents leave it out: its
#: coordinators share the link, so a drop there is not the diagnosis's own.
#:
#: 24 admits **`steps_lost`**: each step of the diagnosis the link lost, named as
#: `sungrow_modbus.diagnosis.Step` names it, with the exception's type. The
#: step's section is then absent, and before 24 nothing told that from a
#: device with nothing to report there: a pack whose section the link lost
#: read as no pack, and a file was named `battery-thirdparty` beside a
#: Sungrow BCU. Written only when a step was lost, so at 24 its absence means
#: none was.
#:
#: 25 names the part B block **`capability_test`**, the name of the test that
#: writes it; 19 to 24 call the same block `control_test`. Its content is
#: unchanged, so a reader takes either key by the document's number
#: (`capability_test_block`). 25 also admits **`features`**: each feature set
#: and how far this document tested it (`sungrow_modbus.features`), computed
#: from the document itself and recomputed whenever a block is attached, so a
#: reader can always check it against the sections it summarises.
#:
#: 26 admits **`plausibility`**: the readings checked against each other over
#: the days auto repeat ran (`sungrow_modbus.capability_test.plausibility`),
#: verdicts and counts only, with a `schema` of its own. Written by Home
#: Assistant alone, and only once a reading was observed, so its absence
#: means none was.
#:
#: 27 admits **`network_names`**: what the device says about itself beside
#: Modbus -- the Sungrow mDNS records heard on the LAN, the reverse-DNS name's
#: first label and the MAC address's vendor prefix
#: (`sungrow_modbus.network_names.network_section`), serials as stand-ins and
#: no address. They decide whether Home Assistant can discover a device by
#: itself. Before 27 nothing was asked, and `mdns.state` tells "heard nothing
#: here" from "not browsed".
#:
#: 28 measures **the reader** in that section, which is the only thing there
#: that is not about the device: `mdns.services_heard`, every `_http._tcp`
#: instance that answered rather than only the Sungrow ones, and
#: `on_device_segment`, whether this machine holds an address on the device's
#: own network. Without them an empty browse and an absent `mac_vendor_prefix`
#: read as findings about the device when they may be findings about where the
#: diagnosis ran. Both are `null` in a document written before 28, which says
#: nothing rather than claiming the reader was placed well.
#:
#: 29 admits `network_names.home_assistant`: which of Home Assistant's
#: discoveries set this entry up (`set_up_by`), and whether its DHCP discovery
#: has this address (`dhcp_knows_address`, null where it does not run). It
#: cannot say how it got there: a DHCP request heard, a router's device
#: tracker and a network scan all fill the one table. An SG string inverter's
#: document carries the section too, and the diagnostics download asks for it.
#:
#: 30 lets a sibling probe say **`refused`**: a unit that answered with an
#: exception, where before 30 every failure at a sibling unit was `no answer`.
#: The pack units are read with the contention back-off too. A document is
#: named by the rules of its day: a `battery-thirdparty` before 30 is a
#: `battery-unknown` now, and its measured `winet` a `module`.
#:
#: 31 admits **`register_dump.no_answer`** (`dump.NO_ANSWER`), every dump's:
#: the addresses whose single-address read got no answer at all, apart from
#: the ones the device refused. Both are None in the bands. Before 31 a None
#: word is either, so a generator never takes it as evidence that a firmware
#: lacks the register (`dump.no_answer_addresses` is None there).
#:
#: 32 admits **`wallbox.masked_stand_ins`**: a short stand-in for each masked
#: block but the serial (input 21211-21214, holding 21250-21259), keyed like
#: the dump (`wallbox.block_stand_ins`), so two wallboxes' documents say
#: whether a block identifies the unit without publishing it. Before 32 the
#: blocks are only `null`, and "not answered" must be told from "predates it".
#:
#: 33 admits the probe **"unit 3 meter device code"** and a **`meter`**
#: section (`meter_from_dump`): a Sungrow meter's block at unit 3, such as an
#: EB80S EnergyBridge's, raw with its serial masked and a stand-in in its
#: place. Before 33 nothing asked unit 3 for a meter, so a document without
#: the probe says nothing about one.
#:
#: 34 says that **every kept result in the document is from 34 on**. Home
#: Assistant keeps test runs and the readings' checks under this number
#: (`kept_firmware.py`), so an update of the integration that raises it
#: starts all of them again. Before 34 they were kept over a new schema, and
#: an SH's over a firmware update too, so a run in an older document may be
#: from an earlier firmware than the one it names. An SG's dump also asks for
#: 2582 and 13250 (`dump.SG_BANDS`).
#:
#: Raising this therefore costs every house its kept results: do it where
#: they should be measured again, or where a reader must tell the documents
#: apart.
SCHEMA = 34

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


def wallbox_document(
    *,
    command_line: str,
    read_at: str,
    user_inputs: Mapping[str, object],
    address_tail: str,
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
        "schema": SCHEMA,
        "document": WALLBOX_DOCUMENT,
        "command_line": command_line,
        "read_at": read_at,
        "user_inputs": {key: value for key, value in user_inputs.items() if value},
        "ip_address_last_two_octets": address_tail,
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
    publish_address: bool,
    device_type_code: int | str | None,
    output_type: object,
    serial: str,
    firmware: object,
    connection: object,
    readings: object,
    capability_probes: Mapping[str, object],
    contention: Mapping[str, object] | None = None,
    register_dump: Mapping[str, Any] | None = None,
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
    otherwise be published as words. `wallbox` is a finished section, from
    `wallbox_section` or `wallbox_from_dump`, which own its mask, and `meter`
    one from `meter_from_dump`, which owns the meter's. A
    `battery_pack` with no value read is left out: a pack that answered its
    presence probe already says so under `capability_probes`.
    """
    from . import dump as dump_module

    document: dict[str, object] = {
        "schema": SCHEMA,
        "command_line": command_line,
        "read_at": read_at,
        "user_inputs": dict(user_inputs),
        "ip_address_last_two_octets": address_tail(host, publish_address),
        "device": device_block(device_type_code, output_type, serial),
        "firmware": firmware,
        "connection": (
            measured_connection(connection)
            if isinstance(connection, Mapping)
            else connection
        ),
        "readings": readings,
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
        document["register_dump"] = dump_module.masked(dict(register_dump))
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
    publish_address: bool,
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
        publish_address=publish_address,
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


def local_time(read_at: str, zone: str = "Europe/Berlin") -> str:
    """Render an ISO timestamp in the diagnosis's local zone when available."""
    try:
        from zoneinfo import ZoneInfo

        moment = datetime.fromisoformat(read_at).astimezone(ZoneInfo(zone))
    except (ValueError, KeyError, ModuleNotFoundError):
        return read_at
    return moment.isoformat(timespec="seconds")
