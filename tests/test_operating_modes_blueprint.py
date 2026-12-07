"""Tests for the Sungrow Modbus operating modes and export-price guard blueprints."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

from freezegun.api import FrozenDateTimeFactory
import pytest
import pytest_asyncio

from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.blueprint.models import Blueprint, BlueprintInputs
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.setup import async_setup_component
from homeassistant.util.yaml import load_yaml

REPO = Path(__file__).resolve().parent.parent
BLUEPRINTS = REPO / "blueprints" / "automation" / "sungrow_modbus"
OPERATING_MODES_BP = BLUEPRINTS / "operating_modes.yaml"
EXPORT_GUARD_BP = BLUEPRINTS / "export_price_guard.yaml"


@pytest_asyncio.fixture(autouse=True)
async def _freeze_and_cleanup_automations(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> AsyncGenerator[None]:
    """Keep tests in UTC off the :30 tick and detach time_pattern timers cleanly."""
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-12-07 04:15:00+00:00")
    yield
    if hass.services.has_service("automation", "turn_off"):
        await hass.services.async_call(
            "automation",
            "turn_off",
            {"entity_id": "all"},
            blocking=True,
        )
        await hass.async_block_till_done()


def _load_blueprint(path: Path) -> Blueprint:
    raw = load_yaml(str(path))
    bp = Blueprint(
        raw,
        expected_domain="automation",
        path=path.name,
        schema=AUTOMATION_BLUEPRINT_SCHEMA,
    )
    bp.validate()
    return bp


def _substitute_blueprint(path: Path, inputs: dict[str, Any]) -> dict[str, Any]:
    bp = _load_blueprint(path)
    bp_inputs = BlueprintInputs(
        bp,
        {"use_blueprint": {"path": path.name, "input": inputs}},
    )
    bp_inputs.validate()
    return bp_inputs.async_substitute()


def _record_service(
    hass: HomeAssistant, domain: str, service: str
) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    async def _handler(call: ServiceCall) -> None:
        calls.append(dict(call.data))

    hass.services.async_register(domain, service, _handler)
    return calls


def _base_operating_mode_inputs(**overrides: Any) -> dict[str, Any]:
    inputs: dict[str, Any] = {
        "operating_mode_select": "input_select.battery_operating_mode",
        "ems_mode_select": "select.sh10rt_ems_mode",
        "forced_mode_select": "select.sh10rt_battery_forced_charge_discharge",
        "forced_power_number": "number.sh10rt_battery_forced_charge_discharge_power",
        "battery_level_sensor": "sensor.sh10rt_battery_level",
        "battery_charge_sensor": "sensor.sh10rt_battery_charge",
        "load_power_sensor": "sensor.sh10rt_load_power",
        "meter_phase_a_power_sensor": "sensor.sh10rt_meter_phase_a_active_power",
        "meter_phase_b_power_sensor": "sensor.sh10rt_meter_phase_b_active_power",
        "meter_phase_c_power_sensor": "sensor.sh10rt_meter_phase_c_active_power",
        "battery_max_charge_power_number": "number.sh10rt_battery_max_charging_power",
        "battery_max_discharge_power_number": (
            "number.sh10rt_battery_max_discharging_power"
        ),
        "charge_request_entity": "binary_sensor.battery_charge_request",
        "sell_request_entity": "binary_sensor.battery_sell_request",
        "hold_request_entity": "binary_sensor.battery_hold_request",
        "charge_plan_sensor": "sensor.battery_charge_plan",
        "manual_override_timer": "timer.battery_manual_override",
        "main_fuse_amps_default": 16,
        "phase_voltage": 230,
        "fuse_headroom_ratio": 0.9,
        "max_grid_charge_power_default": 10000,
    }
    inputs.update(overrides)
    return inputs


def _seed_operating_mode_states(hass: HomeAssistant, **overrides: Any) -> None:
    states: dict[str, tuple[str, dict[str, Any]]] = {
        "input_select.battery_operating_mode": ("Auto", {}),
        "select.sh10rt_ems_mode": ("self_consumption", {}),
        "select.sh10rt_battery_forced_charge_discharge": ("stop", {}),
        "number.sh10rt_battery_forced_charge_discharge_power": (
            "0",
            {"min": 0, "max": 10000},
        ),
        "number.sh10rt_battery_max_charging_power": (
            "8500",
            {"min": 100, "max": 10000},
        ),
        "number.sh10rt_battery_max_discharging_power": (
            "6000",
            {"min": 10, "max": 10000},
        ),
        "sensor.sh10rt_battery_level": ("78.3", {}),
        "sensor.sh10rt_battery_charge": ("26.5", {}),
        "sensor.sh10rt_load_power": ("600", {}),
        "sensor.sh10rt_meter_phase_a_active_power": ("200", {}),
        "sensor.sh10rt_meter_phase_b_active_power": ("200", {}),
        "sensor.sh10rt_meter_phase_c_active_power": ("200", {}),
        "binary_sensor.battery_charge_request": ("off", {}),
        "binary_sensor.battery_sell_request": ("off", {}),
        "binary_sensor.battery_hold_request": ("off", {}),
        "sensor.battery_charge_plan": (
            "8",
            {
                "plan_date": "2026-12-07",
                "slots": [
                    "04:15",
                    "04:30",
                    "04:45",
                    "05:00",
                    "22:00",
                    "22:15",
                    "22:30",
                    "22:45",
                ],
                "slots_tomorrow": ["00:00", "00:15", "00:30", "00:45"],
            },
        ),
        "timer.battery_manual_override": ("idle", {}),
    }
    for entity_id, spec in overrides.items():
        if isinstance(spec, tuple):
            states[entity_id] = spec
        else:
            prev_attrs = states.get(entity_id, ("", {}))[1]
            states[entity_id] = (str(spec), prev_attrs)

    for entity_id, (state, attrs) in states.items():
        hass.states.async_set(entity_id, state, attrs)


async def _setup_blueprint_automation(
    hass: HomeAssistant, path: Path, inputs: dict[str, Any], alias: str = "test_bp"
) -> str:
    cfg = _substitute_blueprint(path, inputs)
    cfg["id"] = alias
    cfg["alias"] = alias
    assert await async_setup_component(hass, "automation", {"automation": [cfg]})
    await hass.async_block_till_done()
    return f"automation.{alias}"


async def _trigger_automation(hass: HomeAssistant, entity_id: str) -> None:
    await hass.services.async_call(
        "automation",
        "trigger",
        {"entity_id": entity_id, "skip_condition": False},
        blocking=True,
    )
    await hass.async_block_till_done()


def test_blueprints_validate_with_minimal_and_full_inputs() -> None:
    """Both blueprints pass HA's schema with required-only and full inputs."""
    minimal_om = {
        "operating_mode_select": "input_select.battery_operating_mode",
        "ems_mode_select": "select.sh10rt_ems_mode",
        "forced_mode_select": "select.sh10rt_battery_forced_charge_discharge",
        "forced_power_number": "number.sh10rt_battery_forced_charge_discharge_power",
        "battery_level_sensor": "sensor.sh10rt_battery_level",
        "load_power_sensor": "sensor.sh10rt_load_power",
        "meter_phase_a_power_sensor": "sensor.sh10rt_meter_active_power",
    }
    assert _substitute_blueprint(OPERATING_MODES_BP, minimal_om)
    assert _substitute_blueprint(OPERATING_MODES_BP, _base_operating_mode_inputs())

    minimal_eg = {
        "net_export_price_sensor": "sensor.electricity_export_price",
        "feed_in_limit_switch": "switch.sg10rt_feed_in_limit_mode",
        "feed_in_limit_number": "number.sg10rt_feed_in_limit",
    }
    assert _substitute_blueprint(EXPORT_GUARD_BP, minimal_eg)


