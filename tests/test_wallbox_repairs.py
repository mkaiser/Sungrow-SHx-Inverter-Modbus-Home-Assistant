"""A wallbox test that did not put everything back becomes a repair.

On 2026-11-13 a run at gerd's left the wallbox disabled and its mileage
changed, and Home Assistant said so only in its log. Now it raises an issue
naming each setting, its value and where the app sets it; the fix writes it
back and checks the house, not only the word (wiki:
gerd-wallbox-capability-test-2026-11-13).
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest

from custom_components.sungrow_modbus import repairs, wallbox_capability_test as wbt
from custom_components.sungrow_modbus.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from sungrow_modbus.hybrid_inverter import ev_charger as ev
from sungrow_modbus.wallbox import capability_test as wct

from .conftest import InstantClock
from .wallbox_capability_helpers import charging_wallbox, setup_wallbox_capability_entry


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pass every wait at once, in the library's own default clock."""
    monkeypatch.setattr(wct, "RealClock", InstantClock)


def _leftover(**raw: int) -> dict[str, Any]:
    words = {getattr(wct, name): word for name, word in raw.items()}
    return {
        "raw": {str(address): word for address, word in words.items()},
        "touched": list(words),
        "managed": False,
        "charging_at_start": False,
    }


async def _reload_with(hass: HomeAssistant, entry: Any, data: dict[str, Any]) -> None:
    """Leave a snapshot behind, as a run cut off by a restart does."""
    await wbt.snapshot_store(hass, entry).async_save(data)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=entry.runtime_data.wallbox.device._unit,
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()


def _issue(hass: HomeAssistant, entry: Any) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, repairs.wallbox_issue_id(entry))


async def test_a_wallbox_left_disabled_is_an_error_naming_the_apps_switch(
    hass: HomeAssistant,
) -> None:
    wallbox = charging_wallbox(charging=False)
    entry = await setup_wallbox_capability_entry(hass, wallbox)
    wallbox.holding[wct.ENABLED] = 0
    wallbox.input[wct.CHARGING_STATUS_ADDRESS] = wct.DISABLED_STATUS

    await _reload_with(hass, entry, _leftover(ENABLED=1, OUTPUT_CURRENT=320))

    issue = _issue(hass, entry)
    assert issue is not None
    assert issue.severity == ir.IssueSeverity.ERROR
    assert issue.is_fixable
    settings = issue.translation_placeholders["settings"]
    assert "Ladegerät aktivieren" in settings
    assert "32 A" in settings


async def test_a_changed_setpoint_alone_is_a_warning(hass: HomeAssistant) -> None:
    wallbox = charging_wallbox(charging=False)
    entry = await setup_wallbox_capability_entry(hass, wallbox)

    await _reload_with(hass, entry, _leftover(OUTPUT_CURRENT=160))

    issue = _issue(hass, entry)
    assert issue is not None
    assert issue.severity == ir.IssueSeverity.WARNING


async def test_no_leftover_no_issue(hass: HomeAssistant) -> None:
    entry = await setup_wallbox_capability_entry(hass, charging_wallbox(charging=False))
    assert _issue(hass, entry) is None


async def test_the_fix_puts_it_back_and_takes_the_issue_down(
    hass: HomeAssistant,
) -> None:
    wallbox = charging_wallbox(charging=False)
    entry = await setup_wallbox_capability_entry(hass, wallbox)
    wallbox.holding[wct.PHASE_SETPOINT] = 1
    await _reload_with(hass, entry, _leftover(PHASE_SETPOINT=0))
    assert _issue(hass, entry) is not None

    assert await wbt.async_restore_leftover(hass, entry)

    assert wallbox.holding[wct.PHASE_SETPOINT] == 0
    assert _issue(hass, entry) is None
    assert await wbt.async_leftover(hass, entry) is None


