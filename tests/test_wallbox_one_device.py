"""One wallbox, one device: its own address first, the dongle only without one.

A wallbox with a network connection of its own is an entry of its own, over
TLS at unit 248. An inverter entry that finds the same wallbox at unit 3
behind its WiNet-S leaves it to that entry, removes the sub-device it made
before, and takes it back when that entry is deleted. The wallbox address
option an inverter entry once had is gone, with no migration of its device.
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_CAPABILITY_TEST_RESTART, DOMAIN
from custom_components.sungrow_modbus.entry_migration import (
    MINOR_VERSION,
    async_migrate_entry,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .conftest import SERIAL
from .one_device_helpers import (
    ENTRY_DATA,
    Units,
    inverter_entry,
    set_up_entries,
    wallbox_entry,
)
from .wallbox_helpers import DATA, WALLBOX_SERIAL

WALLBOX_DEVICE = (DOMAIN, f"{SERIAL}-wallbox")


def _sub_device(hass: HomeAssistant, entry: MockConfigEntry) -> bool:
    """Whether the inverter entry has its wallbox sub-device."""
    registry = dr.async_get(hass)
    return (
        registry.async_get_device_by_identifier(WALLBOX_DEVICE, entry.entry_id)
        is not None
    )


async def test_without_an_entry_of_its_own_the_dongle_carries_it(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    inverter = inverter_entry(hass)
    await set_up_entries(hass, Units(sungrow_unit), inverter)

    assert inverter.runtime_data.wallbox is not None
    assert inverter.runtime_data.wallbox_elsewhere is None
    assert _sub_device(hass, inverter)


async def test_an_inverter_entry_leaves_a_wallbox_to_its_own_entry(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Both set up: the wallbox is one device, its own entry's."""
    units = Units(sungrow_unit)
    wallbox = wallbox_entry(hass)
    inverter = inverter_entry(hass)
    await set_up_entries(hass, units, wallbox, inverter)

    assert wallbox.state is ConfigEntryState.LOADED
    assert inverter.state is ConfigEntryState.LOADED
    assert inverter.runtime_data.wallbox is None
    assert inverter.runtime_data.wallbox_elsewhere == WALLBOX_SERIAL
    assert not _sub_device(hass, inverter)
    own = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, f"{WALLBOX_SERIAL}-wallbox"), wallbox.entry_id
    )
    assert own is not None
    assert own.config_entry_id == wallbox.entry_id


async def test_adding_the_wallbox_entry_takes_it_from_the_inverter_entry(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """No restart needed: the inverter entry reloads and gives it up."""
    units = Units(sungrow_unit)
    inverter = inverter_entry(hass)
    await set_up_entries(hass, units, inverter)
    assert _sub_device(hass, inverter)

    wallbox = wallbox_entry(hass)
    await set_up_entries(hass, units, wallbox)

    assert inverter.state is ConfigEntryState.LOADED
    assert inverter.runtime_data.wallbox is None
    assert not _sub_device(hass, inverter)


async def test_deleting_the_wallbox_entry_hands_it_back_to_the_dongle(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    units = Units(sungrow_unit)
    wallbox = wallbox_entry(hass)
    inverter = inverter_entry(hass)
    await set_up_entries(hass, units, wallbox, inverter)
    assert inverter.runtime_data.wallbox is None

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", side_effect=units
    ):
        assert await hass.config_entries.async_remove(wallbox.entry_id)
        await hass.async_block_till_done()

    assert inverter.state is ConfigEntryState.LOADED
    assert inverter.runtime_data.wallbox is not None
    assert inverter.runtime_data.wallbox_elsewhere is None


async def test_the_migration_drops_the_wallbox_options_and_their_device(
    hass: HomeAssistant,
) -> None:
    """Minor version 3: the address option, the leave and the cap go."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        minor_version=2,
        unique_id=SERIAL,
        data=ENTRY_DATA,
        options={
            "wallbox_host": "192.0.2.23",
            "capability_test_wallbox": True,
            "wallbox_max_amps": 16,
            CONF_CAPABILITY_TEST_RESTART: False,
        },
    )
    entry.add_to_hass(hass)
    registry = dr.async_get(hass)
    registry.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={WALLBOX_DEVICE}
    )

    assert await async_migrate_entry(hass, entry)

    assert entry.minor_version == MINOR_VERSION
    assert entry.options == {CONF_CAPABILITY_TEST_RESTART: False}
    assert not _sub_device(hass, entry)


async def test_the_migration_keeps_a_dongle_wallbox_and_a_wallbox_entry(
    hass: HomeAssistant,
) -> None:
    """No address option, no device removed; a wallbox entry keeps its leave."""
    inverter = MockConfigEntry(
        domain=DOMAIN, version=1, minor_version=2, unique_id=SERIAL, data=ENTRY_DATA
    )
    inverter.add_to_hass(hass)
    dr.async_get(hass).async_get_or_create(
        config_entry_id=inverter.entry_id, identifiers={WALLBOX_DEVICE}
    )
    wallbox = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        minor_version=2,
        unique_id=WALLBOX_SERIAL,
        data=DATA,
        options={"capability_test_wallbox": True, "wallbox_max_amps": 16},
    )
    wallbox.add_to_hass(hass)

    assert await async_migrate_entry(hass, inverter)
    assert await async_migrate_entry(hass, wallbox)

    assert _sub_device(hass, inverter)
    assert wallbox.options == {
        "capability_test_wallbox": True,
        "wallbox_max_amps": 16,
    }
    assert wallbox.minor_version == MINOR_VERSION


async def test_an_inverter_entry_offers_no_wallbox_address(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Only the managed test of the wallbox behind its dongle, and its cap."""
    inverter = inverter_entry(hass)
    await set_up_entries(hass, Units(sungrow_unit), inverter)

    result = await hass.config_entries.options.async_init(inverter.entry_id)

    fields = {
        str(key)
        for section in result["data_schema"].schema.values()
        for key in getattr(getattr(section, "schema", None), "schema", {})
    }
    assert fields
    assert not fields & {"wallbox_host", "wallbox_standalone", "wallbox_managed_by"}
    assert {"capability_test_wallbox", "wallbox_max_amps"} <= fields