@pytest.mark.asyncio
async def test_operating_modes_minimal_inputs_and_single_phase_fuse(
    hass: HomeAssistant,
) -> None:
    """Omitting optional entities works and applies 1-phase fuse throttling."""
    minimal = {
        "operating_mode_select": "input_select.battery_operating_mode",
        "ems_mode_select": "select.ems_mode",
        "forced_mode_select": "select.battery_forced_charge_discharge",
        "forced_power_number": "number.battery_forced_charge_discharge_power",
        "battery_level_sensor": "sensor.battery_level",
        "load_power_sensor": "sensor.load_power",
        "meter_phase_a_power_sensor": "sensor.meter_active_power",
    }
    select_calls = _record_service(hass, "select", "select_option")
    number_calls = _record_service(hass, "number", "set_value")
    hass.states.async_set("input_select.battery_operating_mode", "Backup charge (100%)")
    hass.states.async_set("select.ems_mode", "self_consumption")
    hass.states.async_set("select.battery_forced_charge_discharge", "stop")
    hass.states.async_set(
        "number.battery_forced_charge_discharge_power", "0", {"min": 0, "max": 6000}
    )
    hass.states.async_set("sensor.battery_level", "40")
    hass.states.async_set("sensor.load_power", "1500")
    hass.states.async_set("sensor.meter_active_power", "1500")

    auto_id = await _setup_blueprint_automation(
        hass, OPERATING_MODES_BP, minimal, "om_min"
    )
    await _trigger_automation(hass, auto_id)

    # 1-phase 16 A * 230 V * 0.90 = 3312 W; minus 1500 W house load = 1812 W -> 1800 W
    assert number_calls == [
        {"entity_id": ["number.battery_forced_charge_discharge_power"], "value": 1800.0}
    ]
    assert select_calls == [
        {"entity_id": ["select.ems_mode"], "option": "forced"},
        {"entity_id": ["select.battery_forced_charge_discharge"], "option": "charge"},
    ]


