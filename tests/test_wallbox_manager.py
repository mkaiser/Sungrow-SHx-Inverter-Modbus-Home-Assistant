"""A wallbox entry is told what the other entries say about who controls it.

gerd's setup: the inverter on its LAN cable never sees the wallbox, but its
charger access port (33539) reads a port. An owner who then answers *No
inverter manages this wallbox* would have the test write registers the inverter
overwrites. The same with an iHomeManager that reports a charger, and the other
way round once a wallbox was detached.
"""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.sungrow_modbus import wallbox_manager
from custom_components.sungrow_modbus.const import (
    CONF_CAPABILITY_TEST_WALLBOX,
    CONF_ENTITY_IDS,
    CONF_KIND,
    CONF_TLS,
    CONF_UNIT_ID,
    CONF_WALLBOX_MANAGED_BY,
    CONF_WALLBOX_STANDALONE,
    DIAGNOSIS_MODE_EXTENDED,
    DIAGNOSIS_MODE_READ_ONLY,
    DOMAIN,
    ENTITY_IDS_NEW,
    KIND_IHOMEMANAGER,
    WALLBOX_TLS_PORT,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from sungrow_modbus.addresses import reg
from sungrow_modbus.hybrid_inverter import ev_charger as ev
from sungrow_modbus.wallbox import management

from .conftest import SERIAL
from .unit_247_helpers import unit_247
from .wallbox_helpers import DATA, WALLBOX_SERIAL, tls_wallbox

NOTIFY = (
    "custom_components.sungrow_modbus.wallbox_diagnosis.persistent_notification"
    ".async_create"
)
STANDALONE = {CONF_WALLBOX_STANDALONE: True}


@pytest.fixture(autouse=True)
def ihm(sungrow_unit: MockModbusUnit):
    """Each entry its own device; yields the iHomeManager's unit."""
    wallbox, manager = tls_wallbox(), unit_247(KIND_IHOMEMANAGER)

    def unit_for(_hass, entry, params, _unit_id):
        if entry.data.get(CONF_KIND) == KIND_IHOMEMANAGER:
            return manager
        return wallbox if params.port == WALLBOX_TLS_PORT else sungrow_unit

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        side_effect=unit_for,
    ):
        yield manager


def _inverter(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "127.0.0.1",
            CONF_PORT: 502,
            CONF_UNIT_ID: 1,
            CONF_ENTITY_IDS: ENTITY_IDS_NEW,
        },
        unique_id=SERIAL,
        title="The inverter",
    )
    entry.add_to_hass(hass)
    return entry


def _ihomemanager(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "192.168.1.70",
            CONF_PORT: 502,
            CONF_UNIT_ID: 247,
            CONF_KIND: KIND_IHOMEMANAGER,
            CONF_TLS: False,
        },
        unique_id="ihm",
        title="The iHomeManager",
    )
    entry.add_to_hass(hass)
    return entry


async def _load(
    hass: HomeAssistant, *others: MockConfigEntry, **options: object
) -> MockConfigEntry:
    wallbox = MockConfigEntry(
        domain=DOMAIN,
        data=DATA,
        unique_id=WALLBOX_SERIAL,
        title="The wallbox",
        options={CONF_CAPABILITY_TEST_WALLBOX: True, **options},
    )
    wallbox.add_to_hass(hass)
    assert await hass.config_entries.async_setup(wallbox.entry_id)
    await hass.async_block_till_done()
    await _poll(wallbox)
    return wallbox


async def _poll(wallbox: MockConfigEntry) -> None:
    await wallbox.runtime_data.wallbox.async_refresh()


def _issue(hass: HomeAssistant, wallbox: MockConfigEntry) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, wallbox_manager.issue_id(wallbox))


def _what(hass: HomeAssistant, wallbox: MockConfigEntry) -> str:
    issue = _issue(hass, wallbox)
    assert issue is not None and issue.translation_placeholders is not None
    return issue.translation_placeholders["what"]


