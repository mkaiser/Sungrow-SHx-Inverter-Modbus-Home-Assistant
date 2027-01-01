"""Which addresses a diagnosis asks, and what an answer means.

`PROBES` says which registers settle a question, `classify` what came back, and
the `*_unit` functions which device that puts at a unit id.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from enum import StrEnum

from .addresses import METER_DEVICE_CODE, WALLBOX_SERIAL, field_address, reg
from .battery import PACK_UNITS, PACK_VOLTAGE

#: Values the specification uses for "this measuring point is not here".
#: U16, U32, S16, S32.
UNAVAILABLE = frozenset({0xFFFF, 0x7FFF})


class State(StrEnum):
    """What one probe's read established, in the diagnosis's own vocabulary.

    Four states, and the distinction between the last two is the one that
    matters most. A device answering an exception 0x02 has **told** you the
    register is not there; a read that timed out has told you nothing at all,
    and from this end a silent inverter and a tunnel that lost the answer look
    identical. Collapsing them would put a guess into `layout.py`.
    """

    PRESENT = "present"
    """It answered with something other than the unavailable sentinel."""

    UNAVAILABLE = "unavailable"
    """It answered, with the specification's "not here" value."""

    REFUSED = "refused"
    """The device rejected the read. Evidence about the register."""

    NO_ANSWER = "no answer"
    """Nothing came back. Evidence about the link, not the register."""


#: The probe whose answer decides the transport: register 6100 is not
#: forwarded by a WiNet-S or a Logger, so it answers only on a direct path.
DIRECT_ONLY_LABEL = "PV power of today (6100, direct-only)"

#: The probe of the inverter's firmware string, which some measured firmware
#: hangs up on or never answers (`capabilities.ABSENT_ON_FIRMWARE`).
FIRMWARE_BLOCK_LABEL = "firmware block (13250, spec V1.1.7+)"

#: What to read to establish each capability axis.
#:
#: Addresses are **protocol addresses**, written as `reg()` of the register
#: number in Sungrow's document -- so `("device type code (5000)", …,
#: reg(5000), …)` reads what the document calls register 5000. The label is
#: what a published document and `doc/compatibility.md` are keyed on, so it
#: is part of the format: renaming one silently unrelates a new reading from
#: every old one.
#:
#: The probes a document's label is read from (`document_label`), named once.
METER_VOLTAGE_LABEL = "meter phase A voltage (5741)"
BATTERY_CAPACITY_LABEL = "battery capacity (5639)"

#: (label, space, address, count, axis)
PROBES: tuple[tuple[str, str, int, int, str], ...] = (
    ("device type code (5000)", "input", reg(5000), 1, "model"),
    ("nominal output power (5001)", "input", reg(5001), 1, "model"),
    ("output type (5002)", "input", reg(5002), 1, "phase"),
    ("MPPT1 voltage", "input", reg(5011), 1, "mppt"),
    ("MPPT2 voltage", "input", reg(5013), 1, "mppt"),
    ("MPPT3 voltage", "input", reg(5015), 1, "mppt"),
    ("MPPT4 voltage", "input", reg(5115), 1, "mppt"),
    ("phase A voltage", "input", reg(5019), 1, "phase"),
    ("phase B voltage", "input", reg(5020), 1, "phase"),
    ("phase C voltage", "input", reg(5021), 1, "phase"),
    (METER_VOLTAGE_LABEL, "input", reg(5741), 1, "meter"),
    ("meter phase A current (5744)", "input", reg(5744), 1, "meter"),
    ("battery voltage", "input", reg(13020), 1, "battery"),
    ("battery level", "input", reg(13023), 1, "battery"),
    ("battery temperature", "input", reg(13025), 1, "battery"),
    (BATTERY_CAPACITY_LABEL, "input", reg(5639), 1, "battery"),
    # 6100 before 13250: a firmware that never answers 13250 leaves a proxy
    # holding the link, and the question after it then gets nothing (#813).
    (DIRECT_ONLY_LABEL, "input", reg(6100), 2, "transport"),
    (FIRMWARE_BLOCK_LABEL, "input", reg(13250), 1, "firmware"),
    ("PV power limitation (13018, V1.1.10+)", "holding", reg(13018), 1, "firmware"),
)


