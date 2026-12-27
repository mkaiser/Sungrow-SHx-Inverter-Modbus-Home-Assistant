"""The SBR pack as its own device, and the two gates in front of its entities.

The pack's registers are not in the YAML package's main file, because they
live in its `additional_sensors/`, an opt-in file a user copies in by hand.
This file holds the pack's descriptions to its components.

The two gates are the substance. A pack answers or it does not, and
*separately* its cell block answers or it does not -- measured on one SBR096
read both ways within seconds, where a WiNet-S refused the cell block with
exception 0x02 while the pack block answered identical values, and at a
second house a different dongle firmware answered that block with **zeros**.
Zeros are the dangerous one: they decode to values, and nothing ever removes
an entity.
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection import (
    IllegalDataAddressError,
    ModbusConnectionError,
    ModbusTimeoutError,
)
from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.battery_descriptions import (
    BATTERY_DESCRIPTIONS,
    CELL_DESCRIPTIONS,
    MODULE_DESCRIPTIONS,
    PACK_DESCRIPTIONS,
)
from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from custom_components.sungrow_modbus.coordinator import GROWTH_RELOADS, UNSETTLED_POLLS
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT, STATE_UNAVAILABLE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from sungrow_modbus.battery.registers import (
    SbrBatteryCells,
    SbrBatteryModules,
    SbrBatteryPack,
)

from .conftest import SERIAL, encode_string

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

#: What one SBR096 said at unit 200 on 2026-09-09, over the inverter's own LAN
#: port -- the only path that answers the cell block at all.
PACK_WORDS = {
    10740: 2000,
    10741: 1,
    10742: 217,
    10743: 1000,
    10744: 96,
    10745: 58023,
    10746: 0,
    10747: 54276,
    10748: 0,
}
CELL_WORDS = {
    10756: 33507,
    10757: 260,
    10758: 33436,
    10759: 275,
    10760: 222,
    10761: 770,
    10762: 211,
    10763: 257,
}


#: The pack's own unique ids, which is how its entities are told from the
#: inverter's. A substring match does not work: the inverter has
#: `battery_charging` and `battery_level` of its own.
PACK_UNIQUE_IDS = frozenset(f"{SERIAL}_{d.key}" for d in BATTERY_DESCRIPTIONS)


def _pack_entities(hass: HomeAssistant, entry_id: str) -> list:
    """Return the registry entries that belong to the pack."""
    return [
        item
        for item in er.async_entries_for_config_entry(er.async_get(hass), entry_id)
        if item.unique_id in PACK_UNIQUE_IDS
    ]


def _pack(words: dict[int, int]) -> MockModbusUnit:
    """Return a mock unit answering as a pack on its own unit id."""
    unit = MockModbusConnection().for_unit(200)
    unit.input = dict(words)
    unit.holding = {}
    return unit


#: Register 5639's address, where the **inverter** reports the pack's size.
#:
#: The pack does not report its own capacity anywhere in its seventeen
#: registers -- checked, the whole 10740-10789 band was read -- so the model
#: name comes from the inverter's view of it. 960 is 9.6 kWh, an SBR096.
CAPACITY_ADDRESS = 5638


async def _setup(
    hass: HomeAssistant,
    inverter: MockModbusUnit,
    pack: MockModbusUnit | None,
    capacity: int | None = 960,
) -> MockConfigEntry:
    """Set up an entry where unit 200 answers as `pack`, or answers nothing."""
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    if capacity is not None:
        inverter.input[CAPACITY_ADDRESS] = capacity

    def units(_hass, _entry, _params, unit_id):
        # The real `async_get_unit` hands out a handle per unit id on one
        # shared connection, which is what makes a pack reachable without a
        # second Modbus session -- a Sungrow accepts very few at once.
        if unit_id == 1:
            return inverter
        if pack is not None and unit_id == 200:
            return pack
        return _pack({})

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", side_effect=units
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


@pytest.mark.parametrize("description", BATTERY_DESCRIPTIONS, ids=lambda d: d.key)
def test_every_description_names_a_field_that_exists(description) -> None:
    """The guard generation gives the other descriptions for free.

    A typo in a hand-written `field` is an `AttributeError` at the moment
    somebody's battery is first polled, which is a long way from here.
    Properties count as well as registers: the packed position words become
    a module and a cell through properties on the component, and those are
    the values worth having.
    """
    components = {
        "pack": SbrBatteryPack,
        "cells": SbrBatteryCells,
        "modules": SbrBatteryModules,
    }
    klass = components[description.component]
    declared = description.field in vars(klass)
    computed = isinstance(getattr(klass, description.field, None), property)
    assert declared or computed, (
        f"{description.key} reads {description.component}.{description.field}, "
        "which is neither a field nor a property"
    )


def test_no_key_collides_with_one_of_the_inverters() -> None:
    """The unique id is the inverter's serial plus the key, for both devices.

    So a key shared between the pack and the inverter would be two entities
    claiming one unique_id, and Home Assistant would drop whichever lost the
    race. Nothing prefixes them apart -- an extra `battery_` was tried and
    removed, because every key here already starts with `battery_` while the
    inverter has `battery_charging` and `battery_level` of its own, which
    left the two sets indistinguishable by prefix.
    """
    from custom_components.sungrow_modbus.sensor_descriptions import SENSOR_DESCRIPTIONS

    keys = [d.key for d in BATTERY_DESCRIPTIONS]
    assert len(keys) == len(set(keys)), "a key is repeated within the pack's own"
    shared = set(keys) & {d.key for d in SENSOR_DESCRIPTIONS}
    assert not shared, f"these keys exist on both devices: {sorted(shared)}"


async def test_a_pack_that_answers_becomes_its_own_device(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Its own device, hung off the inverter rather than merged into it.

    Its own hardware, its own firmware, and its own failure: a dongle can
    lose the pack's cell block while the inverter answers everything. The
    identifier is the inverter's serial with a suffix, because an SBR reports
    no serial of its own -- the whole 10740-10789 band was read and there is
    none in it.
    """
    entry = await _setup(hass, sungrow_unit, _pack({**PACK_WORDS, **CELL_WORDS}))
    assert entry.state is ConfigEntryState.LOADED

    registry = dr.async_get(hass)
    pack = registry.async_get_device_by_identifier(
        (DOMAIN, f"{SERIAL}-battery"), entry.entry_id
    )
    assert pack is not None
    assert pack.manufacturer == "Sungrow"
    # Named from the capacity the *inverter* reports, since the pack does not
    # report its own size anywhere in its registers.
    assert pack.model == "SBR096"
    assert pack.name == "SBR096"

    inverter = registry.async_get_device_by_identifier((DOMAIN, SERIAL), entry.entry_id)
    assert inverter is not None
    assert pack.via_device_id == inverter.id, "the pack belongs under the inverter"


