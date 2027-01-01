"""The commands: administrators only, and no address in the results' answer."""

from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
from typing import Any
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry, MockUser

from custom_components.sungrow_modbus import diagnosis_settings
from custom_components.sungrow_modbus.const import (
    CONF_KIND,
    CONF_WALLBOX_MANAGED_BY,
    DIAGNOSIS_FORM_URL,
    DOMAIN,
    KIND_IHOMEMANAGER,
    KIND_LOGGER,
    KIND_MICRO_INVERTER,
    KIND_WALLBOX,
)
from custom_components.sungrow_modbus.download import diagnosis_form_url
from custom_components.sungrow_modbus.websocket import _without
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from sungrow_modbus.hybrid_inverter.capabilities import Capability

from .conftest import SERIAL
from .flow_helpers import setup_inverter_entry

HOST = "192.0.2.7"


async def _setup(hass: HomeAssistant, unit: MockModbusUnit) -> MockConfigEntry:
    assert await async_setup_component(hass, "websocket_api", {})
    return await setup_inverter_entry(
        hass, unit, data={CONF_HOST: HOST, CONF_PORT: 502}
    )


def _device(hass: HomeAssistant, entry_id: str) -> str:
    registry = dr.async_get(hass)
    device = next(
        device
        for device in dr.async_entries_for_config_entry(registry, entry_id)
        if (DOMAIN, SERIAL) in device.identifiers
    )
    return device.id


async def _ask(client: Any, device_id: str) -> dict[str, Any]:
    await client.send_json_auto_id(
        {"type": "sungrow_modbus/diagnosis/results", "device_id": device_id}
    )
    answer: dict[str, Any] = await client.receive_json()
    return answer


async def test_an_entry_with_nothing_kept_answers(
    hass: HomeAssistant, hass_ws_client: Any, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit)
    answer = await _ask(await hass_ws_client(hass), _device(hass, entry.entry_id))
    assert answer["success"]
    assert answer["result"]["runs"] == []
    assert answer["result"]["document_url"] is None


async def test_the_card_counts_what_the_extended_test_could_unlock(
    hass: HomeAssistant, hass_ws_client: Any, sungrow_unit: MockModbusUnit
) -> None:
    """Named in both languages, with where the document is sent."""
    entry = await _setup(hass, sungrow_unit)
    runtime = entry.runtime_data
    runtime.capabilities = frozenset({Capability.BATTERY})
    runtime.firmware = ("SAPPHIRE-H_01011.95.99", "SAPPHIRE-H_B001.V000.P999")
    answer = await _ask(await hass_ws_client(hass), _device(hass, entry.entry_id))
    assert answer["result"]["hidden_controls"] == [
        {"en": "EMS heartbeat", "de": "EMS-Heartbeat"}
    ]
    assert answer["result"]["send_to"].startswith(
        f"{DIAGNOSIS_FORM_URL}&title=%5BDiagnosis%5D%20"
    )
    # Unseen firmware, and a read-only state that leaves the control hidden.
    assert [one["reason"] for one in answer["result"]["worth_sending"]] == [
        "unseen",
        "hidden",
    ]


