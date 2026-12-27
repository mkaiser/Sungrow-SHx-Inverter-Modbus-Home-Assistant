"""Which registers the library will write, and how 13074 is written.

The write table, `scripts/generate/tables/writes.py`, is the one place
writability is declared; these tests hold the register map to it, keep the
danger-mode registers out of it, and pin 13074's asymmetric write scale on the
raw word, where a wrong one shows.
"""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "generate" / "tables")
)

from writes import WRITABLE_FIELDS

from sungrow_modbus.hybrid_inverter import export_scale
from sungrow_modbus.hybrid_inverter.registers import InverterFastHolding


def test_only_declared_fields_are_writable() -> None:
    """The safety property: the library refuses everything else.

    A register the integration cannot write is a register it cannot write by
    accident, so the set of writable fields in the register map must be
    exactly this table -- no more.
    """
    from sungrow_modbus import COMPONENTS

    writable = {
        name
        for component in COMPONENTS.values()
        for name, field in component.declared_fields.items()
        if getattr(field, "writable", False)
    }
    assert writable == set(WRITABLE_FIELDS)


def test_the_dangerous_registers_are_not_writable_yet() -> None:
    """Named individually, so adding one is a deliberate act.

    These are what the YAML package guards behind its danger-mode toggle. The
    list shrinks one deliberate commit at a time: when this test fails because
    a field was made writable, that is the question being asked -- did you
    mean to?
    """
    for field in (
        # Power limiting, distinct from feed-in limiting -- and its
        # shutdown-at-zero behaviour.
        "active_power_limitation_raw",
        "active_power_limitation_ratio_raw",
        "apl_shutdown_at_zero_raw",
        # SHT-only, and the reference hardware answers 0xFFFF.
        "pv_power_limitation_raw",
        # The most dangerous register in the map. Reading it gives the running
        # state; writing 0xCF or 0xCE to it boots or shuts down the inverter,
        # which is what the YAML's start/stop buttons do. Nothing should be
        # able to write this by accident, and a `button` is the only shape
        # that cannot be nudged by a slider or a stale automation.
        "running_state_raw",
    ):
        assert field not in WRITABLE_FIELDS


def test_the_export_limit_field_reads_watts_and_carries_no_write_scale() -> None:
    """Register 13074 is the one place the two directions can disagree.

    It reads in watts everywhere -- 10000 back against a 10000 W maximum from
    register 5623. Writing differs by firmware: SH-RT B001 multiplies the word
    it is handed by ten before storing it, other firmware stores it as handed.
    So no scale belongs on the field, where it would be right at some houses
    and a decade off at the others: the writers send the raw word at the
    factor `export_scale` measured on the device, and the assertion is about
    that **raw word**, the only place the difference shows.
    """
    field = InverterFastHolding.__dict__["export_power_limit"]

    # The field itself: watts in, the same word out, and back.
    assert field.encode(900) == [900]
    assert field.decode([900]) == 900
    assert field.decode([10000]) == 10000

    # What goes on the wire for a value a user types, by measured factor.
    assert export_scale.word_for(900, 10) == 90
    assert export_scale.word_for(10000, 10) == 1000
    assert export_scale.word_for(1255, 10) == 126  # rounded, not truncated
    assert export_scale.word_for(900, 1) == 900
    assert export_scale.word_for(0, 10) == 0

    # Stated as the round trip through a firmware that multiplies.
    for watts in (100, 900, 3400, 10000):
        assert field.decode([export_scale.word_for(watts, 10) * 10]) == watts