async def test_a_managed_wallbox_leaves_current_and_phases_to_its_inverter(
    hass: HomeAssistant,
) -> None:
    """A standalone run's snapshot, the wallbox coupled to an inverter since.

    The inverter writes 21203 every few seconds and decides the phases, and
    neither 21203 nor 21204 holds a word written from outside, so the
    snapshot's could never read back and the repair stayed open for good
    (gerd, 2026-12-25 and 2026-12-26). The rest goes back.
    """
    wallbox = charging_wallbox(charging=False)
    entry = await setup_wallbox_capability_entry(hass, wallbox)
    wallbox.holding[wct.OUTPUT_CURRENT] = 0
    wallbox.holding[wct.PHASE_SETPOINT] = 1
    wallbox.holding[wct.ENABLED] = 0
    await _reload_with(
        hass, entry, _leftover(OUTPUT_CURRENT=320, PHASE_SETPOINT=0, ENABLED=1)
    )

    with patch.object(wbt, "managing_entry", return_value=object()):
        assert await wbt.async_restore_leftover(hass, entry)

    assert wallbox.holding[wct.OUTPUT_CURRENT] == 0
    assert wallbox.holding[wct.PHASE_SETPOINT] == 1
    assert wallbox.holding[wct.ENABLED] == 1
    assert _issue(hass, entry) is None
    assert await wbt.async_leftover(hass, entry) is None


async def test_with_no_inverter_managing_it_the_output_current_goes_back(
    hass: HomeAssistant,
) -> None:
    wallbox = charging_wallbox(charging=False)
    entry = await setup_wallbox_capability_entry(hass, wallbox)
    wallbox.holding[wct.OUTPUT_CURRENT] = 0
    await _reload_with(hass, entry, _leftover(OUTPUT_CURRENT=320))

    assert await wbt.async_restore_leftover(hass, entry)

    assert wallbox.holding[wct.OUTPUT_CURRENT] == 320
    assert _issue(hass, entry) is None


async def test_with_no_inverter_managing_it_the_phases_go_back(
    hass: HomeAssistant,
) -> None:
    wallbox = charging_wallbox(charging=False)
    entry = await setup_wallbox_capability_entry(hass, wallbox)
    wallbox.holding[wct.PHASE_SETPOINT] = 1
    await _reload_with(hass, entry, _leftover(PHASE_SETPOINT=0))

    assert await wbt.async_restore_leftover(hass, entry)

    assert wallbox.holding[wct.PHASE_SETPOINT] == 0
    assert _issue(hass, entry) is None


async def test_a_wallbox_still_disabled_is_not_called_restored(
    hass: HomeAssistant,
) -> None:
    """The word may read back as written; the house is judged by the status."""
    wallbox = charging_wallbox(charging=False)
    entry = await setup_wallbox_capability_entry(hass, wallbox)
    wallbox.holding[wct.ENABLED] = 0
    wallbox.input[wct.CHARGING_STATUS_ADDRESS] = wct.DISABLED_STATUS
    await _reload_with(hass, entry, _leftover(ENABLED=1))

    assert not await wbt.async_restore_leftover(hass, entry)

    assert _issue(hass, entry) is not None
    assert await wbt.async_leftover(hass, entry) is not None


async def test_the_fix_flow_says_what_to_do_by_hand_when_it_cannot(
    hass: HomeAssistant,
) -> None:
    wallbox = charging_wallbox(charging=False)
    entry = await setup_wallbox_capability_entry(hass, wallbox)
    wallbox.holding[wct.ENABLED] = 0
    wallbox.input[wct.CHARGING_STATUS_ADDRESS] = wct.DISABLED_STATUS
    await _reload_with(hass, entry, _leftover(ENABLED=1))

    flow = await repairs.async_create_fix_flow(
        hass, repairs.wallbox_issue_id(entry), {"entry_id": entry.entry_id}
    )
    assert isinstance(flow, repairs.WallboxTestRepairFlow)
    flow.hass = hass
    shown = await flow.async_step_init()
    assert "Ladegerät aktivieren" in shown["description_placeholders"]["settings"]
    result = await flow.async_step_confirm({})

    assert result["type"] == "abort"
    # The what-to-do is the abort's own translated text (`texts.py`).
    assert result["reason"] == "restore_refused"


