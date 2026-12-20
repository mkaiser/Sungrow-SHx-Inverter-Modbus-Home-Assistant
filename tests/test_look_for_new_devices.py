"""*Look for new devices*: a battery or wallbox fitted later, found on request.

Setup looks for both; nothing looks again in the background, because each
look costs sessions on an inverter that grants very few. The button reloads
the entry, which is the look (`test_silent_units.py` has what it forgets), and
refuses while a capability test holds the controls, which a reload would end in
the middle of its writes.
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from custom_components.sungrow_modbus.write_owner import async_test_owns_writes
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN, SERVICE_PRESS
from homeassistant.const import ATTR_ENTITY_ID, CONF_HOST, CONF_PORT, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er

from .conftest import SERIAL

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}


@pytest.fixture
async def entry(hass: HomeAssistant, sungrow_unit: MockModbusUnit) -> MockConfigEntry:
    """Set up an ordinary hybrid inverter entry."""
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


def _button(hass: HomeAssistant) -> er.RegistryEntry:
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        BUTTON_DOMAIN, DOMAIN, f"{SERIAL}_look_for_new_devices"
    )
    assert entity_id is not None
    found = registry.async_get(entity_id)
    assert found is not None
    return found


async def _press(hass: HomeAssistant, entity_id: str) -> None:
    await hass.services.async_call(
        BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: entity_id}, blocking=True
    )


async def test_an_inverter_entry_has_the_button(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    button = _button(hass)
    assert button.entity_category is EntityCategory.CONFIG
    assert button.config_entry_id == entry.entry_id
    assert hass.states.get(button.entity_id) is not None


async def test_pressing_it_reloads_the_entry(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """The reload is the look: setup probes for a battery and a wallbox."""
    entity_id = _button(hass).entity_id
    with patch.object(hass.config_entries, "async_schedule_reload") as reload:
        await _press(hass, entity_id)
    reload.assert_called_once_with(entry.entry_id)


async def test_it_refuses_while_a_test_holds_the_controls(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """A reload would end the run in the middle of its writes."""
    entity_id = _button(hass).entity_id
    with patch.object(hass.config_entries, "async_schedule_reload") as reload:
        async with async_test_owns_writes([entry], "a test"):
            with pytest.raises(ServiceValidationError) as raised:
                await _press(hass, entity_id)
    assert raised.value.translation_key == "test_has_link"
    reload.assert_not_called()
