"""`doc/emhass/package.yaml` and `wallbox.yaml`: what they hand EMHASS and the devices.

Rendered by Home Assistant's own template engine: the prices from the dashboard
or a price sensor, the hours the car still needs, and the current it gets.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
import pytest
import yaml

from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template

FOLDER = Path(__file__).resolve().parents[1] / "doc" / "emhass"
ZONE = ZoneInfo("Europe/Berlin")
NOW = datetime(2026, 12, 20, 18, 40, tzinfo=ZONE)
SLOT = NOW.replace(minute=30)


class _Loader(yaml.SafeLoader):
    """Home Assistant's YAML as far as the files use it."""


_Loader.add_constructor("!secret", lambda loader, node: f"<{node.value}>")


def _load(name: str) -> dict[str, Any]:
    with (FOLDER / name).open(encoding="utf-8") as file:
        loaded = yaml.load(file, Loader=_Loader)
    assert isinstance(loaded, dict)
    return loaded


PACKAGE = _load("package.yaml")
PLAN = PACKAGE["script"]["emhass_plan"]
BODY = next(
    s for s in PLAN["sequence"] if s.get("action") == "rest_command.emhass_mpc"
)["data"]["body"]


@pytest.fixture(autouse=True)
async def berlin(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Twenty to seven on a December evening in Berlin, a fixed tariff set."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(NOW)
    hass.states.async_set("input_number.emhass_price_import", "0.3")
    hass.states.async_set("input_number.emhass_price_feedin", "0.07")
    hass.states.async_set("input_select.emhass_price_source", "fixed")
    hass.states.async_set("sensor.DEVICE_battery_level", "50")


def _render(hass: HomeAssistant, template: str, **variables: Any) -> Any:
    return Template(template, hass).async_render(variables)


def _prices(hass: HomeAssistant, scale: float = 1) -> Any:
    return _render(hass, PLAN["variables"]["prices"], price_scale=scale)


def _price_sensor(hass: HomeAssistant, prices: list[Any]) -> None:
    hass.states.async_set("input_select.emhass_price_source", "sensor")
    hass.states.async_set("input_text.emhass_price_sensor", "sensor.prices")
    hass.states.async_set("input_text.emhass_price_attribute", "today")
    hass.states.async_set("sensor.prices", "0.3", {"today": prices})


def test_both_files_are_yaml_home_assistant_reads() -> None:
    assert set(_load("wallbox.yaml")) == {
        "input_boolean",
        "input_number",
        "template",
        "automation",
    }
    assert "emhass_control_battery" in _load("package.yaml")["input_boolean"]


def test_a_fixed_price_is_48_times_the_dashboard_value(hass: HomeAssistant) -> None:
    assert _prices(hass) == [0.3] * 48


def test_the_source_emhass_passes_no_prices(hass: HomeAssistant) -> None:
    hass.states.async_set("input_select.emhass_price_source", "emhass")
    body = _render(hass, BODY, prices=_prices(hass), hours=None)
    assert "load_cost_forecast" not in body
    assert "prod_price_forecast" not in body


def test_hourly_prices_with_starts_fill_both_half_hours(hass: HomeAssistant) -> None:
    hours = [SLOT.replace(minute=0) + timedelta(hours=h) for h in range(30)]
    _price_sensor(
        hass, [{"start": at.isoformat(), "total": 20 + at.hour} for at in hours]
    )
    prices = _prices(hass, scale=0.01)
    assert len(prices) == 48
    assert prices[:3] == [0.38, 0.39, 0.39]


def test_prices_that_end_early_repeat_the_last_one(hass: HomeAssistant) -> None:
    hours = [SLOT.replace(minute=0) + timedelta(hours=h) for h in range(8)]
    _price_sensor(hass, [{"startsAt": at.isoformat(), "price": 0.25} for at in hours])
    prices = _prices(hass)
    assert prices == [0.25] * 48


def test_too_few_prices_fall_back_to_the_fixed_one(hass: HomeAssistant) -> None:
    _price_sensor(hass, [0.1, 0.2, 0.3])
    assert _prices(hass) == [0.3] * 48


def test_a_list_of_numbers_is_half_hours_from_now(hass: HomeAssistant) -> None:
    _price_sensor(hass, [i / 100 for i in range(60)])
    assert _prices(hass) == [i / 100 for i in range(48)]


def test_the_body_carries_prices_hours_and_the_runtime(hass: HomeAssistant) -> None:
    body = _render(
        hass,
        BODY,
        prices=[0.3] * 48,
        hours=[1.0],
        runtime={"pv_power_forecast": [0] * 48},
    )
    assert body["soc_init"] == 0.5
    assert body["load_cost_forecast"] == [0.3] * 48
    assert body["prod_price_forecast"] == [0.07] * 48
    assert body["operating_hours_of_each_deferrable_load"] == [1.0]
    assert body["pv_power_forecast"] == [0] * 48


def test_the_car_needs_its_energy_at_full_power(hass: HomeAssistant) -> None:
    hours = next(
        s
        for s in _load("wallbox.yaml")["template"][0]["sensor"]
        if s["unique_id"] == "emhass_deferrable_hours"
    )["attributes"]["hours"]
    hass.states.async_set("input_number.emhass_car_energy", "22")
    assert _render(hass, hours) == [2.0]


@pytest.mark.parametrize(
    ("planned", "want", "amps"),
    [(11000, "on", 15), (4140, "on", 6), (4000, "off", 6), (30000, "on", 16)],
)
def test_the_car_gets_whole_amperes_and_stops_below_6(
    hass: HomeAssistant, planned: float, want: str, amps: int
) -> None:
    car = next(
        a for a in _load("wallbox.yaml")["automation"] if a["id"] == "emhass_apply_car"
    )["variables"]
    hass.states.async_set(
        "number.DEVICE_wallbox_user_defined_current", "6", {"max": 16}
    )
    assert (
        _render(
            hass, car["amps"], planned=planned, current_entity=car["current_entity"]
        )
        == amps
    )
    assert _render(hass, car["want"], planned=planned) == want


def _battery_action(hass: HomeAssistant, source: str) -> str:
    """Render the action for a plan that holds the battery while the house buys."""
    template = next(
        s
        for block in PACKAGE["template"]
        for s in block.get("sensor", [])
        if s["unique_id"] == "emhass_battery_action"
    )["state"]
    hass.states.async_set("input_select.emhass_price_source", source)
    hass.states.async_set("input_boolean.emhass_control_battery", "on")
    hass.states.async_set("sensor.p_batt_forecast", "0")
    hass.states.async_set("sensor.p_grid_forecast", "602")
    hass.states.async_set("sensor.optim_status", "Optimal")
    hass.states.async_set(
        "input_datetime.emhass_last_plan", "", {"timestamp": NOW.timestamp() - 60}
    )
    return str(_render(hass, template)).strip()


def test_one_fixed_price_never_holds_the_battery(hass: HomeAssistant) -> None:
    assert _battery_action(hass, "fixed") == "self_consumption"


def test_a_changing_price_may_hold_it(hass: HomeAssistant) -> None:
    assert _battery_action(hass, "sensor") == "limit"


def test_no_plan_before_the_tariff_is_set(hass: HomeAssistant) -> None:
    guard = PLAN["sequence"][1]["condition"]
    hass.states.async_set("input_number.emhass_price_import", "0")
    assert _render(hass, guard) is False
    hass.states.async_set("input_select.emhass_price_source", "emhass")
    assert _render(hass, guard) is True
