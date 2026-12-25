#!/usr/bin/env python3
"""Generate the integration's entity descriptions and their names.

Nine artefacts, one command each, all from tables rather than typed by hand:

* `derived` -- the computed values in `sungrow_modbus.hybrid_inverter.derived`, as the
  entities that replace the YAML package's `template:` sensors;
* `numbers`, `switches`, `selects`, `times`, `buttons` -- one entity per row
  of the write table in [tables/writes.py](tables/writes.py), because a bound
  typed twice is a bound that will disagree with itself eventually, and the
  number that decides how far a battery discharges is not one to get wrong;
* `strings` -- every entity's name, to the convention in
  [tables/naming.py](tables/naming.py), into `strings.json` and its English
  copy under `translations/`;
* `german` -- `translations/de.json`, every text of `strings.json` in the
  decided German of [tables/naming.py](tables/naming.py);
* `shipped` -- `shipped_names.py`, every English name an entity with a YAML id
  has had. It reads its own output and only ever adds, so a renamed entity
  keeps its earlier name there.

`strings` reads the descriptions the six before it write, and `german` and
`shipped` read `strings`, so `all` runs them last.

    python scripts/generate/descriptions.py                  # write all nine
    python scripts/generate/descriptions.py --check          # fail if any is stale
    python scripts/generate/descriptions.py numbers --check  # just one
"""

from __future__ import annotations

import argparse
import ast
from collections.abc import Callable
import json
from pathlib import Path
import subprocess
import sys
from typing import Any, NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent / "tables"))
# `strings` imports the integration's descriptions to name them.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from legacy_entities import ENTITIES
from naming import (
    CONNECTION_LABELS,
    DIAGNOSIS_MODE_LABELS,
    DIAGNOSTIC,
    GERMAN,
    GERMAN_TEXTS,
    LEGACY_ONLY,
    modern_name,
)
from writes import BUTTONS, NUMBERS, SELECTS, SWITCHES, TIMES, WINDOW_ENDS

from sungrow_modbus.hybrid_inverter.faults import FAULT_WORDS
from sungrow_modbus.hybrid_inverter.registers import (
    COMPONENTS,
    HISTORY_FIRST_YEAR,
    HISTORY_YEARS,
)

REPO = Path(__file__).resolve().parents[2]
COMPONENT = REPO / "custom_components" / "sungrow_modbus"
SHIPPED = COMPONENT / "shipped_names.py"

# --------------------------------------------------------------------------
# Shared: the legacy entities, and how a register row names its component


def _entities() -> list[dict[str, Any]]:
    """Return every entity the YAML package defines, from the legacy table."""
    return list(ENTITIES)


def _by_unique_id(domain: str) -> dict[str, dict]:
    """Return the YAML's entities of one domain, by unique_id."""
    return {
        e["unique_id"]: e
        for e in _entities()
        if e["domain"] == domain and e.get("unique_id")
    }


def _component_declaring(field: str) -> str:
    """Return the component that declares a field, from the register map itself.

    For a register the YAML never read, which has no scan interval to derive a
    component name from: it sits in a component of its own, named for it.
    """
    for attribute, component in COMPONENTS.items():
        if field in component.declared_fields:
            return attribute
    raise KeyError(field)


def _formatted(text: str, filename: str) -> str:
    """Return the text as ruff would format it."""
    for command in (
        # Import order first, then formatting: the fixer can leave lines the
        # formatter would rewrap.
        [
            "ruff",
            "check",
            "--fix",
            "--select",
            "I",
            "--stdin-filename",
            filename,
            "-",
        ],
        ["ruff", "format", "--stdin-filename", filename, "-"],
    ):
        result = subprocess.run(
            command, input=text, capture_output=True, text=True, check=False
        )
        if result.returncode not in (0, 1):
            raise SystemExit(f"{command[1]} failed:\n{result.stderr}")
        text = result.stdout
    return text


def _opening(
    description: str, key: str, field: str, component: str = "derived"
) -> list[str]:
    """Emit the lines every description starts with: what it is and what it reads."""
    return [
        f"    {description}(",
        f'        key="{key}",',
        f'        component="{component}",',
        f'        field="{field}",',
        f'        translation_key="{key}",',
    ]


# --------------------------------------------------------------------------
# derived: the computed values
#
# The arithmetic lives in `sungrow_modbus.hybrid_inverter.derived`; this says which Home
# Assistant entity each computed value becomes, carrying the same unit, state
# class and legacy name as the `template:` sensor it replaces.
#
# The one thing that cannot be read out of the legacy entities is which registers a
# derived value depends on, because the YAML expresses that as a Jinja
# template over other entities. It is declared below, and it earns its keep
# twice: it decides which coordinator writes the entity -- the fastest tier it
# reads, so a derived value never lags the raw sensors behind it -- and it
# decides availability, since a value is unavailable when any component it
# reads is.

_DAILY = (
    "daily_pv_generation",
    "daily_exported_energy",
    "daily_imported_energy",
    "daily_battery_charge",
    "daily_battery_discharge",
)
_TOTAL = tuple(f.replace("daily_", "total_") for f in _DAILY)
_SOC = ("battery_min_soc", "battery_max_soc")
_CAPACITY = ("battery_capacity_high_precision",)

#: Derived value to (the YAML entity it replaces, the registers it reads).
DERIVED: dict[str, tuple[str, tuple[str, ...]]] = {
    "mppt1_power": ("mppt1_power", ("mppt1_voltage", "mppt1_current")),
    "mppt2_power": ("mppt2_power", ("mppt2_voltage", "mppt2_current")),
    "mppt3_power": ("mppt3_power", ("mppt3_voltage", "mppt3_current")),
    "mppt4_power": ("mppt4_power", ("mppt4_voltage", "mppt4_current")),
    "phase_a_power": ("phase_a_power", ("phase_a_voltage", "phase_a_current")),
    "phase_b_power": ("phase_b_power", ("phase_b_voltage", "phase_b_current")),
    "phase_c_power": ("phase_c_power", ("phase_c_voltage", "phase_c_current")),
    "inverter_state": ("sungrow_inverter_state", ("running_state_raw",)),
    "sungrow_device_type": ("sungrow_device_type", ("sungrow_device_type_code",)),
    "battery_charging_power_signed": (
        "battery_charging_power_signed",
        ("battery_power",),
    ),
    "battery_charging_power": ("battery_charging_power", ("battery_power",)),
    "battery_discharging_power_signed": (
        "battery_discharging_power_signed",
        ("battery_power",),
    ),
    "battery_discharging_power": ("battery_discharging_power", ("battery_power",)),
    "export_power": ("export_power", ("export_power_raw",)),
    "import_power": ("import_power", ("export_power_raw",)),
    "battery_level_nominal": ("battery_level_nominal", (*_SOC, "battery_level")),
    "battery_charge_nominal": (
        "battery_charge_nominal",
        (*_SOC, "battery_level", *_CAPACITY),
    ),
    "battery_charge": ("battery_charge", (*_SOC, "battery_level", *_CAPACITY)),
    "battery_charge_health_rated": (
        "battery_charge_health_rated",
        (*_SOC, "battery_level", *_CAPACITY, "battery_state_of_health"),
    ),
    "daily_consumed_energy": ("daily_consumed_energy", _DAILY),
    "total_consumed_energy": ("total_consumed_energy", _TOTAL),
}

