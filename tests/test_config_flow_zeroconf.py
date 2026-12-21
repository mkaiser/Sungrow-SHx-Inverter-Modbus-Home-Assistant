"""A WiNet-S, a wallbox or an iHomeManager announced over mDNS is offered.

The records are gerd's (wiki: *gerd's devices over mDNS*), with the test
serials. What is held here: the announcement only decides whether to
**offer** -- nothing is read over Modbus until the owner confirms, anything
already set up is left alone, and once confirmed the device is identified
over Modbus as the search identifies it.
"""

from __future__ import annotations

from ipaddress import ip_address
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

from modbus_connection import ModbusConnectionError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_KIND,
    CONF_TLS,
    CONF_UNIT_ID,
    DOMAIN,
    KIND_IHOMEMANAGER,
    KIND_LOGGER,
    KIND_WALLBOX,
    WALLBOX_TLS_PORT,
)
from homeassistant.config_entries import SOURCE_ZEROCONF, ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .conftest import SERIAL
from .flow_helpers import DONGLE_HOST, dongle_advert, patch_probe
from .unit_247_helpers import temporary_unit, unit_247

WALLBOX_HOST = "192.168.1.70"
WALLBOX_SERIAL = "W123456789"
FLOW = "custom_components.sungrow_modbus.config_flow"


def _wallbox() -> ZeroconfServiceInfo:
    return ZeroconfServiceInfo(
        ip_address=ip_address(WALLBOX_HOST),
        ip_addresses=[ip_address(WALLBOX_HOST)],
        port=516,
        hostname=f"SUNGROW{WALLBOX_SERIAL}.local.",
        type="_http._tcp.local.",
        name=f"SUNGROW{WALLBOX_SERIAL}._http._tcp.local.",
        properties={
            "board": f"SUNGROW;3;AC22E-01;{WALLBOX_SERIAL};1;248;",
            "info": "16256;516;1;",
        },
    )


def test_the_manifest_matches_the_announcements() -> None:
    manifest = json.loads(
        (
            Path(__file__).parent.parent
            / "custom_components"
            / "sungrow_modbus"
            / "manifest.json"
        ).read_text()
    )
    names = {matcher["name"] for matcher in manifest["zeroconf"]}
    assert names == {"winet-webserver*", "sungrow*", "ihomemanager-webserver*"}
    assert "zeroconf" in manifest["after_dependencies"]


async def _discover(hass: HomeAssistant, info: ZeroconfServiceInfo) -> dict:
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_ZEROCONF}, data=info
    )


async def test_a_dongle_is_offered_without_a_modbus_read(
    hass: HomeAssistant,
) -> None:
    with patch(f"{FLOW}_probes.async_get_temporary_unit") as connect:
        result = await _discover(hass, dongle_advert())
    connect.assert_not_called()
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "discovery_confirm"
    assert result["description_placeholders"] == {
        "model": "SH10RT",
        "host": DONGLE_HOST,
        "via": "WiNet-S",
    }
    flow = hass.config_entries.flow.async_get(result["flow_id"])
    assert flow["context"]["unique_id"] == SERIAL
    assert flow["context"]["title_placeholders"] == {"name": f"SH10RT ({DONGLE_HOST})"}


async def test_confirming_identifies_over_modbus_and_creates_the_entry(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, no_setup: None
) -> None:
    result = await _discover(hass, dongle_advert())
    with (
        patch_probe(sungrow_unit),
        patch(f"{FLOW}_probes.async_hostname", return_value=None),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_HOST] == DONGLE_HOST
    assert result["data"][CONF_PORT] == 502
    assert result["data"][CONF_UNIT_ID] == 1
    assert result["context"]["unique_id"] == SERIAL


async def test_a_dongle_that_does_not_answer_is_not_added(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    result = await _discover(hass, dongle_advert())
    with patch_probe(sungrow_unit, only=set()):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_identified"


async def test_an_inverter_already_set_up_is_left_alone(hass: HomeAssistant) -> None:
    # Set up on its own LAN port: the dongle announcing it must not move it.
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=SERIAL,
        data={CONF_HOST: "192.168.1.50", CONF_PORT: 502, CONF_UNIT_ID: 1},
    )
    entry.add_to_hass(hass)
    result = await _discover(hass, dongle_advert())
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert entry.data[CONF_HOST] == "192.168.1.50"


async def test_an_address_already_set_up_is_left_alone(hass: HomeAssistant) -> None:
    MockConfigEntry(
        domain=DOMAIN,
        unique_id="A987654321",
        data={CONF_HOST: DONGLE_HOST, CONF_PORT: 502, CONF_UNIT_ID: 1},
    ).add_to_hass(hass)
    result = await _discover(hass, dongle_advert(serial="not-a-serial"))
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_a_dongle_naming_no_inverter_is_not_offered(hass: HomeAssistant) -> None:
    result = await _discover(hass, dongle_advert(inverter=False))
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_supported"


