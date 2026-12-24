#!/usr/bin/env python3
"""Build the table of which entities each firmware supports, inverter and pack.

    python scripts/generate/generate_firmware_support.py           # write the page
    python scripts/generate/generate_firmware_support.py --check   # or check it

The question it answers: *do inverters on the same firmware
support the same registers?* So a column is a **platform and firmware**
(`SAPPHIRE-H B001.V000.P023`), every model seen on it pooled, and a row is an
entity the integration can create on the inverter. Where the models in one
column disagree, the cell says **split** and names them: that is the
assumption failing, and the place to look.

Each diagnosis's raw `register_dump` is replayed through the integration's own
decoding -- the field's address, word count and `nan` -- and its own
`capabilities.probe` and `resolve`, so a cell says what that device answered
for the registers the entity reads, not what a hand-kept list claims. A
column is split by transport, because a WiNet-S refuses some blocks and
answers 0 where the inverter answers "unavailable": a difference the dongle
makes is not the firmware's.

The controls come first, in a table of their own with their registers: a
control the integration offers only where a write was watched
(`CONFIRMED_ON_FIRMWARE`) reads *read* on every other firmware that answers it.
A diagnosis with a capability test and no dump is a column's evidence for its
writes, and for nothing else.

What it cannot see it says so: an address no dump reached is *untested*, not
absent, and a battery or meter a house does not have is *not fitted*, not a
firmware that lacks it.

An SBR or SBH pack gets a table of its own, columned by its BCU firmware: it
is a device on its own unit, with firmware of its own. Its evidence is the
diagnosis's `battery_pack` block, which the library already decoded, rather than
the inverter's dump.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
import sys
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts" / "helpers"))
sys.path.insert(0, str(REPO / "scripts" / "generate"))

from firmware_cells import (  # noqa: E402
    LOST,
    MARKS,
    NO,
    NOT_FITTED,
    READ_ONLY,
    UNSETTLED,
    UNTESTED,
    WRITE_ONLY,
    YES,
    ZERO,
    Mark,
    cell_of,
    escape,
    ranges,
    row_label,
    shown_as,
)
from firmware_measured import measured_table  # noqa: E402
from firmware_packs import pack_readings, pack_table, registers_by_pack_row  # noqa: E402
from firmware_readings import (  # noqa: E402
    FIELDS,
    TRAILING,
    Column,
    NotRead,
    Reading,
    all_readings,
    decode,
    dump_words,
    masked,
)
import review_names  # noqa: E402

from sungrow_modbus import Capability  # noqa: E402
from sungrow_modbus.capability_test import coverage  # noqa: E402
from sungrow_modbus.dump import DUMP_BANDS  # noqa: E402
from sungrow_modbus.hybrid_inverter import capabilities, layout, registers  # noqa: E402
from sungrow_modbus.string_inverter.firmware import POWER_LIMITATION_CONFIRMED  # noqa: E402
from sungrow_modbus.string_inverter.registers import MODELS as SG_MODELS  # noqa: E402

OUTPUT = REPO / "doc" / "firmware_support.md"

#: Capabilities that say what a house has fitted rather than what the
#: firmware can do. A diagnosis without one marks the entities needing it *not
#: fitted*: a house without a battery is no evidence about battery registers.
WIRING = frozenset(
    {
        Capability.BATTERY,
        Capability.SUNGROW_BATTERY,
        Capability.METER_DIRECT,
        Capability.METER_CHANNEL_2,
    }
)

#: Registers that report a part of the installation, by part. Where a diagnosis
#: lacks the part, a register that does not answer is *not fitted* rather
#: than absent; one that does answer is still evidence. The meter registers
#: carry no `requires` -- the integration creates them everywhere -- so this
#: is the only place a meterless house (a cluster slave, a meter on an EMS)
#: is told from a firmware that lacks the block.
PART_FIELDS: dict[str, frozenset[str]] = {
    "meter": frozenset(
        {
            name
            for name in registers.InverterFastInput.declared_fields
            if name.startswith("meter_")
        }
        | {"meter_active_power", "export_power_raw", "load_power"}
    ),
    # 65535 from an inverter with no battery (fwitten's slave).
    "battery": frozenset({"battery_power_unsigned"}),
    "communication module": frozenset({"communication_module_firmware_version"}),
    "Sungrow pack": frozenset(
        {"battery_firmware_version", "sungrow_version_4_sungrow_battery"}
    ),
}

#: The domains an owner writes to, where a confirmed write is worth a mark.
WRITABLE = frozenset({"number", "switch", "select", "time"})

#: The topic the writable entities share, whatever their own would be.
SETTINGS = "Settings"


def _reads(description: object) -> tuple[str, ...]:
    """Return the register fields an entity reads."""
    depends = tuple(getattr(description, "depends_on", ()) or ())
    if depends:
        return depends
    names = [
        getattr(description, "field", None),
        getattr(description, "minute_field", None),
    ]
    return tuple(name for name in names if name and name in FIELDS)


def _capability_answer(reading: Reading, capability: Capability) -> str:
    """Return what a diagnosis says about a capability the integration probes.

    YES where the integration granted it. Otherwise the probe's own registers
    decide between absent and *cannot tell*: an all-zero answer is absent to
    the integration (`ZERO_MEANS_ABSENT`, `GRANTED_ONLY_BY`) but is also what
    a real tracker reads at night and what a dongle answers for "unavailable".
    """
    if capability in reading.capabilities:
        return YES
    probe_fields = capabilities.PROBES.get(capability, ())
    try:
        values = [decode(reading.dump, name) for name in probe_fields]
    except NotRead:
        return UNTESTED
    zero_absent = (
        capability in capabilities.ZERO_MEANS_ABSENT
        or capability in capabilities.GRANTED_ONLY_BY
    )
    if values and zero_absent and all(value == 0 for value in values):
        return ZERO
    unread = zip(probe_fields, values, strict=True)
    return _failure(reading, [name for name, value in unread if value is None])


def _failure(reading: Reading, names: list[str]) -> str:
    """Return what the fields that read as None say: refused, or not at all.

    `NO` where one answered with its "unavailable" value or was refused. A
    word that failed to read is `LOST` where the dump recorded no answer for
    it, and `UNSETTLED` in a dump from before it could
    (`.wiki/wiki/concepts/failed-read-is-not-refusal.md`).
    """
    states = set()
    for name in names:
        space, field = FIELDS[name]
        failed = [
            address
            for address, word in zip(
                range(field.address, field.address + field.count),
                dump_words(reading.dump, name),
                strict=True,
            )
            if word is None
        ]
        if not failed:
            states.add(NO)
        elif reading.lost is None:
            states.add(UNSETTLED)
        elif all((space, address) in reading.lost for address in failed):
            states.add(LOST)
        else:
            states.add(NO)
    for state in (NO, UNSETTLED, LOST):
        if state in states:
            return state
    return NO


def _answer(reading: Reading, description: object) -> str:
    """Return what one diagnosis says about one entity."""
    fields = _reads(description)
    if not fields:
        return UNTESTED
    required = getattr(description, "requires", None)
    required = capabilities.CONTROL_REQUIRES.get(required, required)
    try:
        values = [decode(reading.dump, name) for name in fields]
    except NotRead:
        return UNTESTED
    if required in WIRING:
        if required not in reading.capabilities:
            return NOT_FITTED
        answer = YES
    elif required is not None:
        answer = _capability_answer(reading, required)
    else:
        answer = YES
    missing = [
        name for name, value in zip(fields, values, strict=True) if value is None
    ]
    if answer == YES and missing:
        # A field whose `nan` holds 0 (5639's capacity) answered with zeros:
        # the device has nothing to report there, which says nothing about
        # the firmware -- a Pylontech beside an SBR on one firmware is not a
        # split. Anything else unknown did not answer.
        zeros = all(
            0 in (getattr(FIELDS[name][1], "nan", None) or ())
            and all(word == 0 for word in dump_words(reading.dump, name))
            for name in missing
        )
        answer = ZERO if zeros else _failure(reading, missing)
    if answer in (NO, UNSETTLED, LOST) and any(
        name in PART_FIELDS[part] and part not in reading.parts
        for name in fields
        for part in PART_FIELDS
    ):
        return NOT_FITTED
    return answer


def _confirmed(column: Column, readings: list[Reading], description: object) -> bool:
    """Whether a write to this entity is confirmed on this column's firmware.

    A gated control by its gate alone: the integration offers it nowhere else,
    whatever a run's write of the same register said.
    """
    if _gated(description):
        return _granted(column, description)
    fields = {
        getattr(description, "field", None),
        getattr(description, "minute_field", None),
    }
    return any(fields & (r.written | r.watched) for r in readings)


def _gated(description: object) -> bool:
    """Whether the integration offers this control by firmware only."""
    return getattr(description, "requires", None) in capabilities.CONFIRMED_ON_FIRMWARE


def _granted(column: Column, description: object) -> bool:
    """Whether this column's firmware is one a gated control is offered on."""
    versions = capabilities.CONFIRMED_ON_FIRMWARE[
        getattr(description, "requires", None)  # type: ignore[index]
    ]
    return f"{column.platform}_{column.firmware}" in versions