async def test_the_send_link_names_the_model_and_firmware_alone(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """What goes to GitHub in an address: no serial, no name the owner gave."""
    entry = await _setup(hass, sungrow_unit)
    registry = dr.async_get(hass)
    device = registry.async_get(_device(hass, entry.entry_id))
    assert device is not None
    registry.async_update_device(device.id, name_by_user="Cellar at home")
    query = parse_qs(urlsplit(diagnosis_form_url(hass, entry)).query)
    assert query == {
        "template": ["1-diagnosis.yml"],
        "title": [f"[Diagnosis] {device.model}, {device.sw_version}"],
    }
    assert device.serial_number
    assert device.serial_number not in query["title"][0]


async def test_a_control_the_runs_watched_is_no_longer_hidden(
    hass: HomeAssistant, hass_ws_client: Any, sungrow_unit: MockModbusUnit
) -> None:
    """bar12: the tab called the clock hidden beside the box saying it unlocked."""
    entry = await _setup(hass, sungrow_unit)
    runtime = entry.runtime_data
    runtime.capabilities = frozenset({Capability.BATTERY})
    runtime.firmware = ("SAPPHIRE-H_01011.95.99", "SAPPHIRE-H_B001.V000.P999")
    runner = runtime.diagnosis
    assert Capability.EMS_HEARTBEAT_CONTROL in runner.awaiting_test()
    with patch.object(
        type(runner),
        "watched_here",
        lambda self: {Capability.EMS_HEARTBEAT_CONTROL: None},
    ):
        answer = await _ask(await hass_ws_client(hass), _device(hass, entry.entry_id))
    assert answer["result"]["hidden_controls"] == []


async def test_the_card_names_the_tests_switched_off_and_when_a_run_began(
    hass: HomeAssistant, hass_ws_client: Any, sungrow_unit: MockModbusUnit
) -> None:
    """The clock is off by default and experimental; nothing has started yet."""
    entry = await _setup(hass, sungrow_unit)
    result = (await _ask(await hass_ws_client(hass), _device(hass, entry.entry_id)))[
        "result"
    ]
    assert result["switched_off"] == [
        {"key": "capability_test_clock", "experimental": True}
    ]
    assert result["settings_step"] == "init"
    assert result["started"] is None
    assert result["continuous_since"] is None

    hass.config_entries.async_update_entry(
        entry,
        options={
            **entry.options,
            "capability_test_clock": True,
            "capability_test_restart": False,
        },
    )
    result = (await _ask(await hass_ws_client(hass), _device(hass, entry.entry_id)))[
        "result"
    ]
    assert result["switched_off"] == [
        {"key": "capability_test_restart", "experimental": False}
    ]


def test_a_wallbox_names_its_own_test() -> None:
    """Its writes are off by default and experimental; its answers are no test."""
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_KIND: KIND_WALLBOX})
    assert diagnosis_settings.step_of(entry) == "wallbox"
    assert diagnosis_settings.switched_off(entry) == [  # type: ignore[arg-type]
        {"key": "capability_test_wallbox", "experimental": True}
    ]


async def test_the_address_and_the_serial_stay_out(
    hass: HomeAssistant, hass_ws_client: Any, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit)
    runner = entry.runtime_data.diagnosis
    kept = {
        "summary": {
            "forced charge": {
                "kind": "effect",
                "verdict": None,
                "run": 0,
                "read_at": None,
                "established": False,
            }
        },
        "still_missing": [
            {"name": "forced charge", "kind": "effect", "why": f"lost {HOST}:502"}
        ],
        "runs": [{"read_at": None, "outcome": 1, "outcome_means": f"no {HOST}"}],
    }
    runner.state = replace(runner.state, capability_test=kept)
    answer = await _ask(await hass_ws_client(hass), _device(hass, entry.entry_id))
    text = str(answer["result"])
    assert HOST not in text
    assert SERIAL not in text
    row = next(r for r in answer["result"]["rows"] if r["name"] == "forced charge")
    assert row["waits_for"] == "lost the device:502"


async def test_a_plain_user_is_refused(
    hass: HomeAssistant,
    hass_ws_client: Any,
    hass_read_only_access_token: str,
    sungrow_unit: MockModbusUnit,
    hass_read_only_user: MockUser,
) -> None:
    entry = await _setup(hass, sungrow_unit)
    answer = await _ask(
        await hass_ws_client(hass, hass_read_only_access_token),
        _device(hass, entry.entry_id),
    )
    assert not answer["success"]
    assert answer["error"]["code"] == "unauthorized"


async def test_another_device_is_not_found(
    hass: HomeAssistant, hass_ws_client: Any, sungrow_unit: MockModbusUnit
) -> None:
    await _setup(hass, sungrow_unit)
    answer = await _ask(await hass_ws_client(hass), "no such device")
    assert answer["error"]["code"] == "not_found"
    _assert_translated(answer, "dashboard_device_not_loaded")


def _assert_translated(
    answer: dict[str, Any], key: str, placeholders: dict[str, str] | None = None
) -> None:
    """Check the fields the card's `errorText` shows a refusal in its language by."""
    assert not answer["success"]
    error = answer["error"]
    assert error["translation_domain"] == DOMAIN
    assert error["translation_key"] == key
    assert error["translation_placeholders"] == placeholders


async def test_a_device_without_steps_says_so_translated(
    hass: HomeAssistant, hass_ws_client: Any, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {
            "type": "sungrow_modbus/interactive_diagnosis/start",
            "device_id": _device(hass, entry.entry_id),
            "step": "any",
        }
    )
    answer = await client.receive_json()
    assert answer["error"]["code"] == "not_found"
    _assert_translated(answer, "no_interactive_steps")


