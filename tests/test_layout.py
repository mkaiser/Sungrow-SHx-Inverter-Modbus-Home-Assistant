"""`layout.py` is the record; `registers.py` is where the isolation happens.

Nothing else holds the two together. A field pooled back into its tier, or a
count reverted, fails the read on hardware again, with no test failing.
"""

from __future__ import annotations

from sungrow_modbus.hybrid_inverter.layout import COUNTS, ISOLATE
from sungrow_modbus.hybrid_inverter.registers import COMPONENTS


def _fields(component: str) -> set[str]:
    return set(COMPONENTS[component].declared_fields)


def test_every_isolated_field_is_in_the_component_named() -> None:
    misplaced = {
        field: component
        for field, component in ISOLATE.items()
        if field not in _fields(component)
    }
    assert not misplaced, misplaced


def test_an_isolated_component_holds_nothing_else() -> None:
    """A neighbour pooled in would fail with the isolated field again."""
    shared = {
        component: _fields(component) - set(ISOLATE)
        for component in set(ISOLATE.values())
    }
    assert not any(shared.values()), shared


def test_every_corrected_count_is_the_fields_own() -> None:
    declared = {
        field: obj.count
        for component in COMPONENTS.values()
        for field, obj in component.declared_fields.items()
        if field in COUNTS
    }
    assert declared == COUNTS