#: How far the diagnosis tests an entity, weakest first.
READ, WRITTEN, WATCHED = "read", "written", "watched"


def _dumped(name: str) -> bool:
    """Whether the raw dump reaches every word of a field and can decode it."""
    if name not in FIELDS or name in layout.COUNTS:
        return False
    space, field = FIELDS[name]
    return all(
        any(
            band_space == space and start <= address < start + count
            for band_space, start, count, _why in DUMP_BANDS
        )
        and not masked(space, address)
        for address in range(field.address, field.address + field.count)
    )


def _coverage(domain: str, description: object) -> str:
    """Return how far the diagnosis tests an entity, whatever any one house did.

    *read* where the raw dump reaches its registers, so a column can answer
    for it; *written* where the capability test's readback walk writes it and
    checks the raw word; *watched* where a behavioural check writes it and
    judges what the inverter did. Empty where none of them reaches it.
    """
    fields = _reads(description)
    levels = []
    if fields and all(_dumped(name) for name in fields):
        levels.append(READ)
    # Any entity whose own register the test writes, a read-only sensor
    # included: the site import limit is a sensor here, and the check that
    # writes 32998 is what would make it a control.
    own = {
        getattr(description, "field", None),
        getattr(description, "minute_field", None),
    }
    if own & coverage.WRITTEN:
        levels.append(WRITTEN)
    if own & coverage.WATCHED:
        levels.append(WATCHED)
    return " + ".join(levels)


