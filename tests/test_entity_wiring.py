"""Derived entities are written by the fastest tier they read.

A derived value is computed on read, so its number is never stale. What a
coordinator decides is when Home Assistant is *told* the number changed —
and attaching one to a slow tier would leave it visibly trailing the raw
sensors behind it, which is the one thing the template sensors it replaces
never did.
"""

from __future__ import annotations

from pathlib import Path
import sys

from custom_components.sungrow_modbus.coordinator import (
    COMPONENT_TIERS,
    FIELD_COMPONENTS,
    SungrowRuntimeData,
)
from custom_components.sungrow_modbus.derived_descriptions import (
    DERIVED_BINARY_SENSORS,
    DERIVED_SENSORS,
)
from custom_components.sungrow_modbus.sensor_descriptions import SENSOR_DESCRIPTIONS
from sungrow_modbus import DEFAULT_INTERVALS, Capability

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "generate" / "tables")
)

from legacy_entities import ENTITIES

ALL_DERIVED = (*DERIVED_SENSORS, *DERIVED_BINARY_SENSORS)
ALL = (*SENSOR_DESCRIPTIONS, *ALL_DERIVED)


def test_every_derived_value_declares_what_it_reads() -> None:
    # Without this a derived entity has no coordinator and no availability.
    missing = [d.key for d in ALL_DERIVED if not d.depends_on]
    assert not missing, missing


def test_every_dependency_is_a_real_register() -> None:
    unknown = {
        f for d in ALL_DERIVED for f in d.depends_on if f not in FIELD_COMPONENTS
    }
    assert not unknown, f"derived values reading registers that do not exist: {unknown}"


def test_a_derived_value_is_never_slower_than_its_inputs() -> None:
    # The rule: the entity follows the quickest thing it reads. Asked of what
    # the platform asks (`entity.py`), so it is the tier really picked.
    runtime = SungrowRuntimeData({}, intervals=dict(DEFAULT_INTERVALS))
    for description in ALL_DERIVED:
        intervals = {
            DEFAULT_INTERVALS[COMPONENT_TIERS[FIELD_COMPONENTS[field]]]
            for field in description.depends_on
        }
        chosen = runtime.fastest_component(description.depends_on)
        assert runtime.interval_of(chosen) == min(intervals), description.key


def test_the_derived_layer_covers_the_yaml_template_sensors() -> None:
    """Every YAML entity computed rather than read has a replacement.

    Derived from the legacy entities rather than counted, because a count says
    nothing about *which* one went missing -- and because the number moved
    twice: once when the seven delayed twins were ported, once when the
    filtered sensor was.

    The controls are excluded: the YAML's `template number`, `switch` and
    `button` entities are its workaround for having no write-then-read, and
    they became real writable platforms and two admin actions instead.
    """
    expected = {
        entity["entity_id"]
        for entity in ENTITIES
        if entity["layer"] in {"template", "filter"}
        and entity["domain"] in {"sensor", "binary_sensor"}
    }
    ported = {f"sensor.{d.key}" for d in DERIVED_SENSORS} | {
        f"binary_sensor.{d.key}" for d in DERIVED_BINARY_SENSORS
    }

    assert not expected - ported, "computed YAML entities with no replacement"

    # And nothing invented *except* what a dropped entity points at. The rule
    # was "an entity here that the YAML never had is a new entity_id nobody
    # asked for", and it is still the rule -- but two entities were asked
    # for: the binary sensors that decode Sungrow's 0xAA/0x55 mode registers,
    # each of which is the stated replacement of a raw sensor modern mode no
    # longer creates. So an addition has to be declared in both places to
    # pass, which is stricter than the blanket "nothing new".
    from pathlib import Path as _Path
    import sys

    scripts = _Path(__file__).resolve().parent.parent / "scripts" / "generate"
    sys.path.insert(0, str(scripts))
    sys.path.insert(0, str(scripts / "tables"))
    from descriptions import (
        BALANCED,
        BALANCED_ENERGY,
        DISCHARGE_SCHEDULE,
        FORCED_CHARGING_FLAGS,
        FORCED_CHARGING_SCHEDULE,
        HISTORY,
        INTEGRATED,
        MODE_FLAGS,
        PROBLEMS,
    )
    from naming import LEGACY_ONLY

    declared = {f"binary_sensor.{key}" for key in MODE_FLAGS}
    # Read from the specification's fault words, which the YAML never read,
    # so they replace nothing and need no replacement declared.
    problems = {f"binary_sensor.{key}" for key in PROBLEMS}
    # Registers the YAML never read either (#785), declared in their own table.
    schedule = {
        f"{'binary_sensor' if key.endswith('_discharge') else 'sensor'}.{key}"
        for key in DISCHARGE_SCHEDULE
    } | {
        f"{'binary_sensor' if key in FORCED_CHARGING_FLAGS else 'sensor'}.{key}"
        for key in FORCED_CHARGING_SCHEDULE
    }
    # The energy history: the YAML's per-month ids are deliberately not
    # adopted, so these replace nothing either.
    history = {f"sensor.{key}" for key in HISTORY}
    # The trackers' energy: no register counts it, so the YAML had none.
    integrated = {f"sensor.{key}" for key in INTEGRATED}
    # Powers by energy balance: #626 tried one as a template, never shipped.
    balanced = {f"sensor.{key}" for key in (*BALANCED, *BALANCED_ENERGY)}
    assert not (
        ported
        - expected
        - declared
        - problems
        - schedule
        - history
        - integrated
        - balanced
    ), "derived entities with no YAML counterpart and no declaration"
    for entity_id in declared:
        assert entity_id in set(LEGACY_ONLY.values()), (
            f"{entity_id} is a new entity that nothing names as its "
            "replacement, so nobody asked for it"
        )