#: The seven bits of the power flow status register.
FLAGS: dict[str, str] = {
    "pv_generating": "pv_generating",
    "battery_charging": "battery_charging",
    "battery_discharging": "battery_discharging",
    "positive_load_power": "positive_load_power",
    "exporting_power": "exporting_power",
    "importing_power": "importing_power",
    "negative_load_power": "negative_load_power",
}

#: Mode registers that read as a flag, and the register each decodes.
#:
#: Not power-flow bits and not `(delay)` twins: these are whole registers
#: holding Sungrow's `0xAA`/`0x55` pair, which the YAML package exposed as the
#: number itself -- `sensor.active_power_limitation_raw` reading 170 or 85 and
#: leaving the reader to know which is which.
#:
#: `apl_shutdown_at_zero` is outside Sungrow's datasheet: its pair is the
#: convention issue #554 found iSolarCloud writing, and the diagnoses read both
#: codes on it. It is decoded, never written.
MODE_FLAGS: dict[str, tuple[str, str]] = {
    # key: (the boolean on `Derived`, the register it decodes)
    "active_power_limitation_enabled": (
        "active_power_limitation_enabled",
        "active_power_limitation_raw",
    ),
    "pv_power_limitation_enabled": (
        "pv_power_limitation_enabled",
        "pv_power_limitation_raw",
    ),
    # Outside the specification, but both codes were observed by their effect
    # (#738), which is the bar the comment above sets.
    "pv_generation_cut": ("pv_generation_cut", "pv_generation_cut_raw"),
    "apl_shutdown_at_zero": ("apl_shutdown_at_zero", "apl_shutdown_at_zero_raw"),
}

#: Whether the inverter reports a problem, from Appendix 4's words.
#:
#: The two entities an owner automates on; the fifteen word sensors beside
#: them say what the problem is. Problem binary sensors rather than
#: diagnostic ones, because a fault is the one thing on this device page that
#: somebody should notice without looking for it.
PROBLEMS: dict[str, str] = {
    # key: the boolean on `Derived`
    "fault_reported": "fault_reported",
    "alarm_reported": "alarm_reported",
}

#: The discharge schedules (#785), read for every inverter that answers them:
#: registers outside Sungrow's document that two houses answer with the same
#: layout. Their controls are the write table's, gated by
#: `DISCHARGE_SCHEDULE_CONTROL`. Each window is one text sensor, `HH:MM-HH:MM`,
#: because its end can be 24:00, which a `time` entity cannot show; the
#: weekend enable is one flag. The YAML never read them, so they replace
#: nothing and need no replacement declared.
DISCHARGE_SCHEDULE: dict[str, tuple[str, ...]] = {
    # key: the registers it reads, which is also its value on `Derived`
    **{
        f"{day}_discharge_window_{n}": tuple(
            f"{day}_discharge_{part}_{n}_{unit}"
            for part in ("start", "end")
            for unit in ("hour", "minute")
        )
        for day in ("weekday", "weekend")
        for n in (1, 2)
    },
    "weekend_discharge": ("weekend_discharge_raw",),
}

#: The forced-charging schedule (33208-33219), read only, for every inverter
#: that answers it: its controls are gated by `FORCED_CHARGING_CONTROL`, which
#: the SH-T and SH-RS never get because they refuse the writes, while the app
#: sets the same registers there (#786). Each window is one text sensor,
#: `HH:MM-HH:MM`, beside its target state of charge; the enable and the days
#: are flags.
FORCED_CHARGING_SCHEDULE: dict[str, tuple[str, ...]] = {
    # key: the registers it reads, which is also its value on `Derived`
    "forced_charging_enabled": ("forced_charging_raw",),
    "forced_charging_every_day": ("forced_charging_days_raw",),
    **{
        f"forced_charging_window_{n}": tuple(
            f"forced_charging_{part}_{n}_{unit}"
            for part in ("start", "end")
            for unit in ("hour", "minute")
        )
        for n in (1, 2)
    },
    **{
        f"forced_charging_window_{n}_target": (f"forced_charging_target_soc_{n}",)
        for n in (1, 2)
    },
}

#: The two of them that are flags, binary sensors rather than sensors.
FORCED_CHARGING_FLAGS = ("forced_charging_enabled", "forced_charging_every_day")

#: The inverter's own energy history (6227-6637), read over the cable only.
#: Per quantity, this month and this year by the inverter's clock, energy
#: totals that reset at the period's start (`total_increasing`), with the
#: months or years behind them in a `history` attribute. The YAML's
#: per-month ids are not adopted: a month's register is overwritten every
#: year, and this month's sensor keeps every month in long-term statistics.
HISTORY: dict[str, tuple[str, ...]] = {
    f"{quantity}_this_{period}": (
        "system_clock_year",
        "system_clock_month",
        *(f"{quantity}_month_{month:02d}" for month in range(1, 13)),
        *(f"{quantity}_year_{HISTORY_FIRST_YEAR + i}" for i in range(HISTORY_YEARS)),
    )
    for quantity in ("pv_generation", "direct_consumption", "export_from_pv")
    for period in ("month", "year")
}

#: Energy per MPP tracker, which no register counts: the derived power it
#: integrates, by key. New entities with no YAML predecessor.
INTEGRATED: dict[str, str] = {
    f"mppt{number}_energy": f"mppt{number}_power" for number in range(1, 5)
}

