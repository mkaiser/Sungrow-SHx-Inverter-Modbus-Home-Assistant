"""`doc/emhass/forecast.yaml` hands EMHASS the sun Home Assistant already has.

Rendered by Home Assistant's own template engine: the list starts at the running
half hour, is 0 where the source names no sun, and is not sent at all where the
source knows nothing of tomorrow.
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

FILE = Path(__file__).resolve().parents[1] / "doc" / "emhass" / "forecast.yaml"
ZONE = ZoneInfo("Europe/Berlin")
NOON = datetime(2026, 6, 20, 12, 40, tzinfo=ZONE)
MIDNIGHT = NOON.replace(hour=0, minute=0)


@pytest.fixture(autouse=True)
async def berlin(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Make it a June day in Berlin, twenty to one."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(NOON)


def _runtime(hass: HomeAssistant, script: str, **variables: Any) -> dict[str, Any]:
    """Render the `runtime` a script of the file gives to `script.emhass_plan`."""
    steps = yaml.safe_load(FILE.read_text(encoding="utf-8"))["script"][script]
    found = Template(steps["sequence"][-1]["data"]["runtime"], hass).async_render(
        variables
    )
    assert isinstance(found, dict)
    return found


def _sunny(days: int) -> list[datetime]:
    """Every hour from 6 to 20 of the next `days` days."""
    return [
        MIDNIGHT + timedelta(days=day, hours=hour)
        for day in range(days)
        for hour in range(6, 21)
    ]


def test_forecast_solar_fills_the_next_day_and_the_night_is_zero(
    hass: HomeAssistant,
) -> None:
    sun = {"wh_period": {at.isoformat(): at.hour * 100 for at in _sunny(2)}}
    plan = _runtime(hass, "emhass_plan_forecast_solar", sun=sun)["pv_power_forecast"]

    assert len(plan) == 48
    assert plan[:3] == [1200, 1300, 1300]  # 12:30, 13:00, 13:30
    assert plan[16:18] == [2000, 0]  # 20:30, 21:00
    assert set(plan[17:35]) == {0}  # until 05:30
    assert plan[35] == 600
    assert plan[-1] == 1200  # 12:00 tomorrow


@pytest.mark.parametrize(
    "sun", [None, {}, {"wh_period": {at.isoformat(): 500 for at in _sunny(1)}}]
)
def test_no_forecast_for_tomorrow_is_not_a_day_without_sun(
    hass: HomeAssistant, sun: dict[str, Any] | None
) -> None:
    assert _runtime(hass, "emhass_plan_forecast_solar", sun=sun) == {}


def _solcast(hass: HomeAssistant, days: tuple[str, ...]) -> None:
    for number, day in enumerate(days):
        hass.states.async_set(
            f"sensor.solcast_pv_forecast_forecast_{day}",
            "20",
            {
                "detailedForecast": [
                    {
                        "period_start": at,
                        "pv_estimate": 0.25 if 6 <= at.hour < 21 else 0.0,
                        "pv_estimate10": 0.1 if 6 <= at.hour < 21 else 0.0,
                    }
                    for half in range(48)
                    if (at := MIDNIGHT + timedelta(days=number, minutes=half * 30))
                ]
            },
        )


def test_solcast_goes_as_watts_with_its_poor_day(hass: HomeAssistant) -> None:
    _solcast(hass, ("today", "tomorrow"))
    sent = _runtime(hass, "emhass_plan_solcast")

    assert len(sent["pv_power_forecast"]) == len(sent["pv_power_forecast_p10"]) == 48
    assert sent["pv_power_forecast"][0] == 250
    assert sent["pv_power_forecast_p10"][0] == 100
    assert sent["pv_power_forecast"][17] == 0  # 21:00
    assert 0 <= sent["weather_forecast_pv_quantile_bias"] <= 1


def test_solcast_without_tomorrow_sends_nothing(hass: HomeAssistant) -> None:
    _solcast(hass, ("today",))
    assert _runtime(hass, "emhass_plan_solcast") == {}