@pytest.mark.asyncio
async def test_block_aware_pacing_ignores_evening_slots_across_gap(
    hass: HomeAssistant,
) -> None:
    """Evening slots past a >=180 min gap never slow down morning charging."""
    select_calls = _record_service(hass, "select", "select_option")
    number_calls = _record_service(hass, "number", "set_value")
    _seed_operating_mode_states(
        hass,
        **{"binary_sensor.battery_charge_request": "on"},
    )
    auto_id = await _setup_blueprint_automation(
        hass, OPERATING_MODES_BP, _base_operating_mode_inputs(), "om_block"
    )
    await _trigger_automation(hass, auto_id)

    # 4 morning slots (04:15..05:00 = 1.0 h); 21.7% * 0.265 / 0.95 = 6.053 kWh -> 6100 W
    # (Without block awareness, 8 slots = 2.0 h would have under-charged at 3100 W.)
    assert number_calls == [
        {
            "entity_id": ["number.sh10rt_battery_forced_charge_discharge_power"],
            "value": 6100.0,
        }
    ]
    assert select_calls == [
        {"entity_id": ["select.sh10rt_ems_mode"], "option": "forced"},
        {
            "entity_id": ["select.sh10rt_battery_forced_charge_discharge"],
            "option": "charge",
        },
    ]


@pytest.mark.asyncio
async def test_three_phase_fuse_throttling_and_saturation_pause(
    hass: HomeAssistant,
) -> None:
    """Asymmetric phase house load throttles charging and pauses when saturated."""
    select_calls = _record_service(hass, "select", "select_option")
    number_calls = _record_service(hass, "number", "set_value")
    # Inverter charging 3000 W (1000 W/phase); Phase A has 2400 W house -> 3400 W meter
    _seed_operating_mode_states(
        hass,
        **{
            "input_select.battery_operating_mode": "Backup charge (100%)",
            "select.sh10rt_ems_mode": "forced",
            "select.sh10rt_battery_forced_charge_discharge": "charge",
            "number.sh10rt_battery_forced_charge_discharge_power": "4000",
            "sensor.sh10rt_load_power": "2800",
            "sensor.sh10rt_meter_phase_a_active_power": "3400",
            "sensor.sh10rt_meter_phase_b_active_power": "1200",
            "sensor.sh10rt_meter_phase_c_active_power": "1200",
        },
    )
    auto_id = await _setup_blueprint_automation(
        hass, OPERATING_MODES_BP, _base_operating_mode_inputs(), "om_fuse"
    )
    await _trigger_automation(hass, auto_id)

    # inv = (5800 - 2800) / 3 = 1000 W/phase -> house_A = 2400 W
    # cap = 3 * (16 * 230 * 0.90 - 2400) = 3 * 912 = 2736 W -> floor 100 W = 2700 W
    assert number_calls == [
        {
            "entity_id": ["number.sh10rt_battery_forced_charge_discharge_power"],
            "value": 2700.0,
        }
    ]
    assert select_calls == []

    # Phase A jumps to 3200 W house load -> 112 W/phase -> cap 336 W < 500 W pause
    number_calls.clear()
    hass.states.async_set("sensor.sh10rt_load_power", "3600")
    hass.states.async_set("sensor.sh10rt_meter_phase_a_active_power", "4200")
    await _trigger_automation(hass, auto_id)

    assert number_calls == []
    assert select_calls == [
        {
            "entity_id": ["select.sh10rt_battery_forced_charge_discharge"],
            "option": "stop",
        },
        {"entity_id": ["select.sh10rt_ems_mode"], "option": "self_consumption"},
    ]