def _columns(readings: list[Any]) -> dict[Column, list[Any]]:
    """Group the readings by platform, firmware and link, in a stable order."""
    grouped: dict[Column, list[Any]] = defaultdict(list)
    for reading in readings:
        column = Column(
            reading.platform, reading.firmware, reading.dongle, reading.logger
        )
        grouped[column].append(reading)
    return dict(
        sorted(
            grouped.items(),
            key=lambda kv: (
                kv[0].platform,
                kv[0].firmware,
                kv[0].dongle,
                kv[0].logger,
            ),
        )
    )


def _rows() -> list[tuple[str, str, str, object]]:
    """Return (topic, domain, name, description) for every inverter entity."""
    names = review_names._names()
    rows = []
    for device, domain, description in review_names._descriptions():
        if device is not review_names.INVERTER:
            continue
        key = str(getattr(description, "translation_key", None) or description.key)  # type: ignore[attr-defined]
        unit = str(getattr(description, "native_unit_of_measurement", None) or "")
        name = names.get((domain, key), key)
        topic = review_names._topic(
            review_names.Row(review_names.INVERTER, domain, key, name, "", unit, "")
        )
        if domain in WRITABLE:
            topic = SETTINGS
        rows.append((topic, domain, name, description))
    return rows


def _registers(description: object) -> str:
    """Return the registers an inverter entity reads."""
    return ranges([FIELDS[name] for name in _reads(description) if name in FIELDS])


def _matrix(
    columns: dict[Column, list[Reading]],
) -> list[tuple[str, str, list[Mark]]]:
    """Return (topic, row label, one cell per column) for every inverter entity."""
    matrix = []
    for topic, domain, name, description in _rows():
        write = domain in WRITABLE
        cells = []
        for column, members in columns.items():
            cell = cell_of(
                [(r, _answer(r, description)) for r in members],
                write and _confirmed(column, members, description),
            )
            cell.withheld = (
                write and _gated(description) and not _granted(column, description)
            )
            cells.append(cell)
        matrix.append((topic, row_label(domain, name), cells))
    return sorted(matrix, key=lambda row: (row[0], row[1]))