async def test_a_port_with_no_wallbox_linked_probably_manages_this_one(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding[ev.ACCESS_PORT] = 161
    wallbox = await _load(hass, _inverter(hass), **STANDALONE)

    assert "The inverter" in _what(hass, wallbox)
    runner = wallbox.runtime_data.diagnosis
    for _ in range(management.STEADY_POLLS_FOR_STANDALONE):
        runner.wallbox_management.observe(16.0, charging=True)
    view = runner.wallbox_management_view()
    assert view["management"] == wallbox_manager.PROBABLY_MANAGED
    assert "33539" in view["management_detail"]


@pytest.mark.parametrize("port", [85, 0, 0xFFFF])
async def test_a_port_off_or_blank_says_nothing(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, port: int
) -> None:
    sungrow_unit.holding[ev.ACCESS_PORT] = port
    wallbox = await _load(hass, _inverter(hass), **STANDALONE)

    assert wallbox_manager.finding(hass, wallbox) is None
    assert _issue(hass, wallbox) is None


async def test_no_answer_yet_is_no_contradiction(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Nothing is written then: Configure says it, a repair would nag."""
    sungrow_unit.holding[ev.ACCESS_PORT] = 161
    wallbox = await _load(hass, _inverter(hass))

    assert wallbox_manager.finding(hass, wallbox) is not None
    assert _issue(hass, wallbox) is None
    result = await hass.config_entries.options.async_init(wallbox.entry_id)
    assert "The inverter" in result["description_placeholders"]["warning"]


async def test_naming_the_inverter_ends_it(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding[ev.ACCESS_PORT] = 161
    wallbox = await _load(hass, _inverter(hass), **STANDALONE)
    assert _issue(hass, wallbox) is not None

    hass.config_entries.async_update_entry(
        wallbox,
        options={CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MANAGED_BY: SERIAL},
    )
    await hass.async_block_till_done()
    await _poll(wallbox)

    assert _issue(hass, wallbox) is None
    view = wallbox.runtime_data.diagnosis.wallbox_management_view()
    assert view["management"] == management.MANAGED
    result = await hass.config_entries.options.async_init(wallbox.entry_id)
    assert result["description_placeholders"]["warning"] == ""


async def test_a_named_inverter_whose_port_goes_off_has_detached_it(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Seen while everything runs, as when the port is switched in the app."""
    sungrow_unit.holding[ev.ACCESS_PORT] = 161
    inverter = _inverter(hass)
    wallbox = await _load(hass, inverter, **{CONF_WALLBOX_MANAGED_BY: SERIAL})
    assert _issue(hass, wallbox) is None

    sungrow_unit.holding[ev.ACCESS_PORT] = 85
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=11))
    await hass.async_block_till_done()
    await _poll(wallbox)

    assert "Off" in _what(hass, wallbox)
    view = wallbox.runtime_data.diagnosis.wallbox_management_view()
    assert view["management"] == wallbox_manager.DETACHED


@pytest.mark.parametrize(
    ("status", "enabled", "reports"),
    [(1, 0xAA, True), (6, 0x55, True), (0, 0xAA, True), (0, 0x55, False)],
)
async def test_an_ihomemanager_that_reports_a_charger_probably_manages_it(
    hass: HomeAssistant,
    ihm: MockModbusUnit,
    status: int,
    enabled: int,
    reports: bool,
) -> None:
    ihm.input[reg(8552)] = status
    ihm.holding[reg(8049)] = enabled
    wallbox = await _load(hass, _ihomemanager(hass), **STANDALONE)

    assert (_issue(hass, wallbox) is not None) is reports
    if reports:
        assert "The iHomeManager" in _what(hass, wallbox)


async def test_an_entry_that_is_not_loaded_neither_raises_nor_clears(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A repair the owner ignored must not come back with every restart."""
    sungrow_unit.holding[ev.ACCESS_PORT] = 161
    inverter = _inverter(hass)
    wallbox = await _load(hass, inverter, **STANDALONE)
    ir.async_ignore_issue(hass, DOMAIN, wallbox_manager.issue_id(wallbox), True)

    assert await hass.config_entries.async_unload(inverter.entry_id)
    await _poll(wallbox)
    issue = _issue(hass, wallbox)
    assert issue is not None and issue.dismissed_version is not None

    assert await hass.config_entries.async_remove(inverter.entry_id)
    await _poll(wallbox)
    assert _issue(hass, wallbox) is None


async def test_the_start_of_an_extended_test_says_it(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding[ev.ACCESS_PORT] = 161
    wallbox = await _load(hass, _inverter(hass), **STANDALONE)
    runner = wallbox.runtime_data.diagnosis

    with patch(NOTIFY) as told:
        runner.async_announce_start(DIAGNOSIS_MODE_READ_ONLY)
        runner.async_announce_start(DIAGNOSIS_MODE_EXTENDED)
    read_only, extended = (call.args[1] for call in told.call_args_list)
    assert "The inverter" not in read_only
    assert "The inverter" in extended