#: Power by energy balance, shown only as a time-weighted mean: key to (the
#: value on `Derived`, the registers it reads, the window in seconds). Its
#: inputs are read in different blocks at different moments, so a single
#: reading mixes moments and swings. Fifteen minutes, the maintainer's call
#: (2026-11-21): at the maintainer's SH10RT a single one-minute mean ran from
#: -178 to 601 W by day while hourly medians held at 143-365 W.
#: New, with no YAML predecessor: #626 tried it as a template and never
#: shipped it, so it claims no legacy id.
BALANCED: dict[str, tuple[str, tuple[str, ...], float]] = {
    "inverter_self_consumption": (
        "inverter_self_consumption",
        # Not 5214 (`battery_power`): where it is refused the battery term
        # comes from 13022 and 13001, and the sensor must still exist there.
        (
            "total_dc_power",
            "total_active_power",
            "battery_power_unsigned",
            "power_flow_status",
        ),
        900,
    ),
}

#: The energy each balanced power adds up to: key to the `BALANCED` key it
#: integrates. Signed (`EnergyIntegral`, `signed`), since the single
#: readings swing either side of the true value and clamping them would
#: bias the total upwards; `total_increasing` all the same, because what is
#: reported is the signed sum's highest value. The integral reads the raw
#: balance at every poll, not the mean, which would only lag it.
BALANCED_ENERGY: dict[str, str] = {
    "inverter_self_consumption_energy": "inverter_self_consumption",
}

#: Seconds a power-flow bit must hold before its `(delay)` twin reports it.
#: One value for all seven, which is what the YAML uses.
DELAY_ON = 60

#: The one `filter` entity: `key` to the derived sensor it smooths and the
#: window in seconds. The YAML asks for `time_simple_moving_average` over five
#: minutes at precision 2.
#:
#: Its unit, device class and state class come from the **source**, because
#: that is where Home Assistant's own filter sensor gets them -- it copies
#: them off the source state at runtime, so the legacy entities have none recorded
#: for it. Copying the wrong ones freezes long-term statistics flat while raw
#: history keeps filling, which is the failure mode this project watches for.
SMOOTHED: dict[str, tuple[str, float]] = {
    "daily_consumed_energy_filtered": ("daily_consumed_energy", 300),
}

DERIVED_HEADER = '''"""Entity descriptions for the derived values, generated.

Do not edit by hand: `scripts/generate/descriptions.py derived` writes this
file, and CI checks it. The arithmetic itself lives in
`sungrow_modbus.hybrid_inverter.derived`.

Each entry names the registers its value reads, which decides both the
coordinator that writes it — the fastest tier among them, so a derived value
never lags the sensors it is computed from — and when it is unavailable.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import EntityCategory

from sungrow_modbus import Capability

from .entity import SungrowBinarySensorDescription, SungrowSensorDescription

DERIVED_SENSORS: tuple[SungrowSensorDescription, ...] = (
'''


def _legacy() -> dict[str, dict]:
    """Return the YAML entities `derived` replaces, keyed by object id.

    Both the `template` layer and the one `filter` entity, which is a moving
    average of a template sensor and so is derived twice over.
    """
    return {
        e["entity_id"].split(".", 1)[1]: e
        for e in _entities()
        if e["layer"] in {"template", "filter"}
    }


#: Fields that only exist on some hardware. An entity is not created when its
#: capability is absent, rather than created and left permanently unavailable.
CAPABILITY_BY_PREFIX: tuple[tuple[str, str], ...] = (
    ("mppt3_", "MPPT3"),
    ("mppt4_", "MPPT4"),
    ("phase_b_", "THREE_PHASE"),
    ("phase_c_", "THREE_PHASE"),
    ("pv_generation_cut", "PV_GENERATION_CUT"),
    ("pv_power_limitation", "PV_POWER_LIMITATION"),
    ("pv_generation_this_", "ENERGY_HISTORY"),
    ("direct_consumption_this_", "ENERGY_HISTORY"),
    ("export_from_pv_this_", "ENERGY_HISTORY"),
    ("forced_charging_", "FORCED_CHARGING"),
    ("weekday_discharge", "DISCHARGE_SCHEDULE"),
    ("weekend_discharge", "DISCHARGE_SCHEDULE"),
    # Battery power, charge and the charging/discharging flags: an inverter
    # without a pack answers zeros or sentinels for every one of them.
    ("battery_", "BATTERY"),
)


def _requires(field: str) -> str | None:
    """Return the capability a field needs, if it needs one."""
    for prefix, capability in CAPABILITY_BY_PREFIX:
        if field.startswith(prefix):
            return capability
    return None


def _resets_daily(key: str, entry: dict[str, Any]) -> bool:
    """Whether a value is a day's `total`, which needs a `last_reset`."""
    return key.startswith("daily_") and entry.get("state_class") == "total"


def _derived_description(
    field: str, key: str, depends: tuple[str, ...], legacy: dict[str, Any]
) -> list[str]:
    """Emit one description for a value computed from other registers."""
    lines: list[str] = []
    entry = legacy.get(key, {})
    lines += _opening("SungrowSensorDescription", key, field)
    if entry.get("name"):
        lines.append(f'        legacy_name="{entry["name"]}",')
    if entry.get("unique_id"):
        lines.append(f'        legacy_unique_id="{entry["unique_id"]}",')
        lines.append('        legacy_platform="template",')
    lines.append(f"        depends_on={depends!r},")
    if _resets_daily(key, entry):
        lines.append("        resets_daily=True,")
    capability = _requires(field)
    if capability:
        lines.append(f"        requires=Capability.{capability},")
    if key in DIAGNOSTIC:
        lines.append("        entity_category=EntityCategory.DIAGNOSTIC,")
    if f"sensor.{key}" in LEGACY_ONLY:
        lines.append("        legacy_only=True,")
    if entry.get("device_class"):
        device_class = entry["device_class"].upper()
        lines.append(f"        device_class=SensorDeviceClass.{device_class},")
    if entry.get("state_class"):
        state_class = entry["state_class"].upper()
        lines.append(f"        state_class=SensorStateClass.{state_class},")
    if entry.get("unit_of_measurement"):
        lines.append(
            f'        native_unit_of_measurement="{entry["unit_of_measurement"]}",'
        )
    lines.append("    ),")
    return lines


