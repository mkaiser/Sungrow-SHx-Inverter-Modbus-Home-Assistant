"""A control this inverter's own capability test watched work, in Home Assistant.

Unlocked at the next reload, which waits for no run and no auto repeat; said
on the control; offered with the document, which survives that reload.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import diagnosis
from custom_components.sungrow_modbus.capability_test import (
    async_ledger_add,
    firmware_of,
)
from custom_components.sungrow_modbus.const import DOMAIN
from custom_components.sungrow_modbus.entity import CONFIRMED_HERE
from custom_components.sungrow_modbus.texts import async_cached_texts
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from sungrow_modbus.capability_test import ledger, unlock
from sungrow_modbus.capability_test.coverage import CHECK_REVISIONS
from sungrow_modbus.capability_test.verdicts import CONFIRMED, NO_EFFECT
from sungrow_modbus.hybrid_inverter.capabilities import Capability, awaiting_test

from .capability_test_helpers import ENTRY_DATA, setup_capability_entry
from .conftest import SERIAL

WHEN = "2026-12-23T10:00:00+00:00"


def _run(check: str, verdict: str) -> dict[str, Any]:
    return {
        "read_at": WHEN,
        "block": {
            "conditions": {"direct_connection": True},
            "effects": [{"check": check, "verdict": verdict}],
            "outcome": 3,
            "revisions": dict(CHECK_REVISIONS),
        },
    }


def _waiting(entry: ConfigEntry) -> Capability:
    """Return a control this entry lacks only for want of a watched write."""
    runtime = entry.runtime_data
    waiting = awaiting_test(runtime.capabilities, runtime.firmware) & unlock.UNLOCKABLE
    assert waiting, "the simulated inverter answers no unlockable control's read"
    return sorted(waiting)[0]


def _check_of(control: Capability) -> str:
    return next(c for c, cap in unlock.CONFIRMS.items() if cap is control)


async def _reload(
    hass: HomeAssistant, entry: ConfigEntry, unit: MockModbusUnit
) -> None:
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()


async def _setup_devices(hass: HomeAssistant, unit: MockModbusUnit) -> ConfigEntry:
    """Set up an entry that makes controls, which a diagnostics entry does not."""
    entry = MockConfigEntry(
        domain=DOMAIN, data=dict(ENTRY_DATA), unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def test_a_kept_watched_write_unlocks_the_control_and_the_control_says_so(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    entry = await _setup_devices(hass, ready_unit)
    control = _waiting(entry)
    device = entry.runtime_data.inverter_coordinator.device
    await async_ledger_add(
        hass, entry, firmware_of(device), _run(_check_of(control), CONFIRMED)
    )

    await _reload(hass, entry, ready_unit)

    assert control in entry.runtime_data.capabilities
    said = [
        state
        for state in hass.states.async_all()
        if state.attributes.get(CONFIRMED_HERE) == WHEN
    ]
    assert said, f"no control of {control} says it was confirmed here"


async def test_a_run_that_watches_one_asks_for_a_reload_only_when_nothing_runs(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    entry = await setup_capability_entry(hass, ready_unit)
    control = _waiting(entry)
    runner = entry.runtime_data.diagnosis
    coordinator = entry.runtime_data.inverter_coordinator
    runner._folded = unlock_fold(_run(_check_of(control), CONFIRMED))

    assert runner._async_follow_confirmations() == {control}
    assert runner.reload_wanted

    with (
        patch.object(type(runner.continuous), "active", property(lambda _self: True)),
        patch.object(hass.config_entries, "async_schedule_reload") as reload,
    ):
        coordinator._async_recheck_capabilities()
    reload.assert_not_called()

    with patch.object(hass.config_entries, "async_schedule_reload") as reload:
        coordinator._async_recheck_capabilities()
    reload.assert_called_once_with(entry.entry_id)


async def test_a_newer_run_that_saw_it_fail_asks_to_take_it_away(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    entry = await setup_capability_entry(hass, ready_unit)
    control = _waiting(entry)
    device = entry.runtime_data.inverter_coordinator.device
    await async_ledger_add(
        hass, entry, firmware_of(device), _run(_check_of(control), CONFIRMED)
    )
    await _reload(hass, entry, ready_unit)
    runner = entry.runtime_data.diagnosis
    runner._folded = unlock_fold(
        _run(_check_of(control), CONFIRMED), _run(_check_of(control), NO_EFFECT)
    )

    assert runner._async_follow_confirmations() == frozenset()
    assert runner.reload_wanted


async def test_the_notice_says_what_makes_the_document_worth_sending(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    runtime = entry.runtime_data
    texts = async_cached_texts(hass)

    runtime.firmware = (None, "SAPPHIRE-H_B001.V000.P999")
    runner._unlocked = frozenset({Capability.SITE_IMPORT_LIMIT_CONTROL})
    said = runner._worth_sending(texts)
    assert "watched Site import limit work" in said
    assert "No diagnosis of firmware SAPPHIRE-H_B001.V000.P999" in said
    # Said once: the next document's notice starts afresh.
    assert "watched" not in runner._worth_sending(texts)

    runtime.firmware = (None, "SAPPHIRE-H_B001.V000.P023")
    runtime.capabilities = frozenset()
    assert "is known to this project" in runner._worth_sending(texts)


async def test_the_tab_keeps_saying_it_after_the_notice(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """A watched control no release confirms stays a reason until one does."""
    entry = await setup_capability_entry(hass, ready_unit)
    control = _waiting(entry)
    runner = entry.runtime_data.diagnosis
    entry.runtime_data.firmware = (None, "SAPPHIRE-H_B001.V000.P999")
    runner._folded = unlock_fold(_run(_check_of(control), CONFIRMED))
    runner._unlocked = frozenset({control})
    runner._worth_sending(async_cached_texts(hass))

    said = runner.worth_sending()
    assert [one["reason"] for one in said][:2] == ["unlocked", "unseen"]
    assert said[0]["firmware"] == "SAPPHIRE-H_B001.V000.P999"
    assert said[0]["controls"][0].keys() == {"en", "de"}

    runner._folded = None
    assert "unlocked" not in [one["reason"] for one in runner.worth_sending()]


def test_the_tab_has_a_sentence_for_every_reason() -> None:
    shared = Path(diagnosis.__file__).parent / "frontend" / "shared.js"
    text = shared.read_text(encoding="utf-8")
    for reason in diagnosis._NOTICE_OF:
        assert text.count(f"worth_{reason}:") == 2, reason


async def test_the_document_survives_the_reload_it_asked_for(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    runner.state = replace(runner.state, document={"kept": True})

    await _reload(hass, entry, ready_unit)

    assert entry.runtime_data.diagnosis.state.document == {"kept": True}


def unlock_fold(*runs: dict[str, Any]) -> dict[str, Any]:
    return ledger.fold(list(runs))
