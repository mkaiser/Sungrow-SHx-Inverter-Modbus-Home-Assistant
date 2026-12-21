"""How `doc/firmware_support.md` turns a diagnosis into a mark.

The table pools every model on one firmware, so a wrong judgement for one
diagnosis shows up as a **split** -- a claim that the models disagree. Each case
here is one that produced a false split, or would have, when the table was
first generated from the committed diagnoses.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
from types import SimpleNamespace

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts" / "generate"))
sys.path.insert(0, str(REPO / "scripts" / "helpers"))

from firmware_cells import (
    LOST,
    NO,
    NOT_FITTED,
    UNSETTLED,
    UNTESTED,
    WRITE_ONLY,
    YES,
    ZERO,
    cell_of,
    shown_as,
)
from firmware_measured import (
    TIMES_TEN,
    agreed,
    distinct_runs,
    effect_verdict,
    export_factor,
    measured_table,
    tally,
)
from firmware_packs import PackReading, pack_answer, silent_components
from firmware_readings import (
    FIELDS,
    Column,
    Reading,
    all_readings,
    document_capabilities,
    printable,
    watched,
    written,
)
from generate_firmware_support import (
    READ,
    WATCHED,
    WRITABLE,
    WRITTEN,
    _answer,
    _column_key,
    _columns,
    _coverage,
    _firmware_differences,
    _matrix,
    _registers,
    _rows,
)

from sungrow_modbus import Capability
from sungrow_modbus.capability_test import coverage
from sungrow_modbus.capability_test.probes import (
    NOT_PROBED,
    bound_check,
    bounded_probes,
)
from sungrow_modbus.capability_test.verdicts import CONFIRMED, INCONCLUSIVE, REFUSED
from sungrow_modbus.hybrid_inverter import capabilities


def _dump(**words: list[int | None]) -> dict[str, dict[str, int | None]]:
    """Return a register dump holding these fields' words, by field name."""
    dump: dict[str, dict[str, int | None]] = {"input": {}, "holding": {}}
    for name, values in words.items():
        space, field = FIELDS[name]
        for offset, value in enumerate(values):
            dump[space][str(field.address + offset)] = value
    return dump


def _reading(
    dump: dict[str, dict[str, int | None]],
    *,
    model: str = "SH10RT",
    granted: frozenset[Capability] = frozenset(),
    parts: frozenset[str] = frozenset(),
) -> Reading:
    return Reading(
        label="test",
        model=model,
        platform="SAPPHIRE-H",
        firmware="B001.V000.P023",
        dongle=False,
        dump=dump,
        capabilities=granted,
        parts=parts,
        written=frozenset(),
    )


def _entity(field: str, requires: Capability | None = None, **extra) -> object:
    return SimpleNamespace(field=field, requires=requires, depends_on=(), **extra)


def test_a_meterless_house_is_not_fitted_rather_than_absent() -> None:
    """A cluster slave answers "unavailable" for the meter its master owns.

    The meter registers carry no `requires`, so nothing but the house's
    parts tells that apart from a firmware without the block.
    """
    dump = _dump(meter_active_power=[0xFFFF, 0x7FFF])
    entity = _entity("meter_active_power")

    assert _answer(_reading(dump), entity) == NOT_FITTED
    assert _answer(_reading(dump, parts=frozenset({"meter"})), entity) == NO


def test_an_answer_from_a_part_the_house_lacks_still_counts() -> None:
    dump = _dump(meter_active_power=[1200, 0])
    assert _answer(_reading(dump), _entity("meter_active_power")) == YES