def probes_without(
    skipped_components: Collection[str],
) -> tuple[tuple[str, str, int, int, str], ...]:
    """Return `PROBES`, less the one a skipped component would answer.

    For a reading beside a running poll: a register the firmware is measured
    not to answer costs a Modbus proxy its whole timeout, and the next poll
    with it (#813). Left out rather than recorded as `no answer`: a probe's
    absence from a document means the question was not asked.
    """
    if "firmware_block_inverter" not in skipped_components:
        return PROBES
    return tuple(probe for probe in PROBES if probe[0] != FIRMWARE_BLOCK_LABEL)


#: The firmware strings, which decide more than the model does.
#:
#: Which registers a device answers moves between versions, so a diagnosis
#: without them cannot be compared with one taken a year later. Two of these
#: are worth knowing the character of: **arm** and **dsp** have been identical
#: on every document ever collected, because they identify *hardware* rather
#: than updatable firmware -- so matching readings are evidence of nothing.
#: `sungrow_version_1`, in the ordinary readings, is the field that actually
#: tracks an update.
#:
#: `communication_module` is **not** a connection signal. It names the module
#: that is *fitted*, not the one in the path, and through a dongle it can
#: answer empty -- wrong in both directions. It is reported beside register
#: 6100, which decides transport, as a separate fact.
#:
#: Each published name, by the inverter field that holds it: the one table,
#: so a diagnosis reading raw words and one reading polled fields cannot drift.
FIRMWARE_FIELDS: dict[str, str] = {
    "arm": "sungrow_arm_software",
    "dsp": "sungrow_dsp_software",
    "inverter": "inverter_firmware_version",
    "communication_module": "communication_module_firmware_version",
    "battery": "battery_firmware_version",
}

#: The same, as raw reads for a producer that has no polled device:
#: (name, space, address, count), from the register map.
FIRMWARE_STRINGS: tuple[tuple[str, str, int, int], ...] = tuple(
    (name, where.space, where.address, where.length)
    for name, where in (
        (name, field_address(field)) for name, field in FIRMWARE_FIELDS.items()
    )
)

#: How many words a presence probe reads -- "does anything answer at this
#: unit" -- whatever the register's own width. Enough to tell an answer from
#: a refusal, and the count every published document was read with.
PRESENCE_WORDS = 2

#: The sibling probe that asks a pack unit for the SBR module block, by unit.
#: Its answer decides the filename's battery word, so it is read with the
#: contention back-off (`diagnosis.async_probe_siblings`).
PACK_PROBES: dict[int, str] = {
    unit: f"unit {unit} SBR battery module block" for unit in PACK_UNITS
}

#: The probes for a Sungrow meter, by forwarding unit. An EB80S EnergyBridge
#: answers at 3 as the meter block from 4096 (#806), and a wallbox's serial
#: probe there finds nothing on it; where two packs take 2 and 3, a dongle
#: forwards an EB80T at 4 (#839).
METER_PROBES: dict[int, str] = {
    3: "unit 3 meter device code",
    4: "unit 4 meter device code",
}

#: Units asked only where the unit before them answered, words or a refusal:
#: behind a dongle forwarding has no gap at the houses read, and each unit
#: nobody answers on costs its retries' timeouts, 20 s apiece behind a proxy.
AFTER_ANSWER: dict[int, int] = {4: 3}

#: A further pack's probe, by label: its unit, and the first pack's unit it is
#: asked only after. The WiNet-S2's own record at bigz2012 and at #839 puts a
#: second pack at 3 through the dongle and 201 over the cable. Asked with short
#: retries, not the contention back-off: it decides no filename, only whether
#: a second pack's registers are read too (T-347 (Second battery pack)).
FURTHER_PACK_PROBES: dict[str, tuple[int, int]] = {
    "unit 3 SBR battery module block": (3, 2),
    "unit 201 SBR battery module block": (201, 200),
}