async def test_the_pack_reports_what_it_read(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The values, end to end, from register words to entity states."""
    await _setup(hass, sungrow_unit, _pack({**PACK_WORDS, **CELL_WORDS}))

    entry = next(iter(hass.config_entries.async_entries(DOMAIN)))
    readings = {
        item.entity_id: state.state
        for item in _pack_entities(hass, entry.entry_id)
        if (state := hass.states.get(item.entity_id))
    }
    assert readings, "no battery entities were created"

    def one(fragment: str) -> str:
        matches = [v for k, v in readings.items() if fragment in k]
        assert len(matches) == 1, (fragment, sorted(readings))
        return matches[0]

    assert float(one("pack_voltage")) == pytest.approx(200.0)
    assert float(one("pack_level")) == pytest.approx(100.0)
    assert float(one("pack_state_of_health")) == pytest.approx(96)
    assert float(one("highest_cell_voltage")) == pytest.approx(3.3507)
    # The unpacked halves: 260 is 0x0104, so module 1 and cell 4 -- and the
    # reading that proves the encoding is in `SbrBatteryCells`.
    assert int(float(one("module_with_highest_cell"))) == 1
    assert int(float(one("highest_cell_number"))) == 4


async def test_no_pack_means_no_battery_entities(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The common case, and it must not fail the entry.

    Most installations have no Sungrow pack. The inverter's own battery
    entities are unaffected either way -- those read the inverter's view of a
    battery, which is a different set of registers on a different unit.
    """
    entry = await _setup(hass, sungrow_unit, None)

    assert entry.state is ConfigEntryState.LOADED
    assert _pack_entities(hass, entry.entry_id) == []
    # And no orphan device.
    assert (
        dr.async_get(hass).async_get_device_by_identifier(
            (DOMAIN, f"{SERIAL}-battery"), entry.entry_id
        )
        is None
    )


async def test_a_cell_block_of_zeros_creates_no_cell_entities(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Measured at bar12: one dongle firmware answers this block with zeros.

    The read succeeds, so a gate on "did it answer" would pass, and every
    cell entity would then report 0 V and module 0 for the life of the
    install -- with no recovery, because nothing ever removes an entity. The
    pack summary must still be created, because it read true.
    """
    entry = await _setup(
        hass,
        sungrow_unit,
        _pack({**PACK_WORDS, **dict.fromkeys(CELL_WORDS, 0)}),
    )
    assert entry.state is ConfigEntryState.LOADED

    created = {
        item.unique_id.removeprefix(f"{SERIAL}_")
        for item in _pack_entities(hass, entry.entry_id)
    }
    assert created == {d.key for d in PACK_DESCRIPTIONS}, (
        "the pack summary read true and must exist"
    )
    assert not created & {d.key for d in CELL_DESCRIPTIONS}, (
        "a block of zeros is not evidence of cell data"
    )


async def test_a_pack_whose_size_the_inverter_does_not_report_is_still_a_device(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """It is called "Battery", and its entities exist all the same.

    The model name comes from register 5639 on the *inverter*, so a pack is
    nameable only where that reads a capacity matching the datasheet table --
    and a pack matching no entry is `battery-sungrow` rather than
    `battery-sbr096` in a diagnosis's filename. What must not
    happen is the readings being withheld because the name could not be
    derived: these are the pack's own registers, and they read the same
    whatever the table says.
    """
    entry = await _setup(
        hass,
        sungrow_unit,
        _pack({**PACK_WORDS, **CELL_WORDS}),
        capacity=None,
    )
    assert entry.state is ConfigEntryState.LOADED

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, f"{SERIAL}-battery"), entry.entry_id
    )
    assert device is not None
    assert device.model == "Battery"
    assert len(_pack_entities(hass, entry.entry_id)) == len(
        PACK_DESCRIPTIONS + CELL_DESCRIPTIONS
    )


async def test_a_diagnosis_reads_the_module_block_the_poll_leaves_alone(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The document's pack section is the terminal diagnosis's, modules included.

    The poll leaves the per-module block alone while none of its entities
    exists or is enabled -- here no cell type is non-zero, so there are none; setup
    reads it once to count the modules. A diagnosis reads it too, and the
    section it publishes is the one `sungrow_diagnosis.py` writes.
    """
    from custom_components.sungrow_modbus.diagnosis_document import async_build

    # Protocol addresses, one below the register numbers 10765 and 10766.
    module_words = {10764: 33507, 10765: 33484}
    entry = await _setup(
        hass, sungrow_unit, _pack({**PACK_WORDS, **CELL_WORDS, **module_words})
    )
    battery = entry.runtime_data.battery.device
    assert not battery.poll_modules, "the poll reads it"

    section = (await async_build(hass, entry))["battery_pack"]

    assert section["unit"] == 200
    values = section["readings"]["values"]
    assert values["max_cell_voltage_module_1"] == pytest.approx(3.3507)
    assert values["max_cell_module"] == 1
    assert section["readings"]["components_that_did_not_answer"] == []


#: Two fitted modules of eight, as protocol addresses: highest cells at
#: 10764-10771, lowest at 10772-10779, cell types at 10780-10787.
MODULE_WORDS = {
    10764: 33507,
    10765: 33484,
    10772: 33436,
    10773: 33448,
    10780: 66,
    10781: 66,
}


def _module_keys(*modules: int) -> set[str]:
    """Return the keys of these modules' entities."""
    return {d.key for module in modules for d in MODULE_DESCRIPTIONS[module]}


async def test_each_fitted_module_gets_two_enabled_diagnostic_entities(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Only modules 1 and 2: the six empty slots read 0 V, not a measurement.

    Enabled, because they were read (#827), so a first setup polls the block
    and they carry values at once.
    """
    entry = await _setup(
        hass, sungrow_unit, _pack({**PACK_WORDS, **CELL_WORDS, **MODULE_WORDS})
    )
    assert entry.runtime_data.battery_modules == (1, 2)

    module_entities = {
        item.unique_id.removeprefix(f"{SERIAL}_"): item
        for item in _pack_entities(hass, entry.entry_id)
        if item.unique_id.removeprefix(f"{SERIAL}_") in _module_keys(*range(1, 9))
    }
    assert set(module_entities) == _module_keys(1, 2)
    for item in module_entities.values():
        assert item.disabled_by is None
        assert item.entity_category is EntityCategory.DIAGNOSTIC
    assert entry.runtime_data.battery.device.poll_modules
    state = hass.states.get(
        module_entities["battery_module_2_min_cell_voltage"].entity_id
    )
    assert state is not None
    assert float(state.state) == pytest.approx(3.3448)


async def test_module_entities_the_owner_disabled_leave_the_block_unpolled(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Disabling every one of them reloads the entry, which then skips the read."""
    pack = _pack({**PACK_WORDS, **CELL_WORDS, **MODULE_WORDS})
    entry = await _setup(hass, sungrow_unit, pack)
    registry = er.async_get(hass)
    for key in _module_keys(1, 2):
        entity_id = registry.async_get_entity_id("sensor", DOMAIN, f"{SERIAL}_{key}")
        assert entity_id is not None
        registry.async_update_entity(
            entity_id, disabled_by=er.RegistryEntryDisabler.USER
        )

    def units(_hass, _entry, _params, unit_id):
        return sungrow_unit if unit_id == 1 else pack

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", side_effect=units
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    assert not entry.runtime_data.battery.device.poll_modules


async def test_one_enabled_module_entity_keeps_the_block_polled(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """With all but one disabled by the owner, the reload still polls the block."""
    pack = _pack({**PACK_WORDS, **CELL_WORDS, **MODULE_WORDS})
    entry = await _setup(hass, sungrow_unit, pack)
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{SERIAL}_battery_module_2_min_cell_voltage"
    )
    assert entity_id is not None
    for key in _module_keys(1, 2) - {"battery_module_2_min_cell_voltage"}:
        other = registry.async_get_entity_id("sensor", DOMAIN, f"{SERIAL}_{key}")
        assert other is not None
        registry.async_update_entity(other, disabled_by=er.RegistryEntryDisabler.USER)

    def units(_hass, _entry, _params, unit_id):
        return sungrow_unit if unit_id == 1 else pack

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", side_effect=units
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.runtime_data.battery.device.poll_modules
    state = hass.states.get(entity_id)
    assert state is not None
    assert float(state.state) == pytest.approx(3.3448)


async def test_a_module_block_of_zeros_creates_no_module_entities(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A dongle's zeros give no cell type, so no module is fitted."""
    entry = await _setup(
        hass,
        sungrow_unit,
        _pack({**PACK_WORDS, **CELL_WORDS, **dict.fromkeys(MODULE_WORDS, 0)}),
    )
    assert entry.runtime_data.battery_modules == ()
    created = {
        item.unique_id.removeprefix(f"{SERIAL}_")
        for item in _pack_entities(hass, entry.entry_id)
    }
    assert not created & _module_keys(*range(1, 9))


async def test_an_sbr_on_its_own_unit_grants_the_sungrow_battery_capability(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The pack answers and 5639 names an SBR.

    Its write bounds now come from the datasheet rather than from BMS current
    times voltage.
    """
    from sungrow_modbus import Capability

    entry = await _setup(hass, sungrow_unit, _pack({**PACK_WORDS, **CELL_WORDS}))

    assert Capability.SUNGROW_BATTERY in entry.runtime_data.capabilities


async def test_an_sbh_takes_its_datasheet_power(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Mike Grant's SBH200 in the cold: 7 A of charge at 289 V was 2023 W.

    The firmware string names the family and 5639 the size, so the number
    offers the datasheet's 11880 W.
    """
    sungrow_unit.input.update({5627: 150, 5634: 7, 5635: 39, 13019: 2890})
    sungrow_unit.input[13279] = encode_string("SBHBCU-S_22011.04.09", 15)
    sungrow_unit.holding.update({33046: 100, 33047: 100})
    await _setup(hass, sungrow_unit, _pack(PACK_WORDS), capacity=2027)

    for number in ("charging", "discharging"):
        state = hass.states.get(f"number.sh10rt_battery_max_{number}_power")
        assert state.attributes["max"] == 11880


async def test_an_sbr064_on_an_sh_rt_is_offered_20_a(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Sungrow allows it 20 A there; a higher limit already set still shows."""
    sungrow_unit.input.update({5634: 30, 5635: 30, 13019: 1300})
    sungrow_unit.input[13279] = encode_string("SBRBCU-S_22011.01.30", 15)
    sungrow_unit.holding.update({33046: 270, 33047: 270})
    await _setup(hass, sungrow_unit, _pack(PACK_WORDS), capacity=640)

    for number in ("charging", "discharging"):
        state = hass.states.get(f"number.sh10rt_battery_max_{number}_power")
        assert state.attributes["max"] == 2160
        assert float(state.state) == 2700


async def test_a_large_pack_lifts_the_limits_but_not_the_forced_power(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """An SBR256 on an SH10RT: 10600 W by the datasheet, 10000 W by 5628."""
    sungrow_unit.input.update({5627: 100, 5634: 30, 5635: 30, 13019: 5000})
    sungrow_unit.input[13279] = encode_string("SBRBCU-S_22011.01.30", 15)
    sungrow_unit.holding.update({13051: 1000, 33046: 500, 33047: 500})
    await _setup(hass, sungrow_unit, _pack(PACK_WORDS), capacity=2560)

    def most(key: str) -> float:
        return hass.states.get(f"number.sh10rt_{key}").attributes["max"]

    assert most("battery_max_charging_power") == 10600
    assert most("battery_max_discharging_power") == 10600
    assert most("battery_forced_charge_discharge_power") == 10000


async def test_no_pack_grants_no_sungrow_battery_capability(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """An SBR's capacity alone could be a third-party pack of the same size."""
    from sungrow_modbus import Capability

    entry = await _setup(hass, sungrow_unit, None)

    assert Capability.SUNGROW_BATTERY not in entry.runtime_data.capabilities


async def test_a_pack_that_is_gone_can_be_deleted_and_one_that_answers_cannot(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The `stale-devices` rule, for the owner to act on.

    A pack that misses one setup may answer at the next, so nothing removes
    its device on its own; deleting it is the owner's call, and only once
    this entry no longer finds it. The inverter is never deletable.
    """
    from custom_components.sungrow_modbus import async_remove_config_entry_device

    entry = await _setup(hass, sungrow_unit, _pack({**PACK_WORDS, **CELL_WORDS}))
    registry = dr.async_get(hass)
    pack = registry.async_get_device_by_identifier(
        (DOMAIN, f"{SERIAL}-battery"), entry.entry_id
    )
    inverter = registry.async_get_device_by_identifier((DOMAIN, SERIAL), entry.entry_id)
    assert pack is not None and inverter is not None
    assert not await async_remove_config_entry_device(hass, entry, pack)
    assert not await async_remove_config_entry_device(hass, entry, inverter)

    assert await hass.config_entries.async_unload(entry.entry_id)
    # Not loaded: this setup has said nothing about what it finds, so nothing
    # is deletable -- the hook is called whatever the entry's state.
    if hasattr(entry, "runtime_data"):
        del entry.runtime_data
    assert not await async_remove_config_entry_device(hass, entry, pack)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        side_effect=lambda _h, _e, _p, unit_id: (
            sungrow_unit if unit_id == 1 else _pack({})
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.runtime_data.battery is None
    assert await async_remove_config_entry_device(hass, entry, pack)
    assert not await async_remove_config_entry_device(hass, entry, inverter)


# -- a read lost at setup ---------------------------------------------------------
#
# What entities a pack gets is decided from its first read. A timeout there is
# not an answer, and must not cost the entities until somebody reloads.


def _lose(pack: MockModbusUnit, address: int) -> None:
    pack.fail_read(address, ModbusTimeoutError("no answer"), register_type="input")


def _answer(pack: MockModbusUnit, address: int) -> None:
    pack.fail_read(address, None, register_type="input")


async def test_a_cell_block_lost_at_setup_reloads_once_it_answers(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    pack = _pack({**PACK_WORDS, **CELL_WORDS})
    _lose(pack, 10756)
    entry = await _setup(hass, sungrow_unit, pack)
    coordinator = entry.runtime_data.battery
    assert not entry.runtime_data.battery_has_cells

    with patch.object(hass.config_entries, "async_schedule_reload") as reload:
        await coordinator.async_refresh()
        reload.assert_not_called()

        _answer(pack, 10756)
        await coordinator.async_refresh()
        await coordinator.async_refresh()
    reload.assert_called_once_with(entry.entry_id)


async def test_a_cell_block_missed_again_after_its_reload_is_only_named(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A block empty at every setup and full afterwards must not reload for ever."""
    pack = _pack({**PACK_WORDS, **CELL_WORDS})
    _lose(pack, 10756)
    entry = await _setup(hass, sungrow_unit, pack)
    hass.data[GROWTH_RELOADS] = {(entry.entry_id, "battery", "its cell data")}
    _answer(pack, 10756)

    with patch.object(hass.config_entries, "async_schedule_reload") as reload:
        await entry.runtime_data.battery.async_refresh()
    reload.assert_not_called()
    assert "reload the integration" in caplog.text


async def test_a_module_block_lost_at_setup_is_asked_again_and_reloads(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """No module entity exists yet, so nothing else would keep the block polled."""
    pack = _pack({**PACK_WORDS, **CELL_WORDS, **MODULE_WORDS})
    _lose(pack, 10764)
    entry = await _setup(hass, sungrow_unit, pack)
    coordinator = entry.runtime_data.battery
    assert entry.runtime_data.battery_modules == ()
    assert coordinator.modules_unread
    assert coordinator.device.poll_modules

    _answer(pack, 10764)
    with patch.object(hass.config_entries, "async_schedule_reload") as reload:
        await coordinator.async_refresh()
    reload.assert_called_once_with(entry.entry_id)
    assert not coordinator.modules_unread


async def test_a_module_block_that_is_refused_is_not_asked_again(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A refusal is an answer: a dongle that never forwards the block."""
    pack = _pack({**PACK_WORDS, **CELL_WORDS, **MODULE_WORDS})
    pack.fail_read(10764, IllegalDataAddressError(), register_type="input")
    entry = await _setup(hass, sungrow_unit, pack)
    coordinator = entry.runtime_data.battery

    assert entry.runtime_data.battery_modules == ()
    assert not coordinator.modules_unread
    assert not coordinator.device.poll_modules


async def test_a_module_block_that_never_answers_is_given_up(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Not a timeout on every poll for good."""
    pack = _pack({**PACK_WORDS, **CELL_WORDS, **MODULE_WORDS})
    _lose(pack, 10764)
    entry = await _setup(hass, sungrow_unit, pack)
    coordinator = entry.runtime_data.battery

    with patch.object(hass.config_entries, "async_schedule_reload") as reload:
        for _ in range(coordinator.MODULE_RETRIES):
            assert coordinator.device.poll_modules
            await coordinator.async_refresh()
    assert not coordinator.device.poll_modules
    assert not coordinator.modules_unread
    reload.assert_not_called()


# -- the inverter's session reset during the pack's read (#826) ---------------------
#
# The pack is read over the inverter's connection. An SH10RT-V112 resets a lone
# client's session every few minutes, and the read in flight gets no answer:
# about once a night that was the pack's, whose entities then went unavailable
# with a warning.


def _voltage_state(hass: HomeAssistant) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{SERIAL}_battery_pack_voltage"
    )
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state is not None
    return state.state


@pytest.mark.parametrize(
    "error", [ModbusTimeoutError("Response timeout"), ModbusConnectionError("lost")]
)
async def test_a_pack_read_lost_to_a_session_reset_is_asked_again_in_the_same_poll(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    caplog: pytest.LogCaptureFixture,
    error: Exception,
) -> None:
    pack = _pack({**PACK_WORDS, **CELL_WORDS})
    entry = await _setup(hass, sungrow_unit, pack)
    before = _voltage_state(hass)
    read = pack.read_input_registers
    lost: list[int] = []

    async def reset_once(address: int, count: int) -> list[int]:
        if address == 10740 and not lost:
            lost.append(address)
            raise error
        return await read(address, count)

    caplog.clear()
    with patch.object(pack, "read_input_registers", reset_once):
        await entry.runtime_data.battery.async_refresh()
        await hass.async_block_till_done()

    assert lost == [10740]
    assert _voltage_state(hass) == before
    assert "did not answer" not in caplog.text


async def test_a_pack_that_stays_silent_keeps_its_values_for_a_few_polls(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """While the inverter answers: then it is the pack, and it goes."""
    pack = _pack({**PACK_WORDS, **CELL_WORDS})
    entry = await _setup(hass, sungrow_unit, pack)
    coordinator = entry.runtime_data.battery
    before = _voltage_state(hass)

    for _ in range(UNSETTLED_POLLS - 1):
        # A fresh error each poll, as a real timeout is.
        pack.fail_read(10740, ModbusTimeoutError("no answer"), register_type="input")
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        assert _voltage_state(hass) == before
    pack.fail_read(10740, ModbusTimeoutError("no answer"), register_type="input")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _voltage_state(hass) == STATE_UNAVAILABLE

    pack.fail_read(10740, None, register_type="input")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _voltage_state(hass) == before


async def test_a_pack_goes_with_an_inverter_that_does_not_come_back(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Nobody vouches for the link: nothing is kept."""
    pack = _pack({**PACK_WORDS, **CELL_WORDS})
    entry = await _setup(hass, sungrow_unit, pack)
    coordinator = entry.runtime_data.battery

    pack.fail_read(10740, ModbusTimeoutError("no answer"), register_type="input")
    sungrow_unit.fail_requests(ModbusTimeoutError("no answer"))
    await coordinator.async_refresh()
    await hass.async_block_till_done()

    assert not coordinator.last_update_success
    assert _voltage_state(hass) == STATE_UNAVAILABLE


async def test_a_refusal_takes_the_packs_entities_at_once(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """An exception response is an answer, and is not asked again."""
    pack = _pack({**PACK_WORDS, **CELL_WORDS})
    entry = await _setup(hass, sungrow_unit, pack)
    reads = len(pack.read_events)

    pack.fail_read(10740, IllegalDataAddressError(), register_type="input")
    await entry.runtime_data.battery.async_refresh()
    await hass.async_block_till_done()

    assert _voltage_state(hass) == STATE_UNAVAILABLE
    assert [event.address for event in pack.read_events[reads:]].count(10740) == 1