def test_a_single_phase_output_type_withdraws_three_phase() -> None:
    """Diagnoses publish 5002 as words; `resolve` needs the code.

    Read as anything else, an SH-RS's phase B and C -- which answer 0 -- were
    granted by the probe and marked supported.
    """
    dump = _dump(phase_b_voltage=[0], phase_c_voltage=[0])
    document = {"device": {"device_type_code": "0x0D1B", "output_type": "single phase"}}
    granted = document_capabilities(document, dump, "SUNSTONE-H_B000.V002.P067")

    assert Capability.THREE_PHASE not in granted
    entity = _entity("phase_b_voltage", Capability.THREE_PHASE)
    assert _answer(_reading(dump, granted=granted), entity) == NO


def test_a_tracker_reading_zero_cannot_be_told_from_none() -> None:
    dump = _dump(mppt3_voltage=[0], mppt3_current=[0])
    entity = _entity("mppt3_voltage", Capability.MPPT3)
    assert _answer(_reading(dump), entity) == ZERO


def test_an_idle_battery_reading_zero_is_an_answer() -> None:
    """Zero is "cannot tell" only for a capability's own probe registers."""
    dump = _dump(battery_min_soc=[0])
    entity = _entity("battery_min_soc", Capability.BATTERY)
    granted = frozenset({Capability.BATTERY})

    assert _answer(_reading(dump, granted=granted), entity) == YES
    assert _answer(_reading(dump), entity) == NOT_FITTED


def test_what_a_dump_cannot_read_is_untested() -> None:
    """The masked serial and a padded frame are no evidence about the device."""
    serial = _dump(sungrow_inverter_serial=[None] * 10)
    padded = _dump(sungrow_version_3=[None] * 15)

    assert _answer(_reading(serial), _entity("sungrow_inverter_serial")) == UNTESTED
    assert _answer(_reading(padded), _entity("sungrow_version_3")) == UNTESTED
    assert _answer(_reading(_dump()), _entity("mppt3_voltage")) == UNTESTED


def test_a_cell_splits_only_on_evidence() -> None:
    def reading(model: str) -> Reading:
        return _reading(_dump(), model=model)

    agree = [(reading("SH10RT"), YES), (reading("SH8.0RT"), NOT_FITTED)]
    assert cell_of(agree, write=False) == "✓"
    assert cell_of(agree, write=True) == "✓ W"

    split = [(reading("SH10RT"), YES), (reading("SH8.0RT"), NO)]
    assert cell_of(split, write=False) == "**split**: ✓ SH10RT; ✗ SH8.0RT"

    assert cell_of([(reading("SH10RT"), UNTESTED)], write=False) == ""


def test_a_failed_read_is_refused_lost_or_cannot_tell_by_the_dump() -> None:
    """A dump from schema 31 says which of its None words got no answer.

    Before 31 it cannot, so such a ✗ is `UNSETTLED`: it shows as a ✗ and is
    never a firmware difference. A sentinel is an answer either way.
    """
    entity = _entity("meter_active_power")
    parts = frozenset({"meter"})
    failed = _dump(meter_active_power=[None, None])
    space, field = FIELDS["meter_active_power"]
    every = frozenset((space, field.address + i) for i in range(field.count))

    def answer(dump, lost) -> str:
        return _answer(replace(_reading(dump, parts=parts), lost=lost), entity)

    assert answer(failed, None) == UNSETTLED
    assert answer(failed, every) == LOST
    assert answer(failed, frozenset()) == NO
    sentinel = _dump(meter_active_power=[0xFFFF, 0x7FFF])
    assert answer(sentinel, None) == NO