def _about_row() -> dict[tuple[str, str], tuple[str, str]]:
    """Return {(topic, row label): (registers, coverage)} for every entity."""
    return {
        (topic, row_label(domain, name)): (
            _registers(description),
            _coverage(domain, description),
        )
        for topic, domain, name, description in _rows()
    }


def _firmware_differences(
    columns: list[Column], matrix: list[tuple[str, str, list[str]]]
) -> list[str]:
    """Return the lines naming each entity whose answer moves with firmware.

    Within one platform and one link, so neither the model family nor the
    dongle can be what differs. Untested, not-fitted, cannot-tell and
    no-answer cells are no answer, and so is a ✗ that rests only on documents
    before schema 31 (`Mark.settled`), which cannot tell a refusal from a lost
    read. A write mark is not a difference in what the device answers.
    """
    groups: dict[tuple[str, str], list[int]] = defaultdict(list)
    for index, column in enumerate(columns):
        groups[(column.platform, column.link)].append(index)
    lines: list[str] = []
    for (platform, link), indexes in groups.items():
        if len(indexes) < 2:
            continue
        versions = ", ".join(columns[i].firmware for i in indexes)
        moved = []
        for _topic, label, cells in matrix:
            answered = {
                i: cells[i].removesuffix(" W")
                for i in indexes
                if cells[i]
                not in (
                    MARKS[UNTESTED],
                    MARKS[NOT_FITTED],
                    MARKS[ZERO],
                    MARKS[LOST],
                    WRITE_ONLY,
                )
                and getattr(cells[i], "settled", True)
            }
            if len(set(answered.values())) > 1:
                moved.append(
                    f"  - {label}: "
                    + ", ".join(
                        f"{columns[i].firmware} {mark}" for i, mark in answered.items()
                    )
                )
        lines.append(
            f"- **{platform}, {link}** ({versions}): "
            + (f"{len(moved)} differ." if moved else "nothing differs.")
        )
        lines += moved
    return lines or ["- No platform has two firmware versions over one link yet."]


def _summary(
    columns: list[Column], matrix: list[tuple[str, str, list[str]]], what: str
) -> list[str]:
    """Return a part's answer: the split cells, then what moves with firmware."""
    splits = [
        (label, columns[i])
        for _topic, label, cells in matrix
        for i, cell in enumerate(cells)
        if cell.startswith("**split**")
    ]
    lines = ["### What the diagnoses say so far", ""]
    if splits:
        lines += [
            f"**{len(splits)} cell(s) split**: {what} on one firmware disagree.",
            "",
            *(
                f"- {label}, in {column.platform} {column.heading}"
                for label, column in splits
            ),
        ]
    else:
        lines += [
            f"**No cell is split.** Wherever two {what} on one firmware were both",
            "diagnosed, they answered every entity's registers alike, once what a",
            "house has fitted is set aside. The assumption holds on this evidence;",
            f"it is tested only where a column pools more than one of the {what}.",
        ]
    return [
        *lines,
        "",
        "What moves between firmware versions of one platform, over one kind of link:",
        "",
        *_firmware_differences(columns, matrix),
    ]


def _column_key(
    columns: dict[Column, list[Any]],
    prefix: str,
    links: dict[str, str],
    skipped: list[str],
    why: str,
    *,
    builds: bool = False,
) -> list[str]:
    """Return a part's column key, and the diagnoses it could not place."""
    lines = [
        "### Columns",
        "",
        "| Column | Platform | Firmware | "
        + ("Version 1 | " if builds else "")
        + "Link | Models | Diagnoses |",
        "| --- | --- | --- | --- | --- | --- |" + (" --- |" if builds else ""),
    ]
    for index, (column, members) in enumerate(columns.items(), 1):
        models = ", ".join(sorted({r.model for r in members}))
        build = ""
        if builds:
            build = f"{', '.join(sorted({r.build for r in members if r.build}))} | "
        lines.append(
            f"| {prefix}{index} | {column.platform} | {column.firmware} | {build}"
            f"{links.get(column.link, column.link)} | {models} | {len(members)} |"
        )
    if skipped:
        lines += ["", f"Left out, {why}:", "", *(f"- `{label}`" for label in skipped)]
    return lines


