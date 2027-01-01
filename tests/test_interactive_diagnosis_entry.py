"""An interactive diagnosis step on a real SG entry: started, read, ended, kept.

The words are synthetic; a simulator cannot produce a finding, so these
check the wiring only (`test_interactive_diagnosis.py` checks the verdicts).
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from dataclasses import replace
from itertools import chain, repeat
from typing import Any

from modbus_connection import ModbusExceptionError
import pytest

from custom_components.sungrow_modbus import interactive_diagnosis
from custom_components.sungrow_modbus.diagnostics import (
    async_get_config_entry_diagnostics,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component

from .sg_helpers import setup_sg

STEP = "string_inverter_export_limit"
BEFORE = [0x55, 0, 0, 0, 0, 0]
AFTER = [0xAA, 500, 0, 0, 0, 500]


def _reader(answers: list[list[int] | BaseException]) -> object:
    """Answer in turn, then the last answer again for every later read."""
    queue: Iterator[list[int] | BaseException] = chain(answers, repeat(answers[-1]))

    async def read(space: str, address: int, count: int) -> list[int]:
        answer = next(queue)
        if isinstance(answer, BaseException):
            raise answer
        assert (space, count) == ("holding", 6)
        return answer

    return read


async def _settle() -> None:
    for _ in range(5):
        await asyncio.sleep(0)


async def test_an_sg_runs_keeps_and_hands_over_its_export_limit_step(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    entry = await setup_sg(hass)
    runner = entry.runtime_data.interactive_diagnosis
    view = runner.view()
    assert [(step["id"], step["status"]) for step in view["steps"]] == [
        (STEP, "wanted")
    ]
    assert view["running"] is None
    read = _reader([BEFORE, AFTER])
    monkeypatch.setattr(runner, "_read", lambda: read)

    runner.async_start(STEP, {"limit_kw": 5})
    await _settle()
    assert runner.view()["running"]["samples"][0]["values"]["export_limit_raw"] == 0
    with pytest.raises(interactive_diagnosis.Refused) as refused:
        runner.async_start(STEP, {"limit_kw": 5})
    assert refused.value.translation_key == interactive_diagnosis.STEP_RUNNING

    runner.async_end("done")
    await _settle()
    await hass.async_block_till_done()

    assert runner.run is None
    (result,) = runner.results
    assert result["ended_by"] == "done"
    assert result["typed"] == {"limit_kw": 5.0}
    assert result["verdict"]["limit_unit"] == "0.01 kW"
    assert runner.view()["steps"][0]["status"] == "done"

    report = await async_get_config_entry_diagnostics(hass, entry)
    assert report["interactive_diagnosis"]["steps"] == [result]

    # Kept for the firmware, so a restart reads it back.
    again = interactive_diagnosis.InteractiveDiagnosisRunner(
        hass, entry, runner._device, runner._firmware
    )
    await again.async_load()
    assert again.results == [result]


async def test_a_step_refuses_a_wrong_value_and_an_unknown_step(
    hass: HomeAssistant,
) -> None:
    runner = (await setup_sg(hass)).runtime_data.interactive_diagnosis
    with pytest.raises(ValueError, match="outside"):
        runner.async_start(STEP, {"limit_kw": -1})
    with pytest.raises(ValueError, match="No interactive diagnosis step"):
        runner.async_start("ihomemanager_feed_in_limit", {"pv_kwp": 10})
    assert runner.run is None


async def test_a_refusal_is_an_answer_and_a_timeout_a_gap(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = (await setup_sg(hass)).runtime_data.interactive_diagnosis
    read = _reader([ModbusExceptionError.from_code(2), TimeoutError()])
    monkeypatch.setattr(runner, "_read", lambda: read)
    run = interactive_diagnosis.library.Run(
        runner.steps[0], "2026-01-01T00:00:00+00:00", {}
    )
    assert (await runner._async_tick(run)).error == "refused"
    assert (await runner._async_tick(run)).error == "gap"


async def test_a_refused_space_leaves_the_other_read(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A microinverter's step reads input and holding; holding refused here.
    runner = (await setup_sg(hass)).runtime_data.interactive_diagnosis

    async def read(space: str, address: int, count: int) -> list[int]:
        if space == "holding":
            raise ModbusExceptionError.from_code(2)
        return [0, 0, 0, 800]

    monkeypatch.setattr(runner, "_read", lambda: read)
    run = interactive_diagnosis.library.Run(
        interactive_diagnosis.library.find("micro_inverter_power_limit"), "t", {}
    )
    sample = await runner._async_tick(run)
    assert sample.error is None
    assert sample.values == {"power_limit_status_raw": 0, "power_limit_raw": 800}
    assert sample.refused == ("power_limitation_raw", "power_limit_setting_raw")


async def test_a_step_waits_for_a_diagnosis(hass: HomeAssistant) -> None:
    entry = await setup_sg(hass)
    runner = entry.runtime_data.interactive_diagnosis
    diagnosis = entry.runtime_data.diagnosis
    diagnosis.state = replace(diagnosis.state, running=True)
    with pytest.raises(interactive_diagnosis.Refused) as refused:
        runner.async_start(STEP, {"limit_kw": 5})
    assert refused.value.translation_key == interactive_diagnosis.DIAGNOSIS_RUNNING
    diagnosis.state = replace(diagnosis.state, running=False)
    entry.runtime_data.write_owners.append(object())
    with pytest.raises(interactive_diagnosis.Refused) as refused:
        runner.async_start(STEP, {"limit_kw": 5})
    assert refused.value.translation_key == interactive_diagnosis.WRITING


async def test_unload_keeps_a_running_step_as_restart(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    entry = await setup_sg(hass)
    runner = entry.runtime_data.interactive_diagnosis
    read = _reader([BEFORE] * 5)
    monkeypatch.setattr(runner, "_read", lambda: read)
    runner.async_start(STEP, {"limit_kw": 5})
    await _settle()
    await hass.config_entries.async_unload(entry.entry_id)
    assert runner.results[-1]["ended_by"] == "restart"


async def _client(hass: HomeAssistant, hass_ws_client: Any, token: str | None = None):
    assert await async_setup_component(hass, "websocket_api", {})
    return await (
        hass_ws_client(hass) if token is None else hass_ws_client(hass, token)
    )


def _device_of(hass: HomeAssistant, entry_id: str) -> str:
    return dr.async_entries_for_config_entry(dr.async_get(hass), entry_id)[0].id


async def _send(client: Any, **message: Any) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    while True:
        answer: dict[str, Any] = await client.receive_json()
        # A subscription's events arrive between the answers.
        if answer["type"] == "result":
            return answer


async def test_the_commands_list_start_follow_and_end_a_step(
    hass: HomeAssistant, hass_ws_client: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    entry = await setup_sg(hass)
    client = await _client(hass, hass_ws_client)
    device_id = _device_of(hass, entry.entry_id)
    runner = entry.runtime_data.interactive_diagnosis
    read = _reader([BEFORE, AFTER])
    monkeypatch.setattr(runner, "_read", lambda: read)

    subscribed = await _send(
        client,
        type="sungrow_modbus/interactive_diagnosis/subscribe",
        device_id=device_id,
    )
    assert subscribed["success"]
    first = await client.receive_json()
    assert first["event"]["steps"][0]["id"] == STEP
    assert first["event"]["running"] is None
    subscription = subscribed["id"]

    refused = await _send(
        client,
        type="sungrow_modbus/interactive_diagnosis/start",
        device_id=device_id,
        step=STEP,
        values={"limit_kw": "many"},
    )
    assert refused["error"]["code"] == "invalid_format"

    started = await _send(
        client,
        type="sungrow_modbus/interactive_diagnosis/start",
        device_id=device_id,
        step=STEP,
        values={"limit_kw": 5},
    )
    assert started["success"]
    assert started["result"]["running"]["id"] == STEP

    # A refusal carries its key, which the card shows in the reader's language.
    again = await _send(
        client,
        type="sungrow_modbus/interactive_diagnosis/start",
        device_id=device_id,
        step=STEP,
        values={"limit_kw": 5},
    )
    assert again["error"]["code"] == "not_allowed"
    assert again["error"]["translation_domain"] == "sungrow_modbus"
    assert again["error"]["translation_key"] == interactive_diagnosis.STEP_RUNNING

    ended = await _send(
        client,
        type="sungrow_modbus/interactive_diagnosis/end",
        device_id=device_id,
        how="done",
    )
    assert ended["success"]
    # The subscription follows it to the end.
    while True:
        event = await client.receive_json()
        assert event["id"] == subscription
        if event["event"]["steps"][0]["status"] == "done":
            break
    assert event["event"]["steps"][0]["runs"][0]["verdict"]["limit_unit"] == "0.01 kW"


async def test_a_plain_user_is_refused_the_steps(
    hass: HomeAssistant, hass_ws_client: Any, hass_read_only_access_token: str
) -> None:
    entry = await setup_sg(hass)
    client = await _client(hass, hass_ws_client, hass_read_only_access_token)
    answer = await _send(
        client,
        type="sungrow_modbus/interactive_diagnosis/subscribe",
        device_id=_device_of(hass, entry.entry_id),
    )
    assert answer["error"]["code"] == "unauthorized"