def _smoothed_description(
    key: str, source_key: str, window: object, legacy: dict[str, Any]
) -> list[str]:
    """Emit one description for a moving average of a derived value.

    Its device class, state class and unit come from the **source**, not
    from the smoothed entry: an average of watts is still watts, and the
    YAML entry for the filtered sensor does not restate them.
    """
    lines: list[str] = []
    entry = legacy.get(key, {})
    source_field, depends = DERIVED[source_key]
    source = legacy.get(source_key, {})
    lines += _opening("SungrowSensorDescription", key, source_field)
    if entry.get("name"):
        lines.append(f'        legacy_name="{entry["name"]}",')
    if entry.get("unique_id"):
        lines.append(f'        legacy_unique_id="{entry["unique_id"]}",')
        # Registered by the `filter` platform, not `template`, and the
        # migration finds the entity by (platform, unique_id).
        lines.append('        legacy_platform="filter",')
    lines.append(f"        depends_on={depends!r},")
    if _resets_daily(source_key, source):
        lines.append("        resets_daily=True,")
    lines.append(f"        smoothed_over={window},")
    # From the source: see SMOOTHED.
    if source.get("device_class"):
        device_class = source["device_class"].upper()
        lines.append(f"        device_class=SensorDeviceClass.{device_class},")
    if source.get("state_class"):
        state_class = source["state_class"].upper()
        lines.append(f"        state_class=SensorStateClass.{state_class},")
    if source.get("unit_of_measurement"):
        lines.append(
            f'        native_unit_of_measurement="{source["unit_of_measurement"]}",'
        )
    # The YAML rounds the filtered value to two decimals. Display
    # precision does the same thing where it belongs, leaving statistics
    # the full value instead of a rounded one.
    lines.append("        suggested_display_precision=2,")
    lines.append("    ),")
    return lines


def render_derived() -> str:
    """Return the whole `derived_descriptions.py` module."""
    legacy = _legacy()
    lines = [DERIVED_HEADER]

    for field, (key, depends) in DERIVED.items():
        lines += _derived_description(field, key, depends, legacy)

    for key, (source_key, window) in SMOOTHED.items():
        lines += _smoothed_description(key, source_key, window, legacy)

    for key, (field, depends, window) in BALANCED.items():
        lines += _opening("SungrowSensorDescription", key, field)
        lines.append(f"        depends_on={depends!r},")
        lines.append(f"        smoothed_over={window},")
        lines.append("        device_class=SensorDeviceClass.POWER,")
        lines.append("        state_class=SensorStateClass.MEASUREMENT,")
        lines.append('        native_unit_of_measurement="W",')
        lines.append("        suggested_display_precision=0,")
        lines.append("    ),")

    for key, balanced in BALANCED_ENERGY.items():
        field, depends, _ = BALANCED[balanced]
        lines += _opening("SungrowSensorDescription", key, field)
        lines.append(f"        depends_on={depends!r},")
        lines.append("        integrated=True,")
        lines.append("        signed_integral=True,")
        lines.append("        device_class=SensorDeviceClass.ENERGY,")
        lines.append("        state_class=SensorStateClass.TOTAL_INCREASING,")
        lines.append('        native_unit_of_measurement="kWh",')
        lines.append("        suggested_display_precision=2,")
        lines.append("    ),")

    for key, source in INTEGRATED.items():
        _, depends = DERIVED[source]
        lines += _opening("SungrowSensorDescription", key, source)
        lines.append(f"        depends_on={depends!r},")
        if capability := _requires(key):
            lines.append(f"        requires=Capability.{capability},")
        lines.append("        integrated=True,")
        lines.append("        device_class=SensorDeviceClass.ENERGY,")
        lines.append("        state_class=SensorStateClass.TOTAL_INCREASING,")
        lines.append('        native_unit_of_measurement="kWh",')
        lines.append("        suggested_display_precision=2,")
        lines.append("    ),")

    for key, depends in DISCHARGE_SCHEDULE.items():
        if key.endswith("_discharge"):
            continue
        lines += _opening("SungrowSensorDescription", key, key)
        lines.append(f"        depends_on={depends!r},")
        lines.append(f"        requires=Capability.{_requires(key)},")
        if key in DIAGNOSTIC:
            lines.append("        entity_category=EntityCategory.DIAGNOSTIC,")
        lines.append("    ),")
    for key, depends in FORCED_CHARGING_SCHEDULE.items():
        if key in FORCED_CHARGING_FLAGS:
            continue
        lines += _opening("SungrowSensorDescription", key, key)
        lines.append(f"        depends_on={depends!r},")
        lines.append(f"        requires=Capability.{_requires(key)},")
        if key.endswith("_target"):
            lines.append('        native_unit_of_measurement="%",')
        if key in DIAGNOSTIC:
            lines.append("        entity_category=EntityCategory.DIAGNOSTIC,")
        lines.append("    ),")
    for key, depends in HISTORY.items():
        lines += _opening("SungrowSensorDescription", key, key)
        lines.append(f"        depends_on={depends!r},")
        lines.append(f"        requires=Capability.{_requires(key)},")
        lines.append("        history=True,")
        lines.append("        device_class=SensorDeviceClass.ENERGY,")
        lines.append("        state_class=SensorStateClass.TOTAL_INCREASING,")
        lines.append('        native_unit_of_measurement="kWh",')
        lines.append("        suggested_display_precision=1,")
        lines.append("    ),")
    lines.append(")")

    lines.append(
        "\nDERIVED_BINARY_SENSORS: tuple[SungrowBinarySensorDescription, ...] = ("
    )
    for field, key in FLAGS.items():
        # The bit, then the twin that waits for it to hold, so the pair reads
        # together in the generated file and in a diff.
        for entity_key, delay in ((key, None), (f"{key}_delay", DELAY_ON)):
            entry = legacy.get(entity_key, {})
            lines += _opening("SungrowBinarySensorDescription", entity_key, field)
            if entry.get("name"):
                lines.append(f'        legacy_name="{entry["name"]}",')
            if entry.get("unique_id"):
                lines.append(f'        legacy_unique_id="{entry["unique_id"]}",')
                lines.append('        legacy_platform="template",')
            lines.append('        depends_on=("power_flow_status",),')
            if capability := _requires(field):
                lines.append(f"        requires=Capability.{capability},")
            if delay is not None:
                lines.append(f"        delay_on={delay},")
            if f"binary_sensor.{entity_key}" in LEGACY_ONLY:
                lines.append("        legacy_only=True,")
            lines.append("    ),")

    for key, (field, register) in MODE_FLAGS.items():
        # No legacy anything: the YAML exposed the number rather than a flag,
        # so there is no id to inherit and nothing to migrate. The number it
        # replaces keeps its own history in legacy mode, where it still
        # exists.
        lines += _opening("SungrowBinarySensorDescription", key, field)
        lines.append(f"        depends_on={(register,)!r},")
        if capability := _requires(field):
            lines.append(f"        requires=Capability.{capability},")
        lines.append("        entity_category=EntityCategory.DIAGNOSTIC,")
        lines.append("    ),")

    for key, depends in DISCHARGE_SCHEDULE.items():
        if not key.endswith("_discharge"):
            continue
        lines += _opening("SungrowBinarySensorDescription", key, key)
        lines.append(f"        depends_on={depends!r},")
        lines.append(f"        requires=Capability.{_requires(key)},")
        if key in DIAGNOSTIC:
            lines.append("        entity_category=EntityCategory.DIAGNOSTIC,")
        lines.append("    ),")

    for key in FORCED_CHARGING_FLAGS:
        lines += _opening("SungrowBinarySensorDescription", key, key)
        lines.append(f"        depends_on={FORCED_CHARGING_SCHEDULE[key]!r},")
        lines.append(f"        requires=Capability.{_requires(key)},")
        if key in DIAGNOSTIC:
            lines.append("        entity_category=EntityCategory.DIAGNOSTIC,")
        lines.append("    ),")

    for key, field in PROBLEMS.items():
        kind = field.removesuffix("_reported")
        depends = tuple(word.field for word in FAULT_WORDS if word.kind == kind)
        lines += _opening("SungrowBinarySensorDescription", key, field)
        lines.append(f"        depends_on={depends!r},")
        lines.append("        device_class=BinarySensorDeviceClass.PROBLEM,")
        lines.append("    ),")
    lines.append(")")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# numbers