def test_no_answer_disagrees_with_nothing_and_an_old_cross_is_unsettled() -> None:
    def reading(model: str) -> Reading:
        return _reading(_dump(), model=model)

    lost = [(reading("SH10RT"), YES), (reading("SH8.0RT"), LOST)]
    assert cell_of(lost, write=False) == "✓"
    assert cell_of([(reading("SH10RT"), LOST)], write=False) == "?"

    old = cell_of([(reading("SH10RT"), UNSETTLED)], write=False)
    assert old == "✗"
    assert not old.settled
    assert cell_of(
        [(reading("SH10RT"), NO), (reading("SH8"), UNSETTLED)], False
    ).settled

    columns = [
        Column("SAPPHIRE-H", "B001.V000.P020", False),
        Column("SAPPHIRE-H", "B001.V000.P023", False),
    ]
    matrix = [("", "an entity", [cell_of([(reading("SH10RT"), YES)], False), old])]
    assert _firmware_differences(columns, matrix)[0].endswith("nothing differs.")
    settled = cell_of([(reading("SH10RT"), NO)], write=False)
    matrix = [("", "an entity", [cell_of([(reading("SH10RT"), YES)], False), settled])]
    assert _firmware_differences(columns, matrix)[0].endswith("1 differ.")


def test_a_dongle_read_back_confirms_no_write() -> None:
    """Through a WiNet-S a read-back can be stale; only the effect is evidence."""
    document = {
        "capability_test": {
            "conditions": {},
            "readback": [{"field": "battery_min_soc", "verdict": "matched"}],
        }
    }
    assert written(document, dongle=False) == {"battery_min_soc"}
    assert written(document, dongle=True) == frozenset()


def test_a_confirmed_check_confirms_its_writes() -> None:
    """A behaviour holds through a dongle; a write path only over a cable.

    An upper bound that held is a write the inverter refused: no confirmation.
    """

    def watched_by(check: str, *, dongle: bool, **conditions: bool) -> frozenset[str]:
        effects = [{"check": check, "verdict": CONFIRMED}]
        block = {"conditions": conditions, "effects": effects}
        return watched({"capability_test": block}, dongle)

    assert "ems_mode_selection_raw" in watched_by("forced charge", dongle=True)
    assert "ems_heartbeat" in watched_by("EMS heartbeat", dongle=True)
    assert watched_by("backup mode write path", dongle=False) == {"backup_mode_raw"}
    assert not watched_by("backup mode write path", dongle=True)
    assert not watched_by(bound_check("battery_max_soc"), dongle=False)
    assert not watched_by("forced charge", dongle=False, simulated=True)


def test_a_dongles_refusal_of_a_check_could_not_tell() -> None:
    refused = {"check": "EMS mode options", "verdict": REFUSED}
    cable = _reading(_dump())
    assert effect_verdict(cable, refused) == REFUSED
    assert effect_verdict(replace(cable, dongle=True), refused) == INCONCLUSIVE
    assert tally([REFUSED]) == "refused 1"


def test_a_gated_control_is_a_reading_where_no_write_was_watched() -> None:
    """The heartbeat answers everywhere, and is a setting on three firmwares.

    The gate is ours, so it is never a difference between firmwares.
    """
    columns = _columns(all_readings()[0])
    matrix = _matrix(columns)
    [cells] = [
        cells
        for _topic, label, cells in matrix
        if label == "External EMS heartbeat *(number)*"
    ]
    shown = {
        (column.platform, column.firmware, column.dongle): shown_as(cell)
        for column, cell in zip(columns, cells, strict=True)
    }
    assert shown["SAPPHIRE-H", "B001.V000.P020", False] == "✓ W"
    assert shown["SAPPHIRE-H", "B001.V000.P023", False] == "✓ W"
    assert shown["SAPPHIRE-H", "B001.V000.P022", False] == "✓ W"
    assert shown["PEARL-H", "B000.V000.P071", True] == "read"
    assert not any(
        "heartbeat" in line for line in _firmware_differences(list(columns), matrix)
    )


def test_a_logger_has_a_column_of_its_own() -> None:
    """Two houses behind a Logger read as six splits on P067 beside a WiNet-S."""
    columns = _columns(all_readings()[0])
    links = [c.link for c in columns if c.firmware == "B000.V000.P067"]
    assert links == ["dongle", "Logger"]
    assert not [
        (label, column.heading)
        for _topic, label, cells in _matrix(columns)
        for column, cell in zip(columns, cells, strict=True)
        if column.platform == "PEARL-H" and cell.startswith("**split**")
    ]


