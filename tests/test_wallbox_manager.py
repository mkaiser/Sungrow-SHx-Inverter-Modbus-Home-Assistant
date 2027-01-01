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
from homeassistant.config_entries import ConfigEntryDisabler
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


@pytest.fixture
def wallbox_unit() -> MockModbusUnit:
    """Return the wallbox's unit, at its own address over TLS."""
    return tls_wallbox()


@pytest.fixture(autouse=True)
def ihm(sungrow_unit: MockModbusUnit, wallbox_unit: MockModbusUnit):
    """Each entry its own device; yields the iHomeManager's unit."""
    wallbox, manager = wallbox_unit, unit_247(KIND_IHOMEMANAGER)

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
    assert issue is not None and issue.translation_key is not None
    # One issue per finding, its words the translation's (`texts.py`).
    return issue.translation_key


async def test_a_port_with_no_wallbox_linked_probably_manages_this_one(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding[ev.ACCESS_PORT] = 161
    wallbox = await _load(hass, _inverter(hass), **STANDALONE)

    assert _what(hass, wallbox) == "wallbox_manager_inverter"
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
    assert result["errors"] == {"base": "wallbox_manager_inverter"}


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
    assert result["errors"] == {}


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

    assert _what(hass, wallbox) == "wallbox_manager_detached"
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
        assert _what(hass, wallbox) == "wallbox_manager_ihomemanager"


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


# -- the proof by power (8594 against 21308) ---------------------------------


@pytest.mark.parametrize(
    ("own", "charger", "said"),
    [
        (7200, 7100, wallbox_manager.SAME_CHARGER),
        (1400, 1650, wallbox_manager.SAME_CHARGER),
        (7200, 6000, None),
        (7200, 0, wallbox_manager.OTHER_CHARGER),
        (7200, -50, wallbox_manager.OTHER_CHARGER),
        (500, 0, None),
        (None, 7100, None),
        (7200, None, None),
    ],
)
def test_one_pair_of_readings(
    own: int | None, charger: int | None, said: str | None
) -> None:
    """Below a charge, or far apart and both delivering, it says nothing."""
    assert wallbox_manager.compare(own, charger) == said


def _powers(
    wallbox_unit: MockModbusUnit, ihm: MockModbusUnit, own: int, charger: int
) -> None:
    wallbox_unit.input[reg(21308)] = own & 0xFFFF
    wallbox_unit.input[reg(21309)] = own >> 16
    word = charger & 0xFFFFFFFF
    ihm.input[reg(8594)] = word & 0xFFFF
    ihm.input[reg(8595)] = word >> 16


async def _polls(
    hass: HomeAssistant, manager: MockConfigEntry, wallbox: MockConfigEntry, n: int
) -> None:
    for _ in range(n):
        for coordinator in manager.runtime_data.ihomemanager.values():
            await coordinator.async_refresh()
        await _poll(wallbox)
    await hass.async_block_till_done()


async def test_the_same_power_during_a_charge_proves_the_ihomemanager_manages_it(
    hass: HomeAssistant, ihm: MockModbusUnit, wallbox_unit: MockModbusUnit
) -> None:
    ihm.input[reg(8552)] = 1
    manager = _ihomemanager(hass)
    wallbox = await _load(hass, manager, **STANDALONE)
    assert (
        wallbox_manager.finding(hass, wallbox).state == wallbox_manager.PROBABLY_MANAGED
    )

    _powers(wallbox_unit, ihm, 7200, 7150)
    await _polls(hass, manager, wallbox, wallbox_manager.POLLS_FOR_VERDICT - 1)
    assert (
        wallbox_manager.finding(hass, wallbox).state == wallbox_manager.PROBABLY_MANAGED
    )
    await _polls(hass, manager, wallbox, 1)

    found = wallbox_manager.finding(hass, wallbox)
    assert found.state == management.MANAGED
    assert "7200 W" in found.detail and "7150 W" in found.detail
    assert _what(hass, wallbox) == "wallbox_manager_ihomemanager_proven"
    view = wallbox.runtime_data.diagnosis.wallbox_management_view()
    assert view["management"] == management.MANAGED

    # The car done, the proof stands.
    _powers(wallbox_unit, ihm, 0, 0)
    await _polls(hass, manager, wallbox, wallbox_manager.POLLS_FOR_VERDICT)
    assert wallbox_manager.finding(hass, wallbox).state == management.MANAGED


async def test_an_idle_ihomemanager_charger_while_this_one_charges_is_another(
    hass: HomeAssistant, ihm: MockModbusUnit, wallbox_unit: MockModbusUnit
) -> None:
    ihm.input[reg(8552)] = 1
    manager = _ihomemanager(hass)
    wallbox = await _load(hass, manager, **STANDALONE)
    assert _issue(hass, wallbox) is not None

    _powers(wallbox_unit, ihm, 7200, 0)
    await _polls(hass, manager, wallbox, wallbox_manager.POLLS_FOR_VERDICT)

    assert wallbox_manager.finding(hass, wallbox) is None
    assert _issue(hass, wallbox) is None


async def test_a_poll_that_says_nothing_breaks_the_row(
    hass: HomeAssistant, ihm: MockModbusUnit, wallbox_unit: MockModbusUnit
) -> None:
    ihm.input[reg(8552)] = 1
    manager = _ihomemanager(hass)
    wallbox = await _load(hass, manager, **STANDALONE)

    for _ in range(wallbox_manager.POLLS_FOR_VERDICT):
        _powers(wallbox_unit, ihm, 7200, 7150)
        await _polls(hass, manager, wallbox, wallbox_manager.POLLS_FOR_VERDICT - 1)
        _powers(wallbox_unit, ihm, 7200, 4000)
        await _polls(hass, manager, wallbox, 1)

    assert (
        wallbox_manager.finding(hass, wallbox).state == wallbox_manager.PROBABLY_MANAGED
    )


# -- an iHomeManager uses the wallbox too (#816) ------------------------------


def _beside(hass: HomeAssistant, wallbox: MockConfigEntry) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(
        DOMAIN, wallbox_manager.beside_issue_id(wallbox)
    )


async def test_a_wallbox_an_ihomemanager_drives_is_said_to_be_shared(
    hass: HomeAssistant, ihm: MockModbusUnit
) -> None:
    """Whatever the owner answered; gone with the connection, kept by a reload."""
    ihm.input[reg(8552)] = 1
    manager = _ihomemanager(hass)
    wallbox = await _load(hass, manager)
    issue = _beside(hass, wallbox)
    assert issue is not None
    assert issue.translation_placeholders == {
        "name": wallbox.title,
        "manager": manager.title,
    }
    assert _issue(hass, wallbox) is None

    ir.async_ignore_issue(hass, DOMAIN, wallbox_manager.beside_issue_id(wallbox), True)
    assert await hass.config_entries.async_reload(wallbox.entry_id)
    issue = _beside(hass, wallbox)
    assert issue is not None and issue.dismissed_version is not None

    await hass.config_entries.async_set_disabled_by(
        wallbox.entry_id, ConfigEntryDisabler.USER
    )
    await hass.async_block_till_done()
    assert _beside(hass, wallbox) is None


async def test_no_charger_at_the_ihomemanager_says_nothing_of_sharing(
    hass: HomeAssistant, ihm: MockModbusUnit
) -> None:
    ihm.input[reg(8552)] = 0
    ihm.holding[reg(8049)] = 0x55
    assert _beside(hass, await _load(hass, _ihomemanager(hass))) is None