NUMBERS_HEADER = '''"""Number descriptions, generated from the write table.

Do not edit by hand: `scripts/generate/descriptions.py numbers` writes this
file from `scripts/generate/tables/writes.py`, and CI checks that it matches.

Each of these reads and writes one register. The YAML package needed three
pieces for that — a `template number`, a `modbus.write_register` action and a
`homeassistant.update_entity` call to see the result — because YAML Modbus has
no write-then-read. An integration does not.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberMode
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfPower,
    UnitOfTime,
)

from sungrow_modbus import Capability

from .entity import SungrowNumberDescription

NUMBER_DESCRIPTIONS: tuple[SungrowNumberDescription, ...] = (
'''


def render_numbers() -> str:
    """Return the whole `number_descriptions.py` module."""
    legacy_numbers = _by_unique_id("number")
    lines = [NUMBERS_HEADER]

    for row in NUMBERS:
        key = row.get("key") or row["field"]
        lines += _opening(
            "SungrowNumberDescription",
            key,
            row["field"],
            _component_declaring(row["field"]),
        )
        # The YAML's `number` entity is what a migrating user has, so its name
        # and platform are what the id is claimed through -- not the sensor's,
        # which reads the same register under a different entity id. A number
        # the YAML never had claims nothing.
        if unique_id := row.get("legacy_unique_id"):
            lines.append(f'        legacy_name="{legacy_numbers[unique_id]["name"]}",')
            lines.append(f'        legacy_unique_id="{unique_id}",')
            lines.append('        legacy_platform="template",')
        # Read from the row rather than decided here: a rule such as
        # "BATTERY unless it is the export limit" would miss the two
        # start-power thresholds, which `Capability.BATTERY_START_POWER`
        # gates (their comment in `writes.py`).
        if capability := row.get("requires"):
            lines.append(f"        requires=Capability.{capability},")
        if capability := row.get("withheld_by"):
            lines.append(f"        withheld_by=Capability.{capability},")
        lines.append(f"        native_min_value={row['minimum']},")
        lines.append(f"        native_max_value={row['maximum']},")
        lines.append(f"        native_step={row['step']},")
        if row.get("minimum_field"):
            lines.append(f'        minimum_field="{row["minimum_field"]}",')
        if row.get("maximum_field"):
            lines.append(f'        maximum_field="{row["maximum_field"]}",')
        if row.get("maximum_from_battery"):
            lines.append("        maximum_from_battery=True,")
        if row["unit"] == "%":
            lines.append("        native_unit_of_measurement=PERCENTAGE,")
            lines.append("        device_class=NumberDeviceClass.BATTERY,")
        elif row["unit"] == "A":
            lines.append(
                "        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,"
            )
            lines.append("        device_class=NumberDeviceClass.CURRENT,")
        elif row["unit"] == "s":
            lines.append("        native_unit_of_measurement=UnitOfTime.SECONDS,")
            lines.append("        device_class=NumberDeviceClass.DURATION,")
        else:
            lines.append("        native_unit_of_measurement=UnitOfPower.WATT,")
            lines.append("        device_class=NumberDeviceClass.POWER,")
        lines.append("        mode=NumberMode.BOX,")
        lines.append("        entity_category=EntityCategory.CONFIG,")
        lines.append("    ),")
    lines.append(")")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# switches

SWITCHES_HEADER = '''"""Switch descriptions, generated from the write table.

Do not edit by hand: `scripts/generate/descriptions.py switches` writes this
file from `scripts/generate/tables/writes.py`, and CI checks that it matches.

Each is one holding register with an on and an off word -- 0xAA and 0x55 for
most, an hour of 24 and 23 for a discharge window's end -- stated by the
specification or watched by its effect on hardware. The codes travel with the
description rather than being assumed.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from homeassistant.const import EntityCategory
from sungrow_modbus import Capability

from .entity import SungrowSwitchDescription

SWITCH_DESCRIPTIONS: tuple[SungrowSwitchDescription, ...] = (
'''