#: Devices that live on unit ids of their own behind the inverter's endpoint,
#: as (published label, unit, input address). Any answer is `present`; a
#: failure is `refused` or `no answer` as `diagnosis.failure_state` tells
#: them apart (from schema 30), because an exception response from a pack
#: unit is what tells a third-party pack from a lost read.
#:
#: A WiNet-S forwards the SBR at unit 2 instead of 200 -- measured on three
#: dongles -- and unit 2 is also where a slave inverter lives, so the device
#: type code is read there too: a slave answers it and a battery does not.
SIBLING_PROBES: tuple[tuple[str, int, int], ...] = (
    *((label, unit, PACK_VOLTAGE.address) for unit, label in PACK_PROBES.items()),
    (
        "unit 2 inverter device type code",
        2,
        field_address("device_type_code").address,
    ),
    ("unit 3 wallbox serial", 3, WALLBOX_SERIAL.address),
    ("unit 248 wallbox serial (direct)", 248, WALLBOX_SERIAL.address),
    *((label, unit, METER_DEVICE_CODE.address) for unit, label in METER_PROBES.items()),
    *(
        (label, unit, PACK_VOLTAGE.address)
        for label, (unit, _) in FURTHER_PACK_PROBES.items()
    ),
)

#: The wallbox labels by unit, through a dongle and at its own address.
WALLBOX_PROBES: dict[int, str] = {
    3: "unit 3 wallbox serial",
    248: "unit 248 wallbox serial (direct)",
}


def slave_inverter_at(states: Mapping[str, object], unit: int) -> bool:
    """Whether an inverter, not a battery, answered at this sibling unit."""
    return states.get(f"unit {unit} inverter device type code") == State.PRESENT


def battery_pack_unit(states: Mapping[str, object]) -> int | None:
    """Return the unit a Sungrow pack answered on, from the sibling probes.

    `states` maps each probe label to its state. Unit 200 first, as the
    specification places it; unit 2 only where no inverter answered there,
    or a master/slave pair would report the slave as the master's pack.
    """
    for unit, label in PACK_PROBES.items():
        if states.get(label) != State.PRESENT:
            continue
        if unit != 200 and slave_inverter_at(states, unit):
            continue
        return unit
    return None


def further_pack_units(
    states: Mapping[str, object], values: Mapping[str, Sequence[int]]
) -> tuple[int, ...]:
    """Return the units a second pack answered on, after the first pack's.

    Only behind a first pack at the unit before it, and only with a voltage:
    a dongle's 0 and the sentinel are no pack (zero means absent).
    """
    first = battery_pack_unit(states)
    return tuple(
        unit
        for label, (unit, after) in FURTHER_PACK_PROBES.items()
        if first == after and _a_reading(states, values, label)
    )


def wallbox_unit(states: Mapping[str, object]) -> int | None:
    """Return the unit a wallbox answered on, from the sibling probes."""
    for unit, label in WALLBOX_PROBES.items():
        if states.get(label) == State.PRESENT:
            return unit
    return None


def meter_unit(
    states: Mapping[str, object], values: Mapping[str, Sequence[int]]
) -> int | None:
    """Return the unit a meter answered on, 3 or 4, from the sibling probes.

    The device code must be a code: a dongle's 0 and the unavailable
    sentinel are not evidence of a device (`classify`), and a wallbox's unit
    is a wallbox's, whatever else it answers.
    """
    for unit, label in METER_PROBES.items():
        if wallbox_unit(states) != unit and _a_reading(states, values, label):
            return unit
    return None


def _a_reading(
    states: Mapping[str, object], values: Mapping[str, Sequence[int]], label: str
) -> bool:
    """Whether a sibling probe read a value: no dongle's 0, no sentinel."""
    words = values.get(label) or []
    return (
        states.get(label) == State.PRESENT
        and bool(words)
        and int(words[0]) != 0
        and int(words[0]) not in UNAVAILABLE
    )


def classify(words: list[int] | tuple[int, ...] | None) -> State:
    """Say what a successful read means, by the specification's convention.

    `None` or an empty read is `NO_ANSWER`; a caller that caught a refusal
    should record `REFUSED` itself, because only it can tell the two apart.
    """
    if not words:
        return State.NO_ANSWER
    if all(int(word) in UNAVAILABLE for word in words):
        return State.UNAVAILABLE
    return State.PRESENT
