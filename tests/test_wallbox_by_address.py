"""A wallbox added by its address, and its entry moved to another of them.

One on LAN and WLAN has two addresses and announces one; its owner chooses by
typing the other, and the announcement does not undo that (#786).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from ipaddress import ip_address
from unittest.mock import patch

from modbus_connection import ModbusConnectionError
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_HOST_TYPED, CONF_UNIT_ID, DOMAIN
from homeassistant.config_entries import SOURCE_USER, SOURCE_ZEROCONF
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .wallbox_helpers import DATA, HOST, WALLBOX_SERIAL

FLOW = "custom_components.sungrow_modbus.config_flow"
LAN = "192.168.1.61"


@contextmanager
def _network(wallboxes: dict[str, str]) -> Iterator[list[str]]:
    """Answer as a wallbox with the serial of each address, and nothing else.

    Yields what was asked, in order.
    """
    asked: list[str] = []

    async def wallbox(hass: HomeAssistant, host: str) -> tuple[str, str] | None:
        asked.append("wallbox")
        return ("AC22E-01", wallboxes[host]) if host in wallboxes else None

    async def inverter(*args: object, **kwargs: object) -> None:
        asked.append("inverter")
        raise ModbusConnectionError("refused")

    async def unit_247(*args: object, **kwargs: object) -> None:
        asked.append("unit 247")

    with (
        patch(f"{FLOW}_probes.async_probe_wallbox", wallbox),
        patch(f"{FLOW}_probes.async_probe", inverter),
        patch(f"{FLOW}_probes.async_probe_unit_247", unit_247),
        patch(f"{FLOW}_search.async_port_open", return_value=False),
        patch(f"{FLOW}_probes.async_port_open", return_value=False),
        patch("custom_components.sungrow_modbus.async_setup_entry", return_value=True),
    ):
        yield asked


async def _type(hass: HomeAssistant, host: str, port: int = 502) -> dict:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "manual"}
    )
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: host, CONF_PORT: port, CONF_UNIT_ID: 1}
    )


async def _announce(hass: HomeAssistant, host: str) -> dict:
    return await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_ZEROCONF},
        data=ZeroconfServiceInfo(
            ip_address=ip_address(host),
            ip_addresses=[ip_address(host)],
            port=516,
            hostname=f"SUNGROW{WALLBOX_SERIAL}.local.",
            type="_http._tcp.local.",
            name=f"SUNGROW{WALLBOX_SERIAL}._http._tcp.local.",
            properties={"board": f"SUNGROW;3;AC22E-01;{WALLBOX_SERIAL};1;248;"},
        ),
    )


def _entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, data=DATA, unique_id=WALLBOX_SERIAL, title="AC22E-01"
    )
    entry.add_to_hass(hass)
    return entry


@pytest.mark.parametrize(
    ("port", "order"),
    [(502, ["inverter", "unit 247", "wallbox"]), (516, ["wallbox"])],
)
async def test_a_typed_address_adds_a_wallbox(
    hass: HomeAssistant, port: int, order: list[str]
) -> None:
    """Its address is enough; on 516 nothing is asked before it."""
    with _network({LAN: WALLBOX_SERIAL}) as asked:
        result = await _type(hass, LAN, port)

    assert asked == order
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == WALLBOX_SERIAL
    assert result["data"] == {**DATA, CONF_HOST: LAN, CONF_HOST_TYPED: True}


async def test_nothing_there_is_the_inverters_error(hass: HomeAssistant) -> None:
    with _network({}):
        result = await _type(hass, LAN)

    assert result["step_id"] == "manual"
    assert result["errors"] == {"base": "cannot_connect"}


async def test_typing_the_address_of_one_set_up_moves_its_entry(
    hass: HomeAssistant,
) -> None:
    entry = _entry(hass)
    with _network({LAN: WALLBOX_SERIAL}):
        result = await _type(hass, LAN)
        await hass.async_block_till_done()

    assert result["reason"] == "already_configured"
    assert entry.data[CONF_HOST] == LAN
    assert entry.data[CONF_HOST_TYPED] is True


async def _reconfigure(hass: HomeAssistant, entry: MockConfigEntry, host: str) -> dict:
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure_wallbox"
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: host}
    )


async def test_reconfigure_moves_it_and_an_announcement_does_not_move_it_back(
    hass: HomeAssistant,
) -> None:
    entry = _entry(hass)
    with _network({LAN: WALLBOX_SERIAL}):
        result = await _reconfigure(hass, entry, LAN)
        await hass.async_block_till_done()
        announced = await _announce(hass, HOST)

    assert result["reason"] == "connection_moved"
    assert announced["reason"] == "already_configured"
    assert entry.data == {**DATA, CONF_HOST: LAN, CONF_HOST_TYPED: True}


async def test_giving_the_same_address_keeps_it_there(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    with _network({}) as asked:
        result = await _reconfigure(hass, entry, HOST)
        await _announce(hass, LAN)

    assert result["reason"] == "connection_unchanged"
    assert asked == []
    assert entry.data[CONF_HOST] == HOST


async def test_another_wallbox_there_changes_nothing(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    with _network({LAN: "W000000001"}):
        result = await _reconfigure(hass, entry, LAN)

    assert result["reason"] == "wrong_wallbox"
    assert entry.data == DATA


async def test_no_wallbox_there_changes_nothing(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    with _network({}):
        result = await _reconfigure(hass, entry, LAN)

    assert result["errors"] == {"base": "wallbox_not_there"}
    assert entry.data == DATA