def render_switches() -> str:
    """Return the whole `switch_descriptions.py` module."""
    legacy = _by_unique_id("switch")
    lines = [SWITCHES_HEADER]

    for row in SWITCHES:
        key = row.get("key") or row["field"].removesuffix("_raw")
        component = _component_declaring(row["field"])

        lines += _opening("SungrowSwitchDescription", key, row["field"], component)
        # A switch the YAML never had claims no id: there is no history to
        # continue, and inventing a legacy name would adopt somebody else's.
        if unique_id := row.get("legacy_unique_id"):
            lines.append(f'        legacy_name="{legacy[unique_id]["name"]}",')
            lines.append(f'        legacy_unique_id="{unique_id}",')
            lines.append('        legacy_platform="modbus",')
        if capability := row.get("requires"):
            lines.append(f"        requires=Capability.{capability},")
        lines.append(f"        on_value={row['on']:#04x},")
        lines.append(f"        off_value={row['off']:#04x},")
        if also_on := row.get("also_on"):
            words = ", ".join(f"{word:#04x}" for word in also_on)
            lines.append(f"        also_on=({words},),")
        if hold := row.get("hold_off_seconds"):
            lines.append(f"        hold_off_seconds={float(hold)!r},")
        lines.append("        entity_category=EntityCategory.CONFIG,")
        lines.append("    ),")

    # The "all day" switches, which write a time rather than a mode code.
    for end in WINDOW_ENDS:
        component = _component_declaring(end["hour"])
        lines.append("    SungrowSwitchDescription(")
        lines.append(f'        key="{end["key"]}",')
        lines.append(f'        component="{component}",')
        lines.append(f'        field="{end["hour"]}",')
        lines.append(f'        minute_field="{end["minute"]}",')
        lines.append(f'        translation_key="{end["key"]}",')
        lines.append(f"        requires=Capability.{end['requires']},")
        # On is the end of the day; off is the latest a `time` can hold, from
        # which the owner sets the end they want.
        lines.append("        on_value=24,")
        lines.append("        on_minute=0,")
        lines.append("        off_value=23,")
        lines.append("        off_minute=59,")
        lines.append("        entity_category=EntityCategory.CONFIG,")
        lines.append("    ),")
    lines.append(")")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# selects

SELECTS_HEADER = '''"""Select descriptions, generated from the write table.

Do not edit by hand: `scripts/generate/descriptions.py selects` writes this
file from `scripts/generate/tables/writes.py`, and CI checks that it matches.

Each is one holding register with a fixed set of values. The options and the
value each one writes come from the same row of the write table as the labels
in `strings.json`, so a label cannot drift from the value behind it.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from homeassistant.const import EntityCategory

from sungrow_modbus import Capability

from .entity import SungrowSelectDescription

SELECT_DESCRIPTIONS: tuple[SungrowSelectDescription, ...] = (
'''


def render_selects() -> str:
    """Return the whole `select_descriptions.py` module."""
    legacy = _by_unique_id("select")
    lines = [SELECTS_HEADER]

    for row in SELECTS:
        key = row["key"]
        slugs = [option["slug"] for option in row["options"]]
        values = {option["slug"]: option["value"] for option in row["options"]}

        lines += _opening(
            "SungrowSelectDescription",
            key,
            row["field"],
            _component_declaring(row["field"]),
        )
        if unique_id := row.get("legacy_unique_id"):
            lines.append(f'        legacy_name="{legacy[unique_id]["name"]}",')
            lines.append(f'        legacy_unique_id="{unique_id}",')
            lines.append('        legacy_platform="template",')
        if capability := row.get("requires"):
            lines.append(f"        requires=Capability.{capability},")
        lines.append(f"        options={slugs!r},")
        lines.append(f"        values={values!r},")
        lines.append("        entity_category=EntityCategory.CONFIG,")
        lines.append("    ),")
    lines.append(")")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# times

TIMES_HEADER = '''"""Time descriptions, generated from the write table.

Do not edit by hand: `scripts/generate/descriptions.py times` writes this
file from `scripts/generate/tables/writes.py`, and CI checks that it matches.

Each is a time of day the inverter holds in two registers, an hour and a
minute. One entity per pair, so a schedule reads as times rather than as
numbers.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from homeassistant.const import EntityCategory

from sungrow_modbus import Capability

from .entity import SungrowTimeDescription

TIME_DESCRIPTIONS: tuple[SungrowTimeDescription, ...] = (
'''


def render_times() -> str:
    """Return the whole `time_descriptions.py` module."""
    lines = [TIMES_HEADER]
    for row in TIMES:
        lines.append("    SungrowTimeDescription(")
        lines.append(f'        key="{row["key"]}",')
        lines.append(f'        component="{_component_declaring(row["hour"])}",')
        lines.append(f'        field="{row["hour"]}",')
        lines.append(f'        minute_field="{row["minute"]}",')
        lines.append(f'        translation_key="{row["key"]}",')
        if capability := row.get("requires"):
            lines.append(f"        requires=Capability.{capability},")
        lines.append("        entity_category=EntityCategory.CONFIG,")
        lines.append("    ),")
    lines.append(")")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# buttons

BUTTONS_HEADER = '''"""Button descriptions, generated from the write table.

Do not edit by hand: `scripts/generate/descriptions.py buttons` writes this
file from `scripts/generate/tables/writes.py`, and CI checks that it matches.

Each is a command register: a press writes one word, and there is no state to
show, because a command does not read back what was sent.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

{imports}from .entity import SungrowButtonDescription

BUTTON_DESCRIPTIONS: tuple[SungrowButtonDescription, ...] = (
'''

#: What a module with at least one button imports beyond the description.
BUTTONS_IMPORTS = """from homeassistant.const import EntityCategory

from sungrow_modbus import Capability

"""


def render_buttons() -> str:
    """Return the whole `button_descriptions.py` module."""
    if not BUTTONS:
        return BUTTONS_HEADER.format(imports="").rstrip("\n") + ")\n"
    lines = [BUTTONS_HEADER.format(imports=BUTTONS_IMPORTS)]
    for row in BUTTONS:
        lines += _opening(
            "SungrowButtonDescription",
            row["key"],
            row["field"],
            _component_declaring(row["field"]),
        )
        lines.append(f"        requires=Capability.{row['requires']},")
        lines.append(f"        press_value={row['press']:#04x},")
        lines.append("        entity_category=EntityCategory.CONFIG,")
        lines.append("    ),")
    lines.append(")")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# strings: every entity's name
#
# English is the source language, so `en.json` is a copy rather than a
# translation. `de.json` is generated too, from the decided German in
# `tables/naming.py` (`GERMAN` for names, `GERMAN_TEXTS` for everything else).

STRINGS = COMPONENT / "strings.json"
TRANSLATION = COMPONENT / "translations" / "en.json"
GERMAN_TRANSLATION = COMPONENT / "translations" / "de.json"


