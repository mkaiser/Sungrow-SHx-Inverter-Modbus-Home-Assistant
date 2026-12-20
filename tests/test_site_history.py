"""What the recorder keeps when a corrected sensor becomes the Site's.

History and statistics hang on the entity id. `test_site_retrofit.py` holds the
ids; this holds that the recorder sees one series across the move.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from pytest_homeassistant.components.recorder.common import (
    async_recorder_block_till_done,
    async_wait_recording_done,
)
from pytest_homeassistant.typing import RecorderInstanceContextManager

from custom_components.sungrow_modbus.const import CONF_EXTERNAL_SOURCES
from homeassistant.components.recorder import Recorder
from homeassistant.components.recorder.history import state_changes_during_period
from homeassistant.components.recorder.statistics import list_statistic_ids
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from .test_site import House, house  # noqa: F401
from .test_site_retrofit import ALONE, CORRECTED, OWNER


@pytest.fixture
async def mock_recorder_before_hass(
    async_test_recorder: RecorderInstanceContextManager,
) -> None:
    """Start the recorder before hass, as recorder tests must."""


@pytest.fixture(autouse=True)
async def recorder(hass: HomeAssistant, recorder_mock: Recorder) -> None:
    """Have a recorder to hold the states."""
    await async_setup_component(hass, "sensor", {})
    await async_recorder_block_till_done(hass)


async def test_the_series_goes_on_under_its_id(house: House) -> None:  # noqa: F811
    hass = house.hass
    start = dt_util.utcnow() - timedelta(minutes=1)
    hass.states.async_set("sensor.other", "100", {"unit_of_measurement": "W"})
    await house.add(OWNER, **{CONF_EXTERNAL_SOURCES: ["sensor.other"]})
    await async_wait_recording_done(hass)

    hass.states.async_set("sensor.other", "250", {"unit_of_measurement": "W"})
    site = await house.site(ALONE)
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    await hass.config_entries.async_remove(site.entry_id)
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)

    states = state_changes_during_period(hass, start, None, CORRECTED)[CORRECTED]
    read = [float(s.state) for s in states if s.state not in ("unavailable", "unknown")]
    # -1600 W of its own and 100 W, then 250 W: on the Site, and back again.
    assert read[0] == -1500
    assert set(read[1:]) == {-1350}
    (series,) = (
        one
        for one in await hass.async_add_executor_job(list_statistic_ids, hass)
        if one["statistic_id"] == CORRECTED
    )
    assert series["statistics_unit_of_measurement"] == "W"