@pytest.mark.asyncio
async def test_all_five_modes_precedence_taper_and_safety_guards(
    hass: HomeAssistant,
) -> None:
    """Verify Hold, Auto precedence, Backup taper, Manual, and safety guards."""
    select_calls = _record_service(hass, "select", "select_option")
    number_calls = _record_service(hass, "number", "set_value")
    _seed_operating_mode_states(hass)
    auto_id = await _setup_blueprint_automation(
        hass, OPERATING_MODES_BP, _base_operating_mode_inputs(), "om_modes"
    )

    # 1. Hold mode -> forced + stop (bypass), never touches max_discharging_power
    hass.states.async_set("input_select.battery_operating_mode", "Hold")
    await hass.async_block_till_done()
    assert select_calls == [
        {"entity_id": ["select.sh10rt_ems_mode"], "option": "forced"}
    ]
    assert number_calls == []

    # 2. Auto + hold_request -> forced + stop
    select_calls.clear()
    hass.states.async_set("select.sh10rt_ems_mode", "self_consumption")
    hass.states.async_set("input_select.battery_operating_mode", "Auto")
    await hass.async_block_till_done()
    select_calls.clear()
    hass.states.async_set("binary_sensor.battery_hold_request", "on")
    await hass.async_block_till_done()
    assert select_calls == [
        {"entity_id": ["select.sh10rt_ems_mode"], "option": "forced"}
    ]

    # 3. Auto + sell request -> clamps to battery_max_discharging_power (6000 W)
    select_calls.clear()
    number_calls.clear()
    hass.states.async_set("select.sh10rt_ems_mode", "self_consumption")
    hass.states.async_set("select.sh10rt_battery_forced_charge_discharge", "stop")
    hass.states.async_set("binary_sensor.battery_sell_request", "on")
    await hass.async_block_till_done()
    assert number_calls == [
        {
            "entity_id": ["number.sh10rt_battery_forced_charge_discharge_power"],
            "value": 6000.0,
        }
    ]
    assert select_calls == [
        {"entity_id": ["select.sh10rt_ems_mode"], "option": "forced"},
        {
            "entity_id": ["select.sh10rt_battery_forced_charge_discharge"],
            "option": "discharge",
        },
    ]

    # 4. Charge takes precedence over simultaneous sell request
    select_calls.clear()
    number_calls.clear()
    hass.states.async_set("select.sh10rt_ems_mode", "forced")
    hass.states.async_set("select.sh10rt_battery_forced_charge_discharge", "discharge")
    hass.states.async_set("number.sh10rt_battery_forced_charge_discharge_power", "6000")
    hass.states.async_set("binary_sensor.battery_charge_request", "on")
    await hass.async_block_till_done()
    assert select_calls == [
        {
            "entity_id": ["select.sh10rt_battery_forced_charge_discharge"],
            "option": "charge",
        }
    ]

    # 5. Backup charge tapers to min_charge_power (1500 W) at SoC >= 99.5%
    select_calls.clear()
    number_calls.clear()
    hass.states.async_set("sensor.sh10rt_battery_level", "99.6")
    hass.states.async_set("select.sh10rt_ems_mode", "forced")
    hass.states.async_set("select.sh10rt_battery_forced_charge_discharge", "charge")
    hass.states.async_set("number.sh10rt_battery_forced_charge_discharge_power", "8500")
    hass.states.async_set("input_select.battery_operating_mode", "Backup charge (100%)")
    await hass.async_block_till_done()
    assert number_calls == [
        {
            "entity_id": ["number.sh10rt_battery_forced_charge_discharge_power"],
            "value": 1500.0,
        }
    ]
    assert select_calls == []

    # 6. Self-consumption overrides active charge/sell requests
    select_calls.clear()
    number_calls.clear()
    hass.states.async_set("input_select.battery_operating_mode", "Self-consumption")
    await hass.async_block_till_done()
    assert select_calls == [
        {
            "entity_id": ["select.sh10rt_battery_forced_charge_discharge"],
            "option": "stop",
        },
        {"entity_id": ["select.sh10rt_ems_mode"], "option": "self_consumption"},
    ]

    # 7. Manual mode writes nothing
    select_calls.clear()
    number_calls.clear()
    hass.states.async_set("input_select.battery_operating_mode", "Manual (paused)")
    await hass.async_block_till_done()
    await _trigger_automation(hass, auto_id)
    assert select_calls == []
    assert number_calls == []

    # 8. Active manual override timer writes nothing
    hass.states.async_set("timer.battery_manual_override", "active")
    hass.states.async_set("input_select.battery_operating_mode", "Backup charge (100%)")
    await hass.async_block_till_done()
    assert select_calls == []
    assert number_calls == []

    # 9. External EMS / VPP is never overruled
    hass.states.async_set("select.sh10rt_ems_mode", "external_ems")
    hass.states.async_set("timer.battery_manual_override", "idle")
    await hass.async_block_till_done()
    await _trigger_automation(hass, auto_id)
    assert select_calls == []
    assert number_calls == []