def test_every_confirmed_firmware_has_a_column() -> None:
    """`SUNSTONE-H P066` was confirmed by runs whose documents carry no dump."""
    columns = _columns(all_readings()[0])
    seen = {f"{c.platform}_{c.firmware}" for c in columns}
    for capability, firmwares in capabilities.CONFIRMED_ON_FIRMWARE.items():
        assert firmwares <= seen, capability
    cells = {label: c for _topic, label, c in _matrix(columns)}
    p066 = list(columns).index(Column("SUNSTONE-H", "B000.V001.P066", False))
    assert cells["Cut PV generation *(switch)*"][p066] == WRITE_ONLY


def test_a_row_names_its_registers_as_sungrow_counts_them() -> None:
    assert _registers(_entity("ems_heartbeat")) == "13080 h"
    window = _entity("forced_charging_start_1_hour")
    window.minute_field = "forced_charging_start_1_minute"
    assert _registers(window) == "33210-33211 h"


def _pack(values: dict[str, object], silent: list[str] | None = None) -> PackReading:
    return PackReading(
        label="test",
        model="SBR096",
        platform="SBRBCU-S",
        firmware="22011.01.30",
        dongle=False,
        values=values,
        silent=silent_components({"components_that_did_not_answer": silent or []}),
    )


def test_a_pack_refusal_is_absent_and_a_lost_link_is_untested() -> None:
    """A dongle's unit 2 refuses the cell block with an exception: an answer.

    A connection lost, or an older diagnosis that recorded no exception type,
    says nothing about the register.
    """
    cell = SimpleNamespace(component="cells", field="max_cell_voltage")

    refused = _pack({}, ["sbr_battery_cells (IllegalDataAddressError)"])
    lost = _pack({}, ["sbr_battery_cells (ModbusConnectionError)"])
    busy = _pack({}, ["sbr_battery_cells (ServerDeviceBusyError)"])
    untyped = _pack({}, ["sbr_battery_cells"])

    assert pack_answer(refused, cell) == NO
    assert pack_answer(lost, cell) == UNTESTED
    assert pack_answer(busy, cell) == UNTESTED
    assert pack_answer(untyped, cell) == UNTESTED


def test_an_empty_module_slot_is_not_fitted() -> None:
    """A three-module pack reads 0 V in slot 4; its cell type names it empty."""
    values = {
        "max_cell_voltage_module_3": 3.30,
        "cell_type_module_3": 68,
        "max_cell_voltage_module_4": 0.0,
        "cell_type_module_4": 0,
    }

    def slot(n: int) -> object:
        return SimpleNamespace(
            component="modules", field=f"max_cell_voltage_module_{n}"
        )

    assert pack_answer(_pack(values), slot(3)) == YES
    assert pack_answer(_pack(values), slot(4)) == NOT_FITTED
    assert pack_answer(_pack(values), slot(5)) == UNTESTED


def test_the_diagnosis_column_follows_the_capability_tests_own_tables() -> None:
    """A writable entity is written, watched, or deliberately left out.

    The column reads `PROBES` and `EFFECT_FIELDS` themselves, so a control the
    procedure starts writing shows up here without anybody editing the page.
    """
    by_field = {
        getattr(description, "field", None): (domain, description)
        for _topic, domain, _name, description in _rows()
        if domain in WRITABLE
    }
    for field in coverage.WRITTEN:
        domain, description = by_field[field]
        assert WRITTEN in _coverage(domain, description).split(" + "), field
    for field, (domain, description) in by_field.items():
        levels = _coverage(domain, description).split(" + ")
        assert levels[0] == READ, field
        if field in coverage.WATCHED:
            assert WATCHED in levels, field
        assert field in coverage.WRITTEN | coverage.WATCHED | set(NOT_PROBED), field


