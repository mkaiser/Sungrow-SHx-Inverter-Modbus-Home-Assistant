"""A wallbox's own link, lost again and again, is asked for less and less.

An iHomeManager regulates a wallbox over the same port 516, and one house's
charging was disturbed while this entry was loaded (#816). Opening a session
at every poll could keep putting the other client out.
"""

from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import patch

from modbus_connection import IllegalDataAddressError, ModbusConnectionError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import DOMAIN
from custom_components.sungrow_modbus.coordinator import SungrowWallboxCoordinator
from homeassistant.config_entries import SOURCE_ZEROCONF
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from sungrow_modbus.wallbox.device import FAST

from .test_wallbox_by_address import LAN, _announce
from .wallbox_helpers import DATA, WALLBOX_SERIAL, tls_wallbox

WAITS = SungrowWallboxCoordinator.RECONNECT_FIRINGS
HELD = SungrowWallboxCoordinator.HELD_POLLS


class Link:
    """The wallbox's unit, counting its reads, answering or not."""

    def __init__(self, unit: MockModbusUnit) -> None:
        """Count what the unit is asked from here on."""
        self.error: Exception | None = None
        self.reads = 0
        self.unit = unit
        for name in ("read_input_registers", "read_holding_registers"):
            setattr(unit, name, self._wrap(getattr(unit, name)))

    def _wrap(self, answer):
        async def read(address: int, count: int) -> list[int]:
            self.reads += 1
            if self.error is not None:
                raise self.error
            return await answer(address, count)

        return read


@pytest.fixture
def link() -> Iterator[Link]:
    link = Link(tls_wallbox())
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=link.unit,
    ):
        yield link


async def _coordinator(hass: HomeAssistant) -> SungrowWallboxCoordinator:
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=WALLBOX_SERIAL)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry.runtime_data.wallbox


async def _asks(coordinator: SungrowWallboxCoordinator, link: Link, n: int) -> list:
    """Fire `n` times; return whether each one asked the wallbox."""
    asked = []
    for _ in range(n):
        before = link.reads
        await coordinator.async_refresh()
        asked.append(link.reads > before)
    return asked


async def test_each_loss_waits_longer_up_to_five_minutes(
    hass: HomeAssistant, link: Link
) -> None:
    coordinator = await _coordinator(hass)
    link.error = ModbusConnectionError("reset")
    asked = await _asks(coordinator, link, sum(WAITS) + len(WAITS) + WAITS[-1] + 1)
    expected = [
        step for wait in (*WAITS, WAITS[-1]) for step in [True] + [False] * wait
    ]
    assert asked == expected
    # Not one of the waiting firings claims a fresh value.
    assert not coordinator.just_read(FAST[0])

    link.error = None
    await _asks(coordinator, link, 1)
    assert coordinator.just_read(FAST[0])


async def test_two_clients_taking_turns_do_not_start_the_count_again(
    hass: HomeAssistant, link: Link
) -> None:
    """One good poll between two losses is what that looks like from here."""
    coordinator = await _coordinator(hass)
    for wait in WAITS:
        link.error = ModbusConnectionError("reset")
        assert await _asks(coordinator, link, wait + 1) == [True] + [False] * wait
        link.error = None
        assert await _asks(coordinator, link, 1) == [True]


async def test_a_link_that_held_starts_the_count_again(
    hass: HomeAssistant, link: Link
) -> None:
    coordinator = await _coordinator(hass)
    link.error = ModbusConnectionError("reset")
    await _asks(coordinator, link, 1)
    link.error = None
    await _asks(coordinator, link, HELD)
    link.error = ModbusConnectionError("reset")
    assert await _asks(coordinator, link, 2) == [True, True]


async def test_a_refusal_is_no_lost_link(hass: HomeAssistant, link: Link) -> None:
    coordinator = await _coordinator(hass)
    link.error = IllegalDataAddressError()
    await _asks(coordinator, link, 4)
    assert coordinator._losses == 0


async def test_a_lost_link_costs_one_read_not_one_per_block(
    hass: HomeAssistant, link: Link
) -> None:
    """Where the slow block falls due too, it is read once the link is back."""
    coordinator = await _coordinator(hass)
    coordinator._polls = coordinator.SLOW_EVERY
    slow = coordinator.slow_reads
    link.error = ModbusConnectionError("reset")
    before = link.reads
    await coordinator.async_refresh()
    assert link.reads == before + 1
    link.error = None
    await coordinator.async_refresh()
    assert coordinator.slow_reads == slow + 1


@pytest.mark.parametrize("manager", [None, "The iHomeManager"])
async def test_adding_one_beside_an_ihomemanager_says_so_first(
    hass: HomeAssistant, link: Link, manager: str | None
) -> None:
    offered = await _announce(hass, LAN)
    with (
        patch(
            "custom_components.sungrow_modbus.wallbox_manager."
            "ihomemanager_with_charger",
            return_value=manager,
        ),
        patch(
            "custom_components.sungrow_modbus.config_flow_probes.async_probe_wallbox",
            return_value=("AC22E-01", WALLBOX_SERIAL),
        ),
    ):
        step = await hass.config_entries.flow.async_configure(offered["flow_id"], {})
        if manager is not None:
            assert step["type"] is FlowResultType.FORM
            assert step["step_id"] == "wallbox_beside_ihomemanager"
            assert step["description_placeholders"] == {
                "manager": manager,
                "model": "AC22E-01",
            }
            step = await hass.config_entries.flow.async_configure(step["flow_id"], {})
    assert step["type"] is FlowResultType.CREATE_ENTRY
    assert step["context"]["source"] == SOURCE_ZEROCONF
    assert step["data"]["host"] == LAN