def descriptions() -> list[tuple[str, str, str]]:
    """Return (domain, key, legacy name) for every entity the integration has."""
    from custom_components.sungrow_modbus.battery_descriptions import (
        BATTERY_DESCRIPTIONS,
    )
    from custom_components.sungrow_modbus.button_descriptions import BUTTON_DESCRIPTIONS
    from custom_components.sungrow_modbus.derived_descriptions import (
        DERIVED_BINARY_SENSORS,
        DERIVED_SENSORS,
    )
    from custom_components.sungrow_modbus.energybridge_descriptions import (
        CHANNEL_2_DESCRIPTIONS,
        ENERGYBRIDGE_DESCRIPTIONS,
    )
    from custom_components.sungrow_modbus.external_descriptions import EXTERNAL_SENSORS
    from custom_components.sungrow_modbus.history_descriptions import (
        HISTORY_DESCRIPTIONS,
    )
    from custom_components.sungrow_modbus.ihomemanager_descriptions import (
        IHOMEMANAGER_DESCRIPTIONS,
    )
    from custom_components.sungrow_modbus.number_descriptions import NUMBER_DESCRIPTIONS
    from custom_components.sungrow_modbus.select_descriptions import SELECT_DESCRIPTIONS
    from custom_components.sungrow_modbus.sensor_descriptions import SENSOR_DESCRIPTIONS
    from custom_components.sungrow_modbus.site_descriptions import SITE_SENSORS
    from custom_components.sungrow_modbus.string_inverter_descriptions import (
        STRING_INVERTER_BINARY_DESCRIPTIONS,
        STRING_INVERTER_DESCRIPTIONS,
        STRING_INVERTER_NUMBER_DESCRIPTIONS,
    )
    from custom_components.sungrow_modbus.switch_descriptions import SWITCH_DESCRIPTIONS
    from custom_components.sungrow_modbus.time_descriptions import TIME_DESCRIPTIONS
    from custom_components.sungrow_modbus.wallbox_descriptions import (
        WALLBOX_BINARY_DESCRIPTIONS,
        WALLBOX_DESCRIPTIONS,
    )

    # A specification addition has no legacy name, so its name comes from the
    # legacy entities, where it was written down from V1.1.11. Falling back to the
    # key instead loses whatever the key cannot carry -- "Feed-in" came out as
    # "Feed in", because a slug has no hyphens.
    added = {
        entity["entity_id"].split(".", 1)[1]: entity["name"]
        for entity in _entities()
        if entity["layer"] in {"specification", "observed"}
    }

    # The battery's entities go through the same convention as everything
    # else, deliberately. They are hand-written rather than generated, which
    # is exactly the case where a naming rule stops being enforced by
    # accident -- so they are named in `naming.OVERRIDES` like any other
    # exception and checked by `test_naming_convention.py` like any other
    # name.
    entries = [
        ("sensor", d)
        for d in (
            *SENSOR_DESCRIPTIONS,
            *DERIVED_SENSORS,
            *HISTORY_DESCRIPTIONS,
            *BATTERY_DESCRIPTIONS,
            *WALLBOX_DESCRIPTIONS,
            *ENERGYBRIDGE_DESCRIPTIONS,
            *CHANNEL_2_DESCRIPTIONS,
            *EXTERNAL_SENSORS,
            *SITE_SENSORS,
            *STRING_INVERTER_DESCRIPTIONS,
            *IHOMEMANAGER_DESCRIPTIONS,
        )
    ]
    entries += [
        ("binary_sensor", d)
        for d in (
            *DERIVED_BINARY_SENSORS,
            *WALLBOX_BINARY_DESCRIPTIONS,
            *STRING_INVERTER_BINARY_DESCRIPTIONS,
        )
    ]
    entries += [
        ("number", d)
        for d in (*NUMBER_DESCRIPTIONS, *STRING_INVERTER_NUMBER_DESCRIPTIONS)
    ]
    entries += [("switch", d) for d in SWITCH_DESCRIPTIONS]
    entries += [("select", d) for d in SELECT_DESCRIPTIONS]
    entries += [("time", d) for d in TIME_DESCRIPTIONS]
    entries += [("button", d) for d in BUTTON_DESCRIPTIONS]
    return [
        (
            domain,
            d.key,
            d.legacy_name or added.get(d.key) or d.key.replace("_", " ").capitalize(),
        )
        for domain, d in entries
    ]


def names() -> dict[str, dict[str, str]]:
    """Return the modern name of every entity, by domain and translation key."""
    from custom_components.sungrow_modbus.button import ENTRY_BUTTONS
    from custom_components.sungrow_modbus.diagnosis_entities import DIAGNOSIS_ENTITIES
    from custom_components.sungrow_modbus.route import ROUTE_ENTITIES
    from custom_components.sungrow_modbus.time import WINDOW_ENTITIES
    from custom_components.sungrow_modbus.write_owner import CONTROL_ENTITIES

    result: dict[str, dict[str, str]] = {}
    for domain, key, legacy in descriptions():
        result.setdefault(domain, {})[key] = modern_name(key, legacy)

    # The diagnosis's own entities. They carry no `EntityDescription` -- there is
    # no register behind them -- so they are listed rather than discovered,
    # and `modern_name` finds each one in `naming.OVERRIDES`.
    for domain, key in (
        *DIAGNOSIS_ENTITIES,
        *ROUTE_ENTITIES,
        *CONTROL_ENTITIES,
        *ENTRY_BUTTONS,
        *WINDOW_ENTITIES,
    ):
        result.setdefault(domain, {})[key] = modern_name(key, "")
    return result


def option_labels() -> dict[str, dict[str, str]]:
    """Return each select's option labels, from the same table as its values.

    A label and the register value behind it come from one row, so the two
    cannot drift -- which is the whole reason the options are not written into
    strings.json by hand.
    """
    from custom_components.sungrow_modbus.energybridge_descriptions import (
        ENERGYBRIDGE_DESCRIPTIONS,
    )
    from custom_components.sungrow_modbus.ihomemanager_descriptions import (
        IHOMEMANAGER_DESCRIPTIONS,
    )
    from custom_components.sungrow_modbus.string_inverter_descriptions import (
        STRING_INVERTER_DESCRIPTIONS,
    )
    from custom_components.sungrow_modbus.wallbox_descriptions import (
        WALLBOX_DESCRIPTIONS,
    )
    from homeassistant.util import slugify
    from sungrow_modbus.hybrid_inverter.derived import RUNNING_STATES

    return {
        **{
            row["key"]: {option["slug"]: option["label"] for option in row["options"]}
            for row in SELECTS
        },
        "diagnosis_mode": dict(DIAGNOSIS_MODE_LABELS),
        "connection": dict(CONNECTION_LABELS),
        # The states a modern entry reports (`sensor.SungrowRunningStateSensor`).
        "sungrow_inverter_state": {
            slugify(label): label for label in RUNNING_STATES.values()
        },
        # The coded values of an SG, a wallbox and an iHomeManager.
        **{
            description.key: dict(description.states)
            for description in (
                *STRING_INVERTER_DESCRIPTIONS,
                *WALLBOX_DESCRIPTIONS,
                *ENERGYBRIDGE_DESCRIPTIONS,
                *IHOMEMANAGER_DESCRIPTIONS,
            )
            if description.states is not None
        },
    }