async def test_a_managed_leftover_names_the_inverters_settings(
    hass: HomeAssistant,
) -> None:
    lines = await repairs.async_wallbox_settings(
        hass,
        {
            "raw": {ev.CHARGING: ev.ON, ev.MODE: ev.FAST, ev.USER_CURRENT: 100},
            "touched": [ev.CHARGING, ev.MODE, ev.USER_CURRENT],
        },
    )
    assert "charge on" in lines
    assert "fast charge" in lines
    assert "10 A" in lines


async def test_a_car_that_started_by_itself_is_to_be_started_not_stopped(
    hass: HomeAssistant,
) -> None:
    """Its register read stop while it charged: the owner is not told to stop it."""
    leftover = {"raw": {wct.START_STOP: wct.STOP_WORD}, "touched": [wct.START_STOP]}
    assert "*Stop*" in await repairs.async_wallbox_settings(hass, leftover)
    lines = await repairs.async_wallbox_settings(
        hass, leftover | {"charging_at_start": True}
    )
    assert "*Start*" in lines
    assert "*Stop*" not in lines


async def test_a_car_left_stopped_is_an_error_until_it_charges_or_is_unplugged(
    hass: HomeAssistant,
) -> None:
    """The register reads start again; the car is what the repair waits for."""
    wallbox = charging_wallbox(charging=True)
    entry = await setup_wallbox_capability_entry(hass, wallbox)
    wallbox.input[wct.CHARGING_STATUS_ADDRESS] = 5
    wallbox.input[wct.PILOT] = 897
    data = _leftover(START_STOP=wct.START_WORD) | {"charging_at_start": True}
    await _reload_with(hass, entry, data)

    issue = _issue(hass, entry)
    assert issue is not None
    assert issue.severity == ir.IssueSeverity.ERROR
    assert "Start" in issue.translation_placeholders["settings"]

    assert not await wbt.async_restore_leftover(hass, entry)
    assert _issue(hass, entry) is not None

    wallbox.input[wct.PILOT] = 1190
    assert await wbt.async_restore_leftover(hass, entry)
    assert _issue(hass, entry) is None


async def test_a_fix_that_puts_back_one_of_two_lists_only_the_other(
    hass: HomeAssistant,
) -> None:
    """The repair names what is still changed, not what the fix has just put back.

    The snapshot keeps both: the restore's order depends on which registers
    were written together.
    """
    from modbus_connection import IllegalDataAddressError

    wallbox = charging_wallbox(charging=False)
    entry = await setup_wallbox_capability_entry(hass, wallbox)
    wallbox.holding[wct.OUTPUT_CURRENT] = 0
    wallbox.holding[wct.PHASE_SETPOINT] = 1
    await _reload_with(hass, entry, _leftover(OUTPUT_CURRENT=320, PHASE_SETPOINT=0))
    assert "32 A" in _issue(hass, entry).translation_placeholders["settings"]
    real_write = wallbox.write_register

    async def refuses_the_phase(address: int, value: int) -> Any:
        if address == wct.PHASE_SETPOINT:
            raise IllegalDataAddressError(message="illegal data address")
        return await real_write(address, value)

    with patch.object(wallbox, "write_register", refuses_the_phase):
        assert not await wbt.async_restore_leftover(hass, entry)

    assert wallbox.holding[wct.OUTPUT_CURRENT] == 320
    leftover = await wbt.async_leftover(hass, entry)
    assert leftover is not None
    assert set(leftover["touched"]) == {wct.OUTPUT_CURRENT, wct.PHASE_SETPOINT}
    assert wbt.still_changed(leftover) == [wct.PHASE_SETPOINT]
    settings = _issue(hass, entry).translation_placeholders["settings"]
    assert "32 A" not in settings
    assert settings.count("\n") == 0
