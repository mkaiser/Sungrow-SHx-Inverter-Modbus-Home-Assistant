"""Sensors the YAML package renamed, under what it called them in 2025.

The package's 2025 file (branch `archive/2025-legacy`) read these registers
under other names and unique ids. A house that still ran it has its history
and dashboards there, so `migration.py` looks for these where the current
names are not found.

Only sensors that are the same reading: the same register with the same scale,
unit and state class, or a computed value of the same sign. What differs is
listed with its reason in `doc/migration.md`.
"""

from __future__ import annotations

from typing import NamedTuple


class YamlEntity(NamedTuple):
    """What identified an entity of the package, before any slot's suffix."""

    platform: str
    unique_id: str
    name: str


#: `{(platform, key): the 2025 file's sensor}`.
FORMER_YAML: dict[tuple[str, str], YamlEntity] = {
    ("sensor", "battery_max_soc"): YamlEntity("modbus", "sg_max_soc", "Max SoC"),
    ("sensor", "battery_min_soc"): YamlEntity("modbus", "sg_min_soc", "Min SoC"),
    ("sensor", "battery_reserved_soc_for_backup"): YamlEntity(
        "modbus", "sg_reserved_soc_for_backup", "Reserved SoC for backup"
    ),
    ("sensor", "battery_capacity_high_precision"): YamlEntity(
        "modbus", "sg_battery_capacity", "Battery capacity"
    ),
    # Register 13000, whose code the package calls the running state today.
    ("sensor", "running_state_raw"): YamlEntity(
        "modbus", "sg_system_state", "System state"
    ),
    # Register 13001, which is the power flow status and was misnamed.
    ("sensor", "power_flow_status"): YamlEntity(
        "modbus", "sg_running_state", "Running state"
    ),
    ("sensor", "load_adjustment_mode_enable_raw"): YamlEntity(
        "modbus",
        "sg_load_adjustment_mode_on_off_selection_raw",
        "Load adjustment mode ON/OFF selection raw",
    ),
    # Positive while charging, as the integration's.
    ("sensor", "battery_charging_power_signed"): YamlEntity(
        "template", "sg_signed_battery_power", "Signed battery power"
    ),
    # The same names as today, read through a template then.
    ("sensor", "meter_active_power"): YamlEntity(
        "template", "sg_meter_active_power", "Meter active power"
    ),
    ("sensor", "meter_phase_a_active_power"): YamlEntity(
        "template", "sg_meter_phase_a_active_power", "Meter phase A active power"
    ),
    ("sensor", "meter_phase_b_active_power"): YamlEntity(
        "template", "sg_meter_phase_b_active_power", "Meter phase B active power"
    ),
    ("sensor", "meter_phase_c_active_power"): YamlEntity(
        "template", "sg_meter_phase_c_active_power", "Meter phase C active power"
    ),
}