def render_strings() -> str:
    """Return strings.json with its `entity` block regenerated."""
    document = json.loads(STRINGS.read_text(encoding="utf-8"))
    labels = option_labels()
    entity: dict[str, dict[str, dict[str, object]]] = {}
    for domain, entries in sorted(names().items()):
        entity[domain] = {}
        for key, name in sorted(entries.items()):
            block: dict[str, object] = {"name": name}
            if domain in ("select", "sensor") and key in labels:
                block["state"] = labels[key]
            entity[domain][key] = block
    document["entity"] = entity
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def render_german() -> str:
    """Return `de.json`: `strings.json` with every text in its German.

    Built from the rendered English rather than the file, so a stale
    `strings.json` cannot leak into it. A text without its German is an
    error, not an English fallback: `tests/test_naming_convention.py`
    holds both tables complete, and a gap here means they drifted.
    """
    document = json.loads(render_strings())
    missing: list[str] = []

    def translate(node: dict[str, object], path: list[str]) -> None:
        for key, value in node.items():
            here = [*path, key]
            if isinstance(value, dict):
                translate(value, here)
                continue
            if here[0] == "entity" and len(here) == 4 and key == "name":
                german = GERMAN.get(here[2])
            else:
                german = GERMAN_TEXTS.get(".".join(here))
            if german is None:
                missing.append(".".join(here))
            else:
                node[key] = german

    translate(document, [])
    if missing:
        raise SystemExit(
            "No German for: " + ", ".join(missing) + " (scripts/generate/tables/)"
        )
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


# --------------------------------------------------------------------------
# Every name shipped


def _recorded_names() -> dict[tuple[str, str], tuple[str, ...]]:
    """Return what `shipped_names.py` holds, read without importing it."""
    for node in ast.parse(SHIPPED.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.AnnAssign) and node.value is not None:
            table: dict[tuple[str, str], tuple[str, ...]] = ast.literal_eval(node.value)
            return table
    raise SystemExit(f"No table in {SHIPPED.relative_to(REPO)}; restore it from git")


def render_shipped() -> str:
    """Return `shipped_names.py`: what it holds, and today's names added."""
    from custom_components.sungrow_modbus.migration import DESCRIPTIONS

    table = _recorded_names()
    current = names()
    for platform, description in DESCRIPTIONS:
        if description.legacy_name is None:
            continue
        key = (platform, description.key)
        name = current[platform][description.translation_key or description.key]
        if name not in table.get(key, ()):
            table[key] = (*table.get(key, ()), name)
    rows = "\n".join(
        f"    {key!r}: ({', '.join(map(repr, names_))},),"
        for key, names_ in sorted(table.items())
    )
    return f'''"""Every English name an entity with a YAML id has had, oldest first.

Generated by scripts/generate/descriptions.py; do not edit by hand.

An id is built from the name once, when the entity is first created, and an
update that renames the entity leaves the id. `migration.py` reads this to tell
such an id from one the owner typed. Names are only ever added.
"""

from __future__ import annotations

#: `{{(platform, key): names}}`.
SHIPPED_NAMES: dict[tuple[str, str], tuple[str, ...]] = {{
{rows}
}}
'''


# --------------------------------------------------------------------------
# The command


class Target(NamedTuple):
    """One artefact: where it goes, how it is made, and what to call it."""

    outputs: tuple[Path, ...]
    render: Callable[[], str]
    #: Python modules go through ruff; `strings.json` does not.
    python: bool
    #: What the artefact is checked against, for the "is current" line.
    source: str


TARGETS: dict[str, Target] = {
    "derived": Target(
        (COMPONENT / "derived_descriptions.py",),
        render_derived,
        True,
        "sungrow_modbus.hybrid_inverter.derived",
    ),
    "numbers": Target(
        (COMPONENT / "number_descriptions.py",), render_numbers, True, "the write table"
    ),
    "switches": Target(
        (COMPONENT / "switch_descriptions.py",),
        render_switches,
        True,
        "the write table",
    ),
    "selects": Target(
        (COMPONENT / "select_descriptions.py",),
        render_selects,
        True,
        "the write table",
    ),
    "times": Target(
        (COMPONENT / "time_descriptions.py",), render_times, True, "the write table"
    ),
    "buttons": Target(
        (COMPONENT / "button_descriptions.py",),
        render_buttons,
        True,
        "the write table",
    ),
    # Last: it reads what the six above write, and the two after it read it.
    "strings": Target(
        (STRINGS, TRANSLATION), render_strings, False, "the descriptions"
    ),
    "german": Target((GERMAN_TRANSLATION,), render_german, False, "the German tables"),
    "shipped": Target((SHIPPED,), render_shipped, True, "every name shipped so far"),
}


def _run(name: str, check: bool) -> bool:
    """Write one target, or check it; return whether it was current."""
    target = TARGETS[name]
    rendered = target.render()
    if target.python:
        rendered = _formatted(rendered, target.outputs[0].name)
    shown = ", ".join(str(path.relative_to(REPO)) for path in target.outputs)

    if check:
        stale = [
            path
            for path in target.outputs
            if not path.exists() or path.read_text(encoding="utf-8") != rendered
        ]
        if stale:
            print(
                f"{', '.join(str(p.relative_to(REPO)) for p in stale)} is stale.\n"
                f"Run scripts/generate/descriptions.py {name} and commit the result.",
                file=sys.stderr,
            )
            return False
        print(f"{shown} matches {target.source}")
        return True

    for path in target.outputs:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rendered, encoding="utf-8")
    print(f"Wrote {shown}")
    return True


def main() -> int:
    """Write the chosen artefacts, or check the committed ones are current."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("target", nargs="?", default="all", choices=[*TARGETS, "all"])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    names_ = list(TARGETS) if args.target == "all" else [args.target]
    # Every target, even after a stale one, so one run names all of them.
    results = [_run(name, args.check) for name in names_]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