def test_legacy_only_is_exactly_the_table() -> None:
    """A description is `legacy_only` if and only if `naming.LEGACY_ONLY` names it.

    The table is what `doc/entity_names.md` shows as dropped, with where the
    reading went; the flag is what decides creation. Set by hand in
    `sensor_descriptions.py` and by the generator for derived ones, so
    nothing else keeps the two together.
    """
    from naming import LEGACY_ONLY

    flagged = {
        f"{'binary_sensor' if d in DERIVED_BINARY_SENSORS else 'sensor'}.{d.key}"
        for d in ALL
        if d.legacy_only
    }
    assert flagged == set(LEGACY_ONLY)


def test_no_entity_key_is_claimed_twice() -> None:
    keys = [d.key for d in (*SENSOR_DESCRIPTIONS, *DERIVED_SENSORS)]
    duplicates = {k for k in keys if keys.count(k) > 1}
    assert not duplicates, f"two sensors would claim one entity_id: {duplicates}"


def test_every_derived_sensor_reads_from_the_derived_component() -> None:
    assert {d.component for d in ALL_DERIVED} == {"derived"}


def test_optional_hardware_is_gated_by_capability() -> None:
    # A two-tracker inverter must not be given MPPT3 and MPPT4 entities, and a
    # single-phase one must not be given phase B and C. Creating them and
    # leaving them unavailable is what doc/cleanup_entities.md exists to undo.
    gated = {d.key: d.requires for d in ALL if d.requires is not None}
    for key in ("mppt3_voltage", "mppt3_current", "mppt4_voltage", "mppt3_power"):
        assert key in gated, f"{key} would be created on hardware without it"
    for key in ("phase_b_voltage", "phase_c_voltage", "phase_b_power"):
        assert key in gated, f"{key} would be created on a single-phase inverter"
    # A cluster slave answers 0 or 0xFFFF for its whole battery block; a pack
    # fitted later grows the capability and the entry reloads with them.
    for key in ("battery_level", "battery_power", "battery_charging_power"):
        assert gated.get(key) == Capability.BATTERY, f"{key} on an inverter without one"


def test_a_flag_is_gated_like_the_register_it_decodes() -> None:
    # The raw code is not created where the model lacks the function, and a
    # flag decoded from it would stay unknown there for good.
    needs = {d.field: d.requires for d in SENSOR_DESCRIPTIONS if d.requires}
    ungated = {
        d.key: needs[d.depends_on[0]]
        for d in DERIVED_BINARY_SENSORS
        if len(d.depends_on) == 1
        and d.depends_on[0] in needs
        and d.requires != needs[d.depends_on[0]]
    }
    assert not ungated, ungated


def test_nothing_universal_is_gated() -> None:
    # The opposite mistake: gating something every inverter has would hide it.
    always = {"total_dc_power", "mppt1_voltage", "phase_a_voltage", "load_power"}
    for description in ALL:
        if description.key in always:
            assert description.requires is None, description.key