async def _settings(
    client: Any, device_id: str, part: str | None = None, **values: Any
) -> dict[str, Any]:
    message: dict[str, Any] = {
        "type": "sungrow_modbus/diagnosis/settings",
        "device_id": device_id,
    }
    if part is not None:
        message["type"] += "/save"
        message |= {"part": part, "values": values}
    await client.send_json_auto_id(message)
    answer: dict[str, Any] = await client.receive_json()
    return answer


def _values(view: dict[str, Any], part: str) -> dict[str, Any]:
    return {row["key"]: row["value"] for row in view[part]}


async def test_settings_are_the_options_and_saving_does_not_reload(
    hass: HomeAssistant, hass_ws_client: Any, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit)
    runtime = entry.runtime_data
    client = await hass_ws_client(hass)
    device = _device(hass, entry.entry_id)
    view = (await _settings(client, device))["result"]
    assert _values(view, "tests")["capability_test_restart"] is True

    # The owner sees where the inverter answers; the results card does not.
    assert view["addresses"] == [
        {"device": "inverter", "host": HOST, "port": 502, "unit_id": 1, "tls": False}
    ]

    saved = await _settings(client, device, "tests", capability_test_restart=False)
    assert _values(saved["result"], "tests")["capability_test_restart"] is False
    await _settings(client, device, "answers", reporter="me", diagnosis_proxy="no")
    await _settings(client, device, "answers", diagnosis_proxy=None)
    await hass.async_block_till_done()
    assert entry.options["capability_test_restart"] is False
    assert entry.options["reporter"] == "me"
    assert "diagnosis_proxy" not in entry.options
    assert entry.runtime_data is runtime


async def test_settings_say_what_an_extended_test_misses(
    hass: HomeAssistant, hass_ws_client: Any, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit)
    client = await hass_ws_client(hass)
    device = _device(hass, entry.entry_id)
    view = (await _settings(client, device))["result"]
    keys = ["diagnosis_transport", "diagnosis_proxy", "diagnosis_other_inverter"]
    assert view["missing"] == {
        "entry_id": entry.entry_id,
        "title": "SH10RT",
        "keys": keys,
    }
    assert view["entry_id"] == entry.entry_id
    required = [row["key"] for row in view["answers"] if row.get("required")]
    assert required == keys
    saved = await _settings(
        client,
        device,
        "answers",
        diagnosis_transport="unsure",
        diagnosis_proxy="unknown",
        diagnosis_other_inverter="no",
    )
    assert saved["result"]["missing"]["keys"] == []


async def test_settings_refuse_what_is_not_theirs(
    hass: HomeAssistant, hass_ws_client: Any, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit)
    client = await hass_ws_client(hass)
    device = _device(hass, entry.entry_id)
    for part, values in (
        # The answers are not behind the lock.
        ("answers", {"capability_test_restart": False}),
        ("tests", {"permissions": {}}),
        ("tests", {"capability_test_restart": "yes"}),
        ("answers", {"diagnosis_proxy": "maybe"}),
        ("answers", {"reporter": "x" * 5000}),
    ):
        answer = await _settings(client, device, part, **values)
        assert answer["error"]["code"] == "invalid_format", values
        _assert_translated(answer, "setting_not_valid", {"setting": next(iter(values))})
    runner = entry.runtime_data.diagnosis
    runner.state = replace(runner.state, running=True)
    answer = await _settings(client, device, "answers", reporter="me")
    assert answer["error"]["code"] == "not_allowed"
    _assert_translated(answer, "settings_during_diagnosis")
    assert not entry.options


async def test_settings_are_for_administrators(
    hass: HomeAssistant,
    hass_ws_client: Any,
    sungrow_unit: MockModbusUnit,
    hass_read_only_access_token: str,
) -> None:
    entry = await _setup(hass, sungrow_unit)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    device = _device(hass, entry.entry_id)
    for answer in (
        await _settings(client, device),
        await _settings(client, device, "answers", reporter="me"),
    ):
        assert answer["error"]["code"] == "unauthorized"