def _tables(
    matrix: list[tuple[str, str, list[str]]],
    count: int,
    prefix: str,
    about: Callable[[str, str], tuple[str, str]],
) -> list[str]:
    """Return the part's tables, one per topic where the rows carry one."""
    header = (
        "| Entity | Register | Diagnosis | "
        + " | ".join(f"{prefix}{i}" for i in range(1, count + 1))
        + " |"
    )
    rule = "| --- | --- | --- |" + " --- |" * count
    lines: list[str] = []
    current = None
    for topic, label, cells in matrix:
        if topic != current or not lines:
            lines += ["", f"### {topic or 'Entities'}", "", header, rule]
            current = topic
        registers, covered = about(topic, label)
        lines.append(
            f"| {escape(label)} | {registers} | {covered} | "
            + " | ".join(shown_as(cell) for cell in cells)
            + " |"
        )
    return lines


def _string_inverters() -> list[str]:
    """Return the SG section: the one setting, and where it is offered."""
    lines = [
        "## SG string inverters",
        "",
        "An SG has one setting, *Power limit* (registers 5007 h and 5008 h), offered",
        "only where a write was watched limiting the output. Everywhere else it is a",
        "reading. An SG reports no firmware string of its own, so the type code counts",
        "with the ARM and DSP versions.",
        "",
        "| Model | Type code | ARM | DSP |",
        "| --- | --- | --- | --- |",
    ]
    for key in sorted(POWER_LIMITATION_CONFIRMED):
        code, arm, dsp = key.split("/")
        model = SG_MODELS.get(int(code, 16), "unknown")
        lines.append(f"| {model} | `{code}` | `{arm}` | `{dsp}` |")
    return lines


