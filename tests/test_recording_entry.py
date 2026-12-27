"""A recording on a real entry: switched on, sampled, dumped, handed over, cleared.

An SG and a Logger, because they are the two ends: an SG has coordinators to
sample, a Logger has none and records its readings from its dump. The words
are the fixtures of `test_string_inverter_entities.py` and
`test_unit_247_entry.py`; a simulator cannot produce a finding, so these check
the wiring only.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from pytest_homeassistant.common import mock_restore_cache

from custom_components.sungrow_modbus import recording as runner_module
from custom_components.sungrow_modbus.const import KIND_LOGGER
from custom_components.sungrow_modbus.diagnostics import (
    async_get_config_entry_diagnostics,
)
from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant, State
from sungrow_modbus import recording

from .conftest import SERIAL, encode_string
from .sg_helpers import setup_sg as setup_sg, sg_unit
from .unit_247_helpers import GAP_TEXT, setup_unit_247 as setup_247

SG_SWITCH = "switch.sg5_0rs_diagnosis_record"


@pytest.fixture(autouse=True)
def _a_config_folder_of_its_own(hass: HomeAssistant, tmp_path: Path) -> None:
    """Record into this test's own folder.

    A recording is a plain file under `.storage`, which the mocked storage
    does not cover, and Home Assistant's test config is one folder for every
    worker: cleared after one test, it took a parallel test's file with it.
    """
    hass.config.config_dir = str(tmp_path)


SG_CLEAR = "button.sg5_0rs_diagnosis_recording_clear"


def _records(runner) -> list[dict]:
    return [json.loads(line) for line in runner.path.read_text().splitlines()]


async def _press(hass: HomeAssistant, service: str, entity_id: str) -> None:
    domain = entity_id.split(".")[0]
    await hass.services.async_call(
        domain, service, {"entity_id": entity_id}, blocking=True
    )
    await hass.async_block_till_done()


async def test_an_sg_records_readings_and_words_without_its_serial(
    hass: HomeAssistant,
) -> None:
    entry = await setup_sg(hass)
    runner = entry.runtime_data.recording
    assert hass.states.get(SG_SWITCH).state == "off"
    assert not runner.path.exists()

    await _press(hass, "turn_on", SG_SWITCH)
    assert hass.states.get(SG_SWITCH).state == "on"
    await runner._async_dump()

    records = _records(runner)
    assert records[0]["start"]["device"] == "string_inverter"
    full = next(r["full"] for r in records if isinstance(r.get("full"), dict))
    assert full["inverter.mppt1_voltage"] == 360.1
    assert not any("serial" in name for name in full)
    dump = next(r["dump"] for r in records if "dump" in r)
    # The serial's words, masked by the package and by the word guard.
    serial_words = encode_string(SERIAL, 10)
    assert all(dump["input"].get(str(4989 + i)) is None for i in range(10))
    assert not any(
        [dump["input"].get(str(a + i)) for i in range(len(serial_words))]
        == serial_words
        for a in range(4900, 5300)
    )
    assert SERIAL not in runner.path.read_text()

    report = await async_get_config_entry_diagnostics(hass, entry)
    assert report["recording"]["samples"] == 1
    assert report["recording"]["dumps"] == 1

    await _press(hass, "turn_off", SG_SWITCH)
    assert _records(runner)[-1]["stop"] == "stopped by the owner"
    assert hass.states.get(SG_SWITCH).attributes["samples"] == 1

    await _press(hass, "press", SG_CLEAR)
    assert not runner.path.exists()
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_recording_resumes_after_a_restart(hass: HomeAssistant) -> None:
    mock_restore_cache(hass, [State(SG_SWITCH, "on")])
    entry = await setup_sg(hass)
    runner = entry.runtime_data.recording
    assert runner.active
    assert hass.states.get(SG_SWITCH).state == "on"
    assert await hass.config_entries.async_unload(entry.entry_id)

    # Set up again on the same file: the samples before carry on, and a new
    # start record marks the gap; nothing unchanged is written twice.
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sg_unit(),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    resumed = entry.runtime_data.recording
    assert resumed.active
    records = _records(resumed)
    assert sum(1 for r in records if "start" in r) == 2
    assert sum(1 for r in records if isinstance(r.get("full"), dict)) == 1
    assert resumed.attributes()["samples"] == 2
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_the_cap_stops_it_and_says_so(hass: HomeAssistant) -> None:
    entry = await setup_sg(hass)
    runner = entry.runtime_data.recording
    with patch.object(runner_module, "CAP_BYTES", 10):
        await _press(hass, "turn_on", SG_SWITCH)
    assert not runner.active
    assert runner.stopped_why == "the recording reached its size limit"
    notifications = persistent_notification._async_get_or_create_notifications(hass)
    assert f"sungrow_modbus_recording_{entry.entry_id}" in notifications
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_removing_the_entry_deletes_the_recording(hass: HomeAssistant) -> None:
    entry = await setup_sg(hass)
    await _press(hass, "turn_on", SG_SWITCH)
    path = entry.runtime_data.recording.path
    assert path.exists()
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not path.exists()


async def test_a_logger_records_its_readings_from_its_dump(
    hass: HomeAssistant,
) -> None:
    entry = await setup_247(hass, KIND_LOGGER)
    runner = entry.runtime_data.recording
    await _press(hass, "turn_on", "switch.logger_diagnosis_record")
    # No coordinator: the start writes no sample of its own.
    assert not any("full" in r for r in _records(runner))

    await runner._async_dump()
    records = _records(runner)
    full = next(r["full"] for r in records if isinstance(r.get("full"), dict))
    assert full
    dump = next(r["dump"] for r in records if "dump" in r)
    # The text a serial could be, planted in a gap, does not come out.
    gap = [dump["input"].get(str(8039 + i)) for i in range(len(GAP_TEXT))]
    assert gap != GAP_TEXT

    document = recording.document(records)
    assert document["samples"] == 1 and document["dumps"] == 1
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_an_inverter_that_does_not_answer_is_not_sampled(
    hass: HomeAssistant,
) -> None:
    """It keeps its last values, and they are no new reading."""
    entry = await setup_sg(hass)
    runner = entry.runtime_data.recording
    await _press(hass, "turn_on", SG_SWITCH)
    samples = runner.attributes()["samples"]
    assert samples

    for coordinator in entry.runtime_data.string_inverter.values():
        coordinator.last_update_success = False
    await runner._async_sample_tick()
    assert runner.attributes()["samples"] == samples
    assert await hass.config_entries.async_unload(entry.entry_id)