async def test_every_setting_has_a_text(hass: HomeAssistant) -> None:
    """The card shows Configure's own texts, by these paths."""
    root = Path(__file__).parent.parent / "custom_components" / "sungrow_modbus"
    options = json.loads((root / "translations" / "en.json").read_text())["options"]
    for step, kind in (("init", None), ("wallbox", "wallbox")):
        entry = MockConfigEntry(domain=DOMAIN, data={"kind": kind} if kind else {})
        for part, section in (("answers", "diagnosis"), ("tests", "capability_test")):
            texts = options["step"][step]["sections"][section]["data"]
            for key in diagnosis_settings.parts(entry)[part]:
                if key == "diagnosis_other_inverter_detail":
                    assert key in options["step"]["other_inverter"]["data"]
                else:
                    assert key in texts, (step, key)


async def test_settings_name_the_wallbox_this_inverter_manages(
    hass: HomeAssistant, hass_ws_client: Any, sungrow_unit: MockModbusUnit
) -> None:
    MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "192.0.2.9", CONF_KIND: KIND_WALLBOX},
        options={CONF_WALLBOX_MANAGED_BY: SERIAL},
        unique_id="wallbox-stand-in",
        title="Wallbox",
    ).add_to_hass(hass)
    entry = await _setup(hass, sungrow_unit)
    view = await _settings(await hass_ws_client(hass), _device(hass, entry.entry_id))
    assert view["result"]["addresses"][-1] == {
        "device": "wallbox",
        "host": "192.0.2.9",
        "port": 516,
        "unit_id": 248,
        "tls": True,
    }


def test_a_host_named_like_a_key_leaves_the_keys_alone() -> None:
    view = {"inverter": ["no inverter:502", {"why": "lost inverter"}], "runs": 1}
    assert _without(view, "inverter") == {
        "inverter": ["no the device:502", {"why": "lost the device"}],
        "runs": 1,
    }


def _any_device(hass: HomeAssistant, entry_id: str) -> str:
    registry = dr.async_get(hass)
    return dr.async_entries_for_config_entry(registry, entry_id)[0].id


async def test_an_sg_allows_its_own_tests_on_the_dashboard(
    hass: HomeAssistant, hass_ws_client: Any
) -> None:
    """Its limitation check on, its stop and start off, as under *Configure*."""
    from .sg_helpers import setup_sg

    assert await async_setup_component(hass, "websocket_api", {})
    entry = await setup_sg(hass)
    client = await hass_ws_client(hass)
    device = _any_device(hass, entry.entry_id)

    view = (await _settings(client, device))["result"]
    assert view["step"] == "init"
    assert _values(view, "tests") == {
        "capability_test_sg_limitation": True,
        "capability_test_sg_start_stop": False,
    }
    results = (await _ask(client, device))["result"]
    assert results["switched_off"] == [
        {"key": "capability_test_sg_start_stop", "experimental": False}
    ]

    runtime = entry.runtime_data
    await _settings(client, device, "tests", capability_test_sg_start_stop=True)
    await hass.async_block_till_done()
    assert entry.options["capability_test_sg_start_stop"] is True
    assert entry.runtime_data is runtime  # read when a run starts: no reload
    assert (await _ask(client, device))["result"]["switched_off"] == []


async def test_an_ihomemanager_allows_its_own_tests_on_the_dashboard(
    hass: HomeAssistant, hass_ws_client: Any
) -> None:
    """Its charger test is off and experimental: no unit has run it."""
    from .unit_247_helpers import setup_unit_247

    assert await async_setup_component(hass, "websocket_api", {})
    entry = await setup_unit_247(hass, KIND_IHOMEMANAGER)
    client = await hass_ws_client(hass)
    device = _any_device(hass, entry.entry_id)

    view = (await _settings(client, device))["result"]
    assert view["step"] == "ihomemanager"
    assert set(_values(view, "tests")) == {
        "capability_test_ihm_readback",
        "capability_test_ihm_feed_in",
        "capability_test_ihm_forced",
        "capability_test_ihm_charger",
    }
    assert [row["key"] for row in view["answers"]] == ["reporter", "diagnosis_comment"]
    results = (await _ask(client, device))["result"]
    assert {"key": "capability_test_ihm_charger", "experimental": True} in results[
        "switched_off"
    ]
    assert results["settings_step"] == "ihomemanager"


def test_a_logger_and_a_microinverter_ask_nothing() -> None:
    for kind in (KIND_LOGGER, KIND_MICRO_INVERTER):
        entry = MockConfigEntry(domain=DOMAIN, data={CONF_KIND: kind})
        assert diagnosis_settings.parts(entry) == {  # type: ignore[arg-type]
            "answers": {},
            "tests": {},
        }