async def test_something_else_on_http_is_not_offered(hass: HomeAssistant) -> None:
    info = dongle_advert()
    info.properties = {"board": "OTHER;1;Thing;X;1;"}
    info.name = "Sungrow-lookalike._http._tcp.local."
    result = await _discover(hass, info)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_supported"


async def test_a_wallbox_gets_an_entry_of_its_own(
    hass: HomeAssistant, no_setup: None
) -> None:
    result = await _discover(hass, _wallbox())
    assert result["step_id"] == "discovery_confirm"
    assert result["description_placeholders"]["model"] == "AC22E-01"
    with patch(
        f"{FLOW}_probes.async_probe_wallbox",
        AsyncMock(return_value=("AC22E-01", WALLBOX_SERIAL)),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_KIND] == KIND_WALLBOX
    assert result["data"][CONF_PORT] == WALLBOX_TLS_PORT
    assert result["context"]["unique_id"] == WALLBOX_SERIAL


async def test_a_wallbox_at_a_new_address_is_followed(hass: HomeAssistant) -> None:
    """Its entry waits for it at the old one."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=WALLBOX_SERIAL,
        data={
            CONF_HOST: "192.168.1.99",
            CONF_PORT: WALLBOX_TLS_PORT,
            CONF_UNIT_ID: 248,
            CONF_KIND: KIND_WALLBOX,
        },
    )
    entry.add_to_hass(hass)
    entry.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    with patch("custom_components.sungrow_modbus.async_setup_entry", return_value=True):
        result = await _discover(hass, _wallbox())
        await hass.async_block_till_done()
    assert result["reason"] == "already_configured"
    assert entry.data[CONF_HOST] == WALLBOX_HOST
    assert entry.state is ConfigEntryState.LOADED


async def test_a_wallbox_that_does_not_answer_is_not_added(hass: HomeAssistant) -> None:
    result = await _discover(hass, _wallbox())
    with patch(f"{FLOW}_probes.async_probe_wallbox", AsyncMock(return_value=None)):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_identified"


MANAGER_HOST = "192.168.1.80"


def _ihomemanager(
    instance: str = "iHomeManager-WebServer", model: str = "iHomeManager"
) -> ZeroconfServiceInfo:
    return ZeroconfServiceInfo(
        ip_address=ip_address(MANAGER_HOST),
        ip_addresses=[ip_address(MANAGER_HOST)],
        port=502,
        hostname="SUNGROWM123456789.local.",
        type="_http._tcp.local.",
        name=f"{instance}._http._tcp.local.",
        properties={"board": f"SUNGROW;8;{model};M123456789;"},
    )


async def _confirm_manager(
    hass: HomeAssistant, answers: dict[int, str]
) -> tuple[dict, list[int]]:
    """Discover it and confirm, with `answers` at unit 247; return the ports asked."""
    result = await _discover(hass, _ihomemanager())
    assert result["step_id"] == "discovery_confirm"
    assert result["description_placeholders"]["model"] == "iHomeManager"
    asked: list[int] = []

    def temporary(hass, params, unit_id):
        asked.append(params.port)
        if params.port not in answers:
            raise ModbusConnectionError("held by another client")
        return temporary_unit(unit_247(answers[params.port]))

    with (
        patch(f"{FLOW}_probes.async_get_temporary_unit", side_effect=temporary),
        patch(f"{FLOW}_probes.async_hostname", return_value=None),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    return result, asked


async def test_an_ihomemanager_is_added_at_the_first_port_that_answers(
    hass: HomeAssistant, no_setup: None
) -> None:
    result, asked = await _confirm_manager(hass, {503: KIND_IHOMEMANAGER})
    assert asked == [502, 503]
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {
        CONF_HOST: MANAGER_HOST,
        CONF_PORT: 503,
        CONF_UNIT_ID: 247,
        CONF_KIND: KIND_IHOMEMANAGER,
        CONF_TLS: False,
    }
    assert result["context"]["unique_id"] == f"ihomemanager-{MANAGER_HOST}-503"


@pytest.mark.parametrize("answers", [{}, {502: KIND_LOGGER}])
async def test_an_ihomemanager_with_no_port_open_says_where_to_open_one(
    hass: HomeAssistant, answers: dict[int, str]
) -> None:
    result, asked = await _confirm_manager(hass, answers)
    assert asked == [502, 503, 504, 505]
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "ihomemanager_not_reached"


async def test_an_ihomemanager_already_set_up_is_left_alone(
    hass: HomeAssistant,
) -> None:
    MockConfigEntry(
        domain=DOMAIN,
        unique_id=f"ihomemanager-{MANAGER_HOST}-504",
        data={
            CONF_HOST: MANAGER_HOST,
            CONF_PORT: 504,
            CONF_UNIT_ID: 247,
            CONF_KIND: KIND_IHOMEMANAGER,
        },
    ).add_to_hass(hass)
    result = await _discover(hass, _ihomemanager())
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_its_second_record_is_not_a_second_offer(hass: HomeAssistant) -> None:
    result = await _discover(hass, _ihomemanager("PowerCore-instance", "PowerCore"))
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_supported"