def test_every_behavioural_check_named_is_one_the_procedure_runs() -> None:
    """`EFFECT_FIELDS` is keyed by `EffectResult.check`; a typo would hide a row."""
    folder = REPO / "src/sungrow_modbus/capability_test"
    source = "".join(
        path.read_text(encoding="utf-8")
        for path in (*sorted(folder.glob("effects*.py")), folder / "writepath.py")
    )
    # The bounds are named by `bound_check`, one per probed number.
    bounds = {bound_check(probe.field) for probe in bounded_probes()}
    # Named by their constants, as the ledger sorts older rows between them.
    constants = {
        coverage.EXPORT_PV: "check = EXPORT_PV",
        coverage.EXPORT_DISCHARGE: "check = EXPORT_DISCHARGE",
    }
    for check in coverage.EFFECT_FIELDS:
        if check in bounds:
            continue
        if check in constants:
            assert constants[check] in source, check
            continue
        assert f'"{check}"' in source, check


def test_a_padded_or_masked_field_is_not_read_by_the_dump() -> None:
    assert _coverage("sensor", _entity("sungrow_version_3")) == ""
    assert _coverage("sensor", _entity("sungrow_inverter_serial")) == ""
    assert _coverage("sensor", _entity("meter_active_power")) == READ
    assert (
        _coverage("sensor", _entity("site_import_power_limit")) == f"{READ} + {WATCHED}"
    )


def test_the_export_write_scale_is_taken_from_either_block() -> None:
    reading = _reading(_dump())
    asked = Reading(**{**vars(reading), "export_scale": {"write_units_per_count": 10}})
    carried = Reading(
        **{
            **vars(reading),
            "capability_test": {
                "conditions": {"export_write_scale": {"write_units_per_count": 1}}
            },
        }
    )
    unknown = Reading(
        **{**vars(reading), "export_scale": {"write_units_per_count": None}}
    )
    assert export_factor(asked) == 10
    assert export_factor(carried) == 1
    assert export_factor(unknown) is None
    assert agreed([(asked, TIMES_TEN), (carried, TIMES_TEN)]) == TIMES_TEN
    assert agreed([]) == ""


def test_a_behaviour_cell_counts_each_verdict() -> None:
    verdicts = [
        "the inverter did as it was told",
        "could not tell",
        "the inverter did as it was told",
    ]
    assert tally(verdicts) == "✓ 2, ? 1"
    assert tally([]) == ""


def _run(read_at: str, verdict: str) -> dict:
    """One kept run: a forced charge, one readback and a restart."""
    return {
        "read_at": read_at,
        "conditions": {"direct_connection": True},
        "effects": [{"check": "forced charge", "verdict": verdict}],
        "readback": [{"field": "battery_max_soc", "verdict": "matched"}],
        "restart": {
            "verdict": "the inverter did as it was told",
            "running_after": 200.0 if verdict == "could not tell" else 300.0,
        },
    }


def test_a_run_counts_once_however_many_diagnoses_carry_it() -> None:
    """Each diagnosis carries the runs kept before it, and folds its own.

    peter-sm's twenty-fifth reading raised three counts of P023 without a new
    check: its block repeated an earlier run. And a fold shows one row a check,
    so two runs in one document counted as one.
    """
    told, unsure = "the inverter did as it was told", "could not tell"
    first = _run("2026-11-01T10:00:00+00:00", told)
    second = _run("2026-11-02T10:00:00+00:00", unsure)
    # The same results at another time: auto repeat, and a run of its own.
    third = _run("2026-11-03T10:00:00+00:00", unsure)

    def reading(serial: str, *runs: dict) -> Reading:
        block = {"schema": 3, "effects": runs[0]["effects"], "runs": list(runs)}
        return replace(_reading({}), serial=serial, capability_test=block)

    members = [
        reading("anon-1", first, second),
        reading("anon-1", first, second, third),
        # Another inverter's run at the very same time.
        reading("anon-2", first),
    ]

    assert len(distinct_runs(members)) == 4
    page = measured_table({Column("SAPPHIRE-H", "B001.V000.P023", False): members})
    assert "| Behaviour: forced charge | ✓ 2, ? 2 |" in page
    assert "| Settings read back as written, over a cable | 4/4 |" in page
    assert "| Restart: running again after | 200\u2013300 s |" in page

    lost = _run("2026-11-04T10:00:00+00:00", told)
    lost["readback"] = [{"field": "battery_min_soc", "verdict": "the link dropped"}]
    columns = {Column("SAPPHIRE-H", "B001.V000.P023", False): [reading("anon-3", lost)]}
    page = measured_table(columns)
    assert "Readbacks over a cable that did not match:" not in page
    assert "| Settings read back as written, over a cable |  |" in page


