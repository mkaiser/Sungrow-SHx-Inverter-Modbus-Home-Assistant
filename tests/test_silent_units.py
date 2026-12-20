"""A unit nobody answers on is asked once, not at every start (T-219).

Behind a Modbus proxy each one costs every reader of the proxy 20 s. What must
not follow from it: a device the entry has had going missing, or one fitted
later never being found.
"""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import patch

from modbus_connection import IllegalDataAddressError, ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_MODE,
    CONF_SILENT_UNITS,
    DOMAIN,
    MODE_DIAGNOSTICS,
)
from custom_components.sungrow_modbus.entry_setup import build_inputs
from custom_components.sungrow_modbus.route import ROUTE_DIRECT, ROUTE_WINET
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from sungrow_modbus.prober import Prober

from .conftest import SERIAL
from .test_battery_entities import ENTRY_DATA
from .test_prober import INVERTER, Held
from .test_subdevice_retry import House

OTHERS = {2, 3, 200, 248}


@pytest.fixture
def house(sungrow_unit: MockModbusUnit) -> Generator[House]:
    """Serve one house for the whole test, reloads included."""
    house = House(sungrow_unit)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        side_effect=house.get,
    ):
        yield house


@pytest.fixture
def path() -> Generator[list[str | None]]:
    """Say which path setup measures; change the one item to move it."""
    path: list[str | None] = [ROUTE_DIRECT]

    async def route(_inverter: object) -> str | None:
        return path[0]

    with patch("custom_components.sungrow_modbus.async_route", route):
        yield path


async def _entry(hass: HomeAssistant, **data: object) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, data={**ENTRY_DATA, **data}, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _asked_by_reload(
    hass: HomeAssistant, entry: MockConfigEntry, house: House
) -> set[int]:
    house.asked.clear()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    return set(house.asked) & OTHERS


async def test_a_silent_unit_is_asked_at_the_first_setup_only(
    hass: HomeAssistant, house: House, path: list[str | None]
) -> None:
    entry = await _entry(hass)
    assert set(house.asked) >= OTHERS
    assert set(entry.data[CONF_SILENT_UNITS]["units"]) == OTHERS

    assert await _asked_by_reload(hass, entry, house) == set()
    # And it stays so: leaving them out is no reason to forget them.
    assert await _asked_by_reload(hass, entry, house) == set()


async def test_keeping_them_does_not_reload_the_entry(
    hass: HomeAssistant, house: House, path: list[str | None]
) -> None:
    entry = await _entry(hass)
    assert CONF_SILENT_UNITS not in build_inputs(entry)[0]


@pytest.mark.parametrize("kind", ["battery", "wallbox", "energybridge"])
async def test_a_device_the_entry_has_had_is_always_asked_for(
    hass: HomeAssistant, house: House, path: list[str | None], kind: str
) -> None:
    """Silent at one start, as in an outage, and back at the next."""
    entry = await _entry(hass)
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, f"{SERIAL}-{kind}")}
    )
    house.add(kind)
    assert await _asked_by_reload(hass, entry, house)
    assert getattr(entry.runtime_data, kind) is not None


@pytest.mark.parametrize("kind", ["battery", "wallbox", "energybridge"])
async def test_the_button_finds_a_device_fitted_later(
    hass: HomeAssistant, house: House, path: list[str | None], kind: str
) -> None:
    entry = await _entry(hass)
    house.add(kind)
    await _asked_by_reload(hass, entry, house)
    assert getattr(entry.runtime_data, kind) is None

    button = er.async_get(hass).async_get_entity_id(
        "button", DOMAIN, f"{SERIAL}_look_for_new_devices"
    )
    await hass.services.async_call(
        "button", "press", {"entity_id": button}, blocking=True
    )
    await hass.async_block_till_done()
    assert getattr(entry.runtime_data, kind) is not None


async def test_another_address_is_looked_at_anew(
    hass: HomeAssistant, house: House, path: list[str | None]
) -> None:
    entry = await _entry(hass)
    with patch.object(hass.config_entries, "async_reload"):
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, CONF_HOST: "127.0.0.2"}
        )
        await hass.async_block_till_done()
    assert await _asked_by_reload(hass, entry, house) == OTHERS


async def test_another_path_is_looked_at_anew_and_an_unknown_one_is_not(
    hass: HomeAssistant, house: House, path: list[str | None]
) -> None:
    entry = await _entry(hass)
    path[0] = None
    assert await _asked_by_reload(hass, entry, house) == set()
    path[0] = ROUTE_WINET
    assert await _asked_by_reload(hass, entry, house) == OTHERS


async def test_a_diagnostics_only_entry_always_looks(
    hass: HomeAssistant, house: House, path: list[str | None]
) -> None:
    """It has no button to look again with."""
    entry = await _entry(hass, **{CONF_MODE: MODE_DIAGNOSTICS})
    assert await _asked_by_reload(hass, entry, house) == OTHERS


async def test_a_link_that_went_away_says_nothing_about_a_unit() -> None:
    prober = Prober(Held({}), 1)
    with pytest.raises(ModbusTimeoutError):
        await prober(200).read_input_registers(10740, 1)
    assert prober.silent == frozenset()


async def test_a_refusal_is_not_silence_and_a_skipped_unit_is_not_asked() -> None:
    link = Held({1: INVERTER, 3: {}})
    prober = Prober(link, 1, frozenset({200}))
    with pytest.raises(IllegalDataAddressError):
        await prober(3).read_input_registers(10740, 1)
    with pytest.raises(ModbusTimeoutError):
        await prober(200).read_input_registers(10740, 1)
    with pytest.raises(ModbusTimeoutError):
        await prober(2).read_input_registers(10740, 1)
    assert 200 not in link.asked
    assert prober.silent == {2, 200}
