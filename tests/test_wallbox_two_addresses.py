"""A wallbox announcing itself on LAN and WLAN keeps the address that works.

Its entry used to move, and reload, with every announcement (#786).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from unittest.mock import patch

from modbus_connection import (
    IllegalDataAddressError,
    ModbusConnectionError,
    ModbusTimeoutError,
)
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_HOST_TYPED, DOMAIN
from custom_components.sungrow_modbus.coordinator import (
    UNSETTLED_POLLS,
    SungrowWallboxCoordinator,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .test_wallbox_by_address import LAN, _announce
from .wallbox_helpers import DATA, HOST, WALLBOX_SERIAL, tls_wallbox


@contextmanager
def _addresses(errors: dict[str, Exception]) -> Iterator[list[str]]:
    """Answer as the wallbox at every address but those in `errors`.

    `errors` may change meanwhile. Yields the address of each setup, in order.
    """
    set_up: list[str] = []

    def get_unit(hass: HomeAssistant, entry: object, params, unit_id: int):
        unit = tls_wallbox()
        set_up.append(params.host)
        for name in ("read_input_registers", "read_holding_registers"):
            answer = getattr(unit, name)

            async def read(address: int, count: int, answer=answer) -> list[int]:
                if (error := errors.get(params.host)) is not None:
                    raise error
                return await answer(address, count)

            setattr(unit, name, read)
        return unit

    with patch("custom_components.sungrow_modbus.entry_setup.async_get_unit", get_unit):
        yield set_up


async def _set_up(hass: HomeAssistant, **data: object) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, data={**DATA, **data}, unique_id=WALLBOX_SERIAL
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _poll(hass: HomeAssistant, entry: MockConfigEntry, times: int) -> None:
    for _ in range(times):
        await entry.runtime_data.wallbox.async_refresh()
    await hass.async_block_till_done()


async def test_an_entry_that_works_stays_where_it_is(hass: HomeAssistant) -> None:
    with _addresses({}) as set_up:
        entry = await _set_up(hass)
        for host in (LAN, HOST, LAN):
            assert (await _announce(hass, host))["reason"] == "already_configured"
        await _poll(hass, entry, UNSETTLED_POLLS)

    assert entry.data[CONF_HOST] == HOST
    assert set_up == [HOST]


@pytest.mark.parametrize(
    "error", [ModbusConnectionError("gone"), ModbusTimeoutError("no answer")]
)
async def test_one_that_falls_silent_moves_to_the_other_and_back(
    hass: HomeAssistant, error: Exception
) -> None:
    errors: dict[str, Exception] = {}
    with _addresses(errors) as set_up:
        entry = await _set_up(hass)
        await _announce(hass, LAN)
        errors[HOST] = error
        await _poll(hass, entry, UNSETTLED_POLLS - 1)
        assert entry.data[CONF_HOST] == HOST

        # The third try, after the firings the second loss lets pass.
        waits = SungrowWallboxCoordinator.RECONNECT_FIRINGS
        await _poll(hass, entry, waits[1] + 1)
        assert entry.data[CONF_HOST] == LAN
        assert entry.state is ConfigEntryState.LOADED

        # No new announcement is needed to come back.
        del errors[HOST]
        errors[LAN] = error
        await _poll(hass, entry, UNSETTLED_POLLS + waits[1])
        assert entry.data[CONF_HOST] == HOST
        assert entry.state is ConfigEntryState.LOADED

    assert set_up == [HOST, LAN, HOST]


async def test_silent_polls_count_only_in_a_row(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Every firing asks: the waits have tests of their own.
    monkeypatch.setattr(SungrowWallboxCoordinator, "RECONNECT_FIRINGS", (0,))
    errors: dict[str, Exception] = {}
    with _addresses(errors):
        entry = await _set_up(hass)
        await _announce(hass, LAN)
        for _ in range(2):
            errors[HOST] = ModbusConnectionError("gone")
            await _poll(hass, entry, UNSETTLED_POLLS - 1)
            del errors[HOST]
            await _poll(hass, entry, 1)

    assert entry.data[CONF_HOST] == HOST


async def test_a_refusal_is_an_answer(hass: HomeAssistant) -> None:
    errors: dict[str, Exception] = {}
    with _addresses(errors):
        entry = await _set_up(hass)
        await _announce(hass, LAN)
        errors[HOST] = IllegalDataAddressError()
        await _poll(hass, entry, UNSETTLED_POLLS + 1)

    assert entry.data[CONF_HOST] == HOST


async def test_a_setup_that_fails_tries_the_two_in_turn(hass: HomeAssistant) -> None:
    """Announced while Home Assistant was still setting the entry up, or waiting."""
    gone = ModbusConnectionError("gone")
    errors: dict[str, Exception] = {HOST: gone, LAN: gone}
    with _addresses(errors) as set_up:
        entry = await _set_up(hass)
        assert entry.state is ConfigEntryState.SETUP_RETRY
        assert entry.data[CONF_HOST] == HOST

        await _announce(hass, LAN)
        await hass.async_block_till_done()
        # LAN failed too, so the next retry asks the first one again.
        assert set_up == [HOST, LAN]
        assert entry.data[CONF_HOST] == HOST

        errors.clear()
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert set_up == [HOST, LAN, HOST]


async def test_a_typed_address_is_never_left(hass: HomeAssistant) -> None:
    errors: dict[str, Exception] = {}
    with _addresses(errors) as set_up:
        entry = await _set_up(hass, **{CONF_HOST_TYPED: True})
        await _announce(hass, LAN)
        errors[HOST] = ModbusConnectionError("gone")
        await _poll(hass, entry, UNSETTLED_POLLS)

    assert entry.data[CONF_HOST] == HOST
    assert set_up == [HOST]
