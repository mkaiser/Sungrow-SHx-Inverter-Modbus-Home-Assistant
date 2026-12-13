"""The diagnosis actions take every device, as each device's own button does.

`run_capability_test` and `run_diagnosis` were an inverter's alone; a script
can now start a wallbox's and an iHomeManager's own test too (a Site's is
`test_site.py`'s). What stays refused: a test where the device has none (a
Logger), forced startup anywhere but on a hybrid inverter, and starting or
stopping anything that is not an inverter.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    DOMAIN,
    KIND_IHOMEMANAGER,
    KIND_LOGGER,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr

from .test_wallbox_entry import _setup_with, _testable
from .unit_247_helpers import setup_unit_247


def _device_id(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    return dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)[0].id


async def _call(
    hass: HomeAssistant, entry: MockConfigEntry, action: str, **data: Any
) -> None:
    await hass.services.async_call(
        DOMAIN,
        action,
        {"device_id": _device_id(hass, entry), **data},
        blocking=True,
    )


async def test_the_action_runs_an_ihomemanager_s_own_test(
    hass: HomeAssistant,
) -> None:
    entry = await setup_unit_247(hass, KIND_IHOMEMANAGER)
    runner = entry.runtime_data.diagnosis
    with patch.object(runner, "async_start", return_value=True) as start:
        await _call(hass, entry, "run_capability_test")
    start.assert_called_once_with(capability_test=True, forced_startup=False)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_the_action_runs_a_wallbox_s_own_test(hass: HomeAssistant) -> None:
    entry = await _setup_with(hass, _testable(charging=False))
    runner = entry.runtime_data.diagnosis
    with patch.object(runner, "async_start", return_value=True) as start:
        await _call(hass, entry, "run_capability_test")
    start.assert_called_once_with(capability_test=True, forced_startup=False)
    assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize("kind", [KIND_IHOMEMANAGER, KIND_LOGGER])
async def test_the_read_only_action_reads_every_device(
    hass: HomeAssistant, kind: str
) -> None:
    entry = await setup_unit_247(hass, kind)
    runner = entry.runtime_data.diagnosis
    with patch.object(runner, "async_start", return_value=True) as start:
        await _call(hass, entry, "run_diagnosis")
    start.assert_called_once_with()
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_logger_has_no_test_to_run(hass: HomeAssistant) -> None:
    entry = await setup_unit_247(hass, KIND_LOGGER)
    with pytest.raises(ServiceValidationError) as refused:
        await _call(hass, entry, "run_capability_test")
    assert refused.value.translation_key == "no_capability_test"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_forced_startup_is_a_hybrid_s_alone(hass: HomeAssistant) -> None:
    entry = await setup_unit_247(hass, KIND_IHOMEMANAGER)
    runner = entry.runtime_data.diagnosis
    with (
        patch.object(runner, "async_start", return_value=True) as start,
        pytest.raises(ServiceValidationError) as refused,
    ):
        await _call(hass, entry, "run_capability_test", forced_startup=True)
    assert refused.value.translation_key == "forced_startup_hybrid_only"
    start.assert_not_called()
    assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize("action", ["start_inverter", "stop_inverter"])
async def test_starting_and_stopping_stay_an_inverter_s(
    hass: HomeAssistant, action: str
) -> None:
    entry = await setup_unit_247(hass, KIND_IHOMEMANAGER)
    with pytest.raises(ServiceValidationError) as refused:
        await _call(hass, entry, action)
    assert refused.value.translation_key == "not_on_wallbox"
    assert await hass.config_entries.async_unload(entry.entry_id)