def test_a_single_run_s_block_is_a_run_at_its_document_s_time() -> None:
    """A block from before the runs were kept has no list of them."""
    block = {"schema": 2, "effects": [{"check": "forced charge", "verdict": "x"}]}
    members = [
        replace(_reading({}), serial="anon-1", read_at=when, capability_test=block)
        for when in ("2026-10-01", "2026-10-02", "2026-10-02")
    ]
    assert len(distinct_runs(members)) == 2
    assert distinct_runs([_reading({})]) == []


def test_13074_writes_x10_on_b001_and_as_handed_on_the_older_firmware() -> None:
    """The measurement the page carries, against the published diagnoses.

    `.wiki/wiki/entities/register-13074.md`: x10 on B001 firmware, 1:1 on
    `SAPPHIRE-H_01011.95.03`.
    """
    readings, _skipped = all_readings()
    factors: dict[str, set[int]] = {}
    for column, members in _columns(readings).items():
        if column.platform != "SAPPHIRE-H":
            continue
        found = {f for r in members if (f := export_factor(r)) is not None}
        if found:
            factors.setdefault(column.firmware, set()).update(found)
    assert factors["01011.95.03"] == {1}
    for firmware in ("B001.V000.P020", "B001.V000.P022", "B001.V000.P023"):
        assert factors[firmware] == {10}, firmware


def test_a_firmware_string_with_bytes_after_its_nul_stays_printable() -> None:
    """A pack's BCU string can carry bytes after its NUL; a table cannot.

    Measured on three pack firmwares here and on `SUNSTONE-H` P065 and P067.
    Written through verbatim they made `doc/firmware_support.md` a file
    `grep` treats as binary, and rendered as `22011.04.0832` wherever the
    Markdown is shown.

    The suffix is kept, because it is part of the reading: two packs whose
    strings differ only there are two columns.
    """
    assert printable("22011.01.30\x0044") == "22011.01.30+44"
    assert printable("22011.01.30") == "22011.01.30"
    assert printable("22011.01.30\x0044") != printable("22011.01.30")


def test_the_generated_pages_are_text() -> None:
    """No NUL reaches a page somebody greps, or GitHub renders.

    Asserted on the committed files rather than on the builders: the point is
    the artefact, and a NUL round-trips through `--check` unnoticed, which is
    how this one survived.
    """
    for name in (
        "doc/firmware_support.md",
        "doc/compatibility.md",
        "doc/entity_names.md",
        "device-diagnosis/devices-wanted.md",
    ):
        page = REPO / name
        assert "\x00" not in page.read_text(encoding="utf-8"), name


def test_a_column_names_the_builds_behind_one_firmware() -> None:
    """P023 is the name of two builds: an update kept it (peter-sm, 95.15)."""
    readings, _skipped = all_readings()
    columns = _columns(readings)
    lines = _column_key(columns, "", {}, [], "", builds=True)

    line = next(row for row in lines if "| B001.V000.P023 |" in row and "direct" in row)

    assert "| 01011.95.14, 01011.95.15 |" in line
