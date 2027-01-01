"""An inverter entry set up for the capability test in Home Assistant."""

from __future__ import annotations

import asyncio
from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_CAPABILITY_TEST_EXPORT,
    CONF_CAPABILITY_TEST_PV_CUT,
    CONF_CAPABILITY_TEST_RESTART,
    CONF_DIAGNOSIS_OTHER_INVERTER,
    CONF_DIAGNOSIS_PROXY,
    CONF_DIAGNOSIS_TRANSPORT,
    CONF_MODE,
    DOMAIN,
    MODE_DIAGNOSTICS,
)
from homeassistant.core import HomeAssistant

from .conftest import SERIAL
from .flow_helpers import ENTRY_DATA

#: The capability test's permissions, each switched off.
REFUSED: dict[str, bool] = {
    CONF_CAPABILITY_TEST_RESTART: False,
    CONF_CAPABILITY_TEST_EXPORT: False,
    CONF_CAPABILITY_TEST_PV_CUT: False,
}


#: The three questions an extended run is refused without (`testimony.py`).
#: Answered here, so that every test below is about the capability test
#: rather than about the options form.
ANSWERED: dict[str, str] = {
    CONF_DIAGNOSIS_TRANSPORT: "direct_lan",
    CONF_DIAGNOSIS_PROXY: "no",
    CONF_DIAGNOSIS_OTHER_INVERTER: "no",
}


async def setup_capability_entry(
    hass: HomeAssistant, unit: MockModbusUnit, **options: Any
) -> MockConfigEntry:
    # Every permission refused unless the test grants it: they default to on,
    # and a restart nobody asked for costs a test its whole deadline.
    options = {**REFUSED, **ANSWERED, **options}
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, CONF_MODE: MODE_DIAGNOSTICS},
        options=options,
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def async_run_shutdown_jobs(hass: HomeAssistant, timeout: float = 10.0) -> None:
    """Run Home Assistant's shutdown jobs and wait for them, as its stop does first.

    Stage 1 of `HomeAssistant.async_stop`: every job at once, before core
    closes a connection or cancels a background task, so the link is still
    open while they run. Core gives them 20 s together; a test waits
    `timeout` and fails on a job that would have run past it.
    """
    tasks = [
        task
        for job in list(hass._shutdown_jobs)
        if (task := hass.async_run_hass_job(job.job, *job.args)) is not None
    ]
    if tasks:
        await asyncio.wait_for(asyncio.gather(*tasks), timeout)
