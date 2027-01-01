"""The record of what the YAML package produces, and its invariants.

`scripts/generate/tables/legacy_entities.py` holds the entity ids, units and
state classes existing users have, which a migration must keep. These tests
fail if any of those properties stop holding, and if a hand-written
description that claims a legacy id drifts from its row.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import sys
from typing import Any

import pytest

from custom_components.sungrow_modbus.derived_descriptions import (
    DERIVED_BINARY_SENSORS,
    DERIVED_SENSORS,
)
from custom_components.sungrow_modbus.entity import SungrowEntityDescription
from custom_components.sungrow_modbus.migration import DESCRIPTIONS, legacy_entity_id
from custom_components.sungrow_modbus.number_descriptions import NUMBER_DESCRIPTIONS
from custom_components.sungrow_modbus.select_descriptions import SELECT_DESCRIPTIONS
from custom_components.sungrow_modbus.switch_descriptions import SWITCH_DESCRIPTIONS

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "generate" / "tables")
)

from legacy_entities import ENTITIES

#: The layers that are the YAML package itself, as opposed to what the
#: specification and the diagnoses added.
YAML_LAYERS = frozenset({"modbus", "template", "filter"})

#: Entities whose ids appear in dashboards, the Energy dashboard and years of
#: history. If one of these moves, somebody's data is about to be orphaned.
CANARIES = {
    "sensor.total_dc_power": ("W", "measurement"),
    "sensor.daily_pv_generation": ("kWh", "total_increasing"),
    "sensor.total_pv_generation": ("kWh", "total"),
    "sensor.battery_level": ("%", "measurement"),
}


def test_no_two_entities_want_the_same_entity_id() -> None:
    # A collision means Home Assistant appended `_2` to whichever registered
    # second, so the id recorded here is wrong for one of them — and adopting
    # it would attach a replacement to another entity's history.
    counts = Counter(entity["entity_id"] for entity in ENTITIES)
    assert [entity_id for entity_id, n in counts.items() if n > 1] == []


def test_every_yaml_entity_has_a_unique_id() -> None:
    # Without one there is no registry entry, and nothing to migrate through.
    assert [
        entity["entity_id"]
        for entity in ENTITIES
        if entity["layer"] in YAML_LAYERS and not entity.get("unique_id")
    ] == []


@pytest.mark.parametrize(("entity_id", "expected"), sorted(CANARIES.items()))
def test_canary_entities_keep_their_id_unit_and_state_class(
    entity_id: str, expected: tuple[str, str]
) -> None:
    unit, state_class = expected
    matches = [e for e in ENTITIES if e["entity_id"] == entity_id]
    assert matches, f"{entity_id} is no longer produced by the YAML package"
    entry = matches[0]
    assert entry["unit_of_measurement"] == unit
    assert entry["state_class"] == state_class


# -- the hand-written descriptions hold to their rows -----------------------

#: The descriptions `scripts/generate/descriptions.py` writes from the rows
#: themselves, which `make gen-check` holds; everything else the migration
#: claims is written by hand (`sensor_descriptions.py`,
#: `history_descriptions.py`) and held to its row only here.
GENERATED = frozenset(
    id(d)
    for d in (
        *DERIVED_SENSORS,
        *DERIVED_BINARY_SENSORS,
        *NUMBER_DESCRIPTIONS,
        *SWITCH_DESCRIPTIONS,
        *SELECT_DESCRIPTIONS,
    )
)
HAND_WRITTEN = tuple(
    (platform, d)
    for platform, d in DESCRIPTIONS
    if d.legacy_unique_id and id(d) not in GENERATED
)
ROWS = {(e["domain"], e["unique_id"]): e for e in ENTITIES if e.get("unique_id")}


def _value(value: Any) -> str | None:
    """Return an enum member as its string, so a row and a description compare."""
    return None if value is None else str(value)


def test_the_hand_written_claims_are_found() -> None:
    # A parametrised test over nothing passes: an empty selection must fail.
    assert len(HAND_WRITTEN) > 100


@pytest.mark.parametrize(
    ("platform", "description"),
    HAND_WRITTEN,
    ids=[f"{platform}.{d.key}" for platform, d in HAND_WRITTEN],
)
def test_a_hand_written_description_matches_its_legacy_row(
    platform: str, description: SungrowEntityDescription
) -> None:
    """Name, id, unit, device class, state class and platform are the row's.

    The row is what the YAML package produced; a unit or state class that
    differs detaches the long-term statistics the id carries, and nothing else
    fails (`AGENTS.md`, *Hard constraints*). Fix the description, never the row.
    """
    row = ROWS.get((platform, description.legacy_unique_id))
    assert row is not None, (
        f"{platform}.{description.key} claims legacy unique id "
        f"{description.legacy_unique_id!r}, which no {platform} row has"
    )
    fields = {
        "legacy_name": (description.legacy_name, row["name"]),
        # What the migration claims: the name slugified as Home Assistant does.
        "entity id": (legacy_entity_id(platform, description), row["entity_id"]),
        "native_unit_of_measurement": (
            getattr(description, "native_unit_of_measurement", None),
            row.get("unit_of_measurement"),
        ),
        "device_class": (description.device_class, row.get("device_class")),
        "state_class": (
            getattr(description, "state_class", None),
            row.get("state_class"),
        ),
        "legacy_platform": (description.legacy_platform, row["layer"]),
    }
    mismatches = [
        f"{platform}.{description.key}: {field} is {_value(ours)!r}, "
        f"the legacy row {row['entity_id']} has {_value(theirs)!r}"
        for field, (ours, theirs) in fields.items()
        if _value(ours) != _value(theirs)
    ]
    assert not mismatches, "\n".join(mismatches)