def render() -> str:
    """Return the whole page."""
    readings, skipped = all_readings()
    columns = _columns(readings)
    matrix = _matrix(columns)
    about = _about_row()
    settings = [row for row in matrix if row[0] == SETTINGS]
    entities = [row for row in matrix if row[0] != SETTINGS]
    packs, packs_skipped = pack_readings()
    pack_columns = _columns(packs)
    pack_matrix = pack_table(pack_columns)
    pack_registers = registers_by_pack_row()
    lines = [
        "# Entities by firmware",
        "",
        "**Generated — do not edit.** `scripts/generate/generate_firmware_support.py`",
        "builds this from the diagnoses in",
        "[device-diagnosis/results/](../device-diagnosis/results/),"
        " and CI checks that it",
        "matches. [compatibility.md](compatibility.md) has the diagnoses themselves,",
        "one row each.",
        "",
        "The question: **do devices on the same firmware support the same",
        "registers?** A column is one platform and firmware, every model seen on",
        "it pooled, so a cell marked **split** is a place where models on one",
        "firmware disagree, and names them. A row is an entity the integration",
        "can create: the inverter's [settings](#settings), what the capability test",
        "measured, the inverter's readings, then an SBR or SBH battery pack. An SG",
        "string inverter has [one setting](#sg-string-inverters). The wallbox's own",
        "registers are not in this page.",
        "",
        "**Register** is the number in Sungrow's documents, one above the protocol",
        "address; `h` marks a holding register, the rest are input registers.",
        "",
        "## Reading the tables",
        "",
        "| Mark | Means |",
        "| --- | --- |",
        "| ✓ | Answered with a value. |",
        "| ✓ W | A setting, and a write was confirmed on this firmware: read back"
        " or taken over a cable by the [capability test]"
        "(../.wiki/wiki/concepts/capability-test.md),"
        " or its effect watched over any link. |",
        f"| {WRITE_ONLY} | The same, where no diagnosis of this column has a"
        " register dump. |",
        "| ✓ on a setting | Offered as a setting; no write confirmed on this"
        " firmware yet. |",
        f"| {READ_ONLY} | The register answers, but the integration offers no"
        " setting: it waits for a write watched on this firmware"
        " (`CONFIRMED_ON_FIRMWARE`). What it holds is shown as a reading. |",
        '| ✗ | Answered "unavailable" or refused. In a diagnosis before'
        " schema 31 also a read that got no answer, which it cannot tell from a"
        " refusal: such a ✗ never counts as a firmware difference. |",
        f"| {MARKS[LOST]} | Did not answer: the read timed out or the link failed"
        " (recorded from schema 31). No evidence either way. |",
        "| 0? | Answered only zeros where the integration reads zero as absent"
        ' (MPPT3 at night, a dongle\'s stand-in for "unavailable"): cannot tell. |',
        f"| {MARKS[NOT_FITTED]} | Not fitted: needs a part (battery, meter,"
        " dual-channel meter, communication module, Sungrow pack, a pack module)"
        " none of these houses has. |",
        "| *(empty)* | Untested: no diagnosis reached these registers, or none can"
        " read them (the masked serial; the padded firmware strings at 2613 and"
        " 2629). |",
        "",
        "The **Diagnosis** column says how far a diagnosis can test the entity on"
        " any inverter, before a column says what one did:",
        "",
        "| Diagnosis | Means |",
        "| --- | --- |",
        f"| {READ} | The raw register dump reaches its registers, so the columns"
        " can answer for it. |",
        f"| {WRITTEN} | The capability test writes it and checks the raw word it"
        " reads back against the specification's scale. |",
        f"| {WATCHED} | A behavioural check of the capability test writes it and"
        " watches what the inverter does. |",
        "| *(empty)* | No part of the diagnosis reaches it: a column can only be"
        " empty there. |",
        "",
        "A **dongle** column was read through a WiNet-S, which refuses some blocks",
        'and answers 0 where the inverter answers "unavailable"; a **Logger** column',
        "through a Logger, which forwards fewer registers still. Compare a column",
        "only with one of the same link.",
        "",
        "## Inverters",
        "",
        "Each diagnosis's raw register dump is replayed through the integration's",
        "own decoding and capability probe, so a cell is what the inverter",
        "answered for the registers that entity reads.",
        "",
        "**Version 1** (register 2582) names the builds a firmware was seen in: an",
        "update can change it and keep the firmware's name, and such builds share a",
        "column.",
        "",
        *_summary(list(columns), matrix, "models"),
        "",
        *_column_key(
            columns,
            "",
            {},
            skipped,
            "with neither a register dump nor a capability test, no firmware or no"
            " way to tell the link",
            builds=True,
        ),
        *_tables(
            settings, len(columns), "", lambda topic, label: about[(topic, label)]
        ),
        "",
        *measured_table(columns),
        *_tables(
            entities, len(columns), "", lambda topic, label: about[(topic, label)]
        ),
        "",
        *_string_inverters(),
        "",
        "## Battery packs",
        "",
        "A pack is a device on its own unit with firmware of its own, so a column",
        "is its **BCU firmware**, the battery firmware string the inverter reports",
        "at register 13280. Over the inverter's LAN port the pack answers on unit",
        "200; through a WiNet-S, on unit 2. The model is the one the inverter's",
        "capacity register (5639) matches. A cell is the diagnosis's own decoded",
        "reading of the pack: a component the pack refused with an exception is",
        "absent, one lost to the link is untested.",
        "",
        f"A firmware written `22011.01.30{TRAILING}44` is one whose string carries",
        "bytes **after** its terminating NUL, which several packs do. Those bytes",
        "are part of the reading, so such a column is not the same column as the",
        "string without them.",
        "",
        *_summary(list(pack_columns), pack_matrix, "pack models"),
        "",
        *_column_key(
            pack_columns,
            "B",
            {
                "direct": "unit 200 (cable)",
                "dongle": "unit 2 (dongle)",
                "Logger": "unit 2 (Logger)",
            },
            packs_skipped,
            "with a battery firmware but no pack reading, or no battery firmware",
        ),
        *_tables(
            pack_matrix,
            len(pack_columns),
            "B",
            lambda _topic, label: (pack_registers[label], READ),
        ),
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    """Write the page, or check the committed one is current."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    rendered = render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != rendered:
            print(
                f"{OUTPUT.relative_to(REPO)} is stale.\n"
                "Run scripts/generate/generate_firmware_support.py and commit the "
                "result.",
                file=sys.stderr,
            )
            return 1
        print(f"{OUTPUT.relative_to(REPO)} matches the diagnoses")
        return 0

    OUTPUT.write_text(rendered, encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