@pytest.mark.asyncio
async def test_midnight_plan_date_fallback_and_localized_labels(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """After midnight before refresh, slots_tomorrow is used; custom labels work."""
    freezer.move_to("2026-12-07 00:00:00+00:00")
    select_calls = _record_service(hass, "select", "select_option")
    number_calls = _record_service(hass, "number", "set_value")
    _seed_operating_mode_states(
        hass,
        **{
            "input_select.battery_operating_mode": "Automaatne (hind)",
            "binary_sensor.battery_charge_request": "on",
            "sensor.sh10rt_battery_level": "60.0",
            "sensor.battery_charge_plan": (
                "4",
                {
                    # yesterday -> triggers slots_tomorrow fallback
                    "plan_date": "2026-12-06",
                    "slots": ["23:00", "23:15", "23:30", "23:45"],
                    "slots_tomorrow": ["00:00", "00:15", "00:30", "00:45"],
                },
            ),
        },
    )
    inputs = _base_operating_mode_inputs(
        mode_auto_option="Automaatne (hind)",
        mode_self_consumption_option="Ainult omatarbimine",
        mode_hold_option="Hoia",
        mode_backup_charge_option="Varutoide (lae 100%)",
        mode_manual_option="Käsitsi (automaatika pausil)",
    )
    auto_id = await _setup_blueprint_automation(
        hass, OPERATING_MODES_BP, inputs, "om_i18n"
    )
    await _trigger_automation(hass, auto_id)

    # 40% * 0.265 / 0.95 = 11.158 kWh over 1.0 h -> clamped to max charge power 8500 W
    assert number_calls == [
        {
            "entity_id": ["number.sh10rt_battery_forced_charge_discharge_power"],
            "value": 8500.0,
        }
    ]
    assert select_calls == [
        {"entity_id": ["select.sh10rt_ems_mode"], "option": "forced"},
        {
            "entity_id": ["select.sh10rt_battery_forced_charge_discharge"],
            "option": "charge",
        },
    ]


@pytest.mark.asyncio
async def test_export_price_guard_curtails_restores_and_respects_guards(
    hass: HomeAssistant,
) -> None:
    """Export Price Guard curtails at/below threshold and restores on recovery."""
    switch_on_calls = _record_service(hass, "switch", "turn_on")
    switch_off_calls = _record_service(hass, "switch", "turn_off")
    number_calls = _record_service(hass, "number", "set_value")

    hass.states.async_set("sensor.electricity_export_price", "0.05")
    hass.states.async_set("input_number.min_export_price", "0.01")
    hass.states.async_set("switch.sh10rt_feed_in_limit_mode", "off")
    hass.states.async_set(
        "number.sh10rt_feed_in_limit", "10000", {"min": 0, "max": 10000}
    )
    hass.states.async_set("select.sh10rt_ems_mode", "self_consumption")

    inputs = {
        "net_export_price_sensor": "sensor.electricity_export_price",
        "min_export_price_entity": "input_number.min_export_price",
        "feed_in_limit_switch": "switch.sh10rt_feed_in_limit_mode",
        "feed_in_limit_number": "number.sh10rt_feed_in_limit",
        "ems_mode_select": "select.sh10rt_ems_mode",
    }
    await _setup_blueprint_automation(hass, EXPORT_GUARD_BP, inputs, "eg_test")

    # Price drops to negative -> turn switch on and write 0 W
    hass.states.async_set("sensor.electricity_export_price", "-0.02")
    await hass.async_block_till_done()
    assert switch_on_calls == [{"entity_id": ["switch.sh10rt_feed_in_limit_mode"]}]
    assert number_calls == [
        {"entity_id": ["number.sh10rt_feed_in_limit"], "value": 0.0}
    ]
    assert switch_off_calls == []

    # Reflect inverter state (number then switch), then price unavailable -> no writes
    hass.states.async_set("number.sh10rt_feed_in_limit", "0", {"min": 0, "max": 10000})
    hass.states.async_set("switch.sh10rt_feed_in_limit_mode", "on")
    await hass.async_block_till_done()
    switch_on_calls.clear()
    number_calls.clear()

    hass.states.async_set("sensor.electricity_export_price", "unavailable")
    await hass.async_block_till_done()
    assert switch_on_calls == []
    assert number_calls == []

    # Price recovers above threshold -> restores inverter max (10000 W), switch stays on
    hass.states.async_set("sensor.electricity_export_price", "0.08")
    await hass.async_block_till_done()
    assert switch_on_calls == []
    assert switch_off_calls == []
    assert number_calls == [
        {"entity_id": ["number.sh10rt_feed_in_limit"], "value": 10000.0}
    ]

    # External EMS blocks writes on hybrid inverter
    number_calls.clear()
    hass.states.async_set(
        "number.sh10rt_feed_in_limit", "10000", {"min": 0, "max": 10000}
    )
    hass.states.async_set("select.sh10rt_ems_mode", "external_ems")
    hass.states.async_set("sensor.electricity_export_price", "-0.05")
    await hass.async_block_till_done()
    assert number_calls == []


@pytest.mark.asyncio
async def test_export_price_guard_string_inverter_disable_switch(
    hass: HomeAssistant,
) -> None:
    """String (SG) inverters with no EMS entity can turn limit switch off when OK."""
    switch_on_calls = _record_service(hass, "switch", "turn_on")
    switch_off_calls = _record_service(hass, "switch", "turn_off")
    number_calls = _record_service(hass, "number", "set_value")

    hass.states.async_set("sensor.electricity_export_price", "0.05")
    hass.states.async_set("switch.sg10rt_feed_in_limit_mode", "on")
    hass.states.async_set("number.sg10rt_feed_in_limit", "0", {"min": 0, "max": 10000})

    inputs_off = {
        "net_export_price_sensor": "sensor.electricity_export_price",
        "min_export_price_default": 0.0,
        "feed_in_limit_switch": "switch.sg10rt_feed_in_limit_mode",
        "feed_in_limit_number": "number.sg10rt_feed_in_limit",
        "disable_limit_switch_when_profitable": True,
    }
    auto_off = await _setup_blueprint_automation(
        hass, EXPORT_GUARD_BP, inputs_off, "eg_sg_off"
    )
    await _trigger_automation(hass, auto_off)

    assert switch_on_calls == []
    assert number_calls == []
    assert switch_off_calls == [{"entity_id": ["switch.sg10rt_feed_in_limit_mode"]}]


@pytest.mark.asyncio
async def test_export_price_guard_contracted_normal_cap(
    hass: HomeAssistant,
) -> None:
    """Custom normal_export_limit_watts restores a contracted cap below max."""
    switch_off_calls = _record_service(hass, "switch", "turn_off")
    number_calls = _record_service(hass, "number", "set_value")

    hass.states.async_set("sensor.electricity_export_price", "0.05")
    hass.states.async_set("switch.sg10rt_feed_in_limit_mode", "on")
    hass.states.async_set("number.sg10rt_feed_in_limit", "0", {"min": 0, "max": 10000})

    inputs_cap = {
        "net_export_price_sensor": "sensor.electricity_export_price",
        "min_export_price_default": 0.0,
        "feed_in_limit_switch": "switch.sg10rt_feed_in_limit_mode",
        "feed_in_limit_number": "number.sg10rt_feed_in_limit",
        "normal_export_limit_watts": 6000,
    }
    auto_cap = await _setup_blueprint_automation(
        hass, EXPORT_GUARD_BP, inputs_cap, "eg_sg_cap"
    )
    await _trigger_automation(hass, auto_cap)

    assert switch_off_calls == []
    assert number_calls == [
        {"entity_id": ["number.sg10rt_feed_in_limit"], "value": 6000.0}
    ]
