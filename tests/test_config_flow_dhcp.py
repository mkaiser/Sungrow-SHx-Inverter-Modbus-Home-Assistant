"""What DHCP shows Home Assistant: a Sungrow port, offered.

A Sungrow network port (MAC prefix `AC:19:9F`, Sungrow's one in the IEEE
registry) announces nothing over mDNS, so a DHCP sighting is the only way Home
Assistant notices one by itself. Held here as for zeroconf: the sighting only
decides whether to **offer**, nothing is read over Modbus until the owner
confirms, anything already set up is left alone. The MACs are made up but for
their vendor prefixes.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import mac
from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from homeassistant.config_entries import SOURCE_DHCP, SOURCE_IGNORE, SOURCE_ZEROCONF
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo

from .conftest import SERIAL
from .flow_helpers import DONGLE_HOST, dongle_advert, patch_probe

PORT_HOST = "192.168.1.61"
SUNGROW_MAC = "ac199f000001"
FLOW = "custom_components.sungrow_modbus.config_flow"


def _port(host: str = PORT_HOST) -> DhcpServiceInfo:
    return DhcpServiceInfo(ip=host, hostname="", macaddress=SUNGROW_MAC)


async def _discover(hass: HomeAssistant, info: DhcpServiceInfo) -> dict:
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_DHCP}, data=info
    )


def _inverter(hass: HomeAssistant, **data: object) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=SERIAL,
        title="SH10RT",
        data={CONF_HOST: "192.168.1.50", CONF_PORT: 502, CONF_UNIT_ID: 1, **data},
    )
    entry.add_to_hass(hass)
    return entry


def test_the_manifest_matches_sungrows_prefix() -> None:
    manifest = json.loads(
        (
            Path(__file__).parent.parent
            / "custom_components"
            / "sungrow_modbus"
            / "manifest.json"
        ).read_text()
    )
    assert manifest["dhcp"] == [{"macaddress": mac.SUNGROW_MAC_PREFIX + "*"}]


async def test_a_sungrow_port_is_offered_without_a_modbus_read(
    hass: HomeAssistant,
) -> None:
    with patch(f"{FLOW}_probes.async_get_temporary_unit") as connect:
        result = await _discover(hass, _port())
    connect.assert_not_called()
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "dhcp_confirm"
    assert result["description_placeholders"] == {"host": PORT_HOST}


async def test_confirming_identifies_over_modbus_and_creates_the_entry(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    result = await _discover(hass, _port())
    with (
        patch_probe(sungrow_unit),
        patch(f"{FLOW}_probes.async_hostname", return_value=None),
        patch("custom_components.sungrow_modbus.async_setup_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_HOST] == PORT_HOST
    # The serial replaces the sighting's stand-in once Modbus has answered.
    assert result["context"]["unique_id"] == SERIAL


async def test_an_inverter_the_owner_ignored_stays_ignored(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Its serial ignored, a sighting of its port neither moves nor adds it."""
    ignored = MockConfigEntry(
        domain=DOMAIN, unique_id=SERIAL, source=SOURCE_IGNORE, data={}
    )
    ignored.add_to_hass(hass)
    result = await _discover(hass, _port())
    with (
        patch_probe(sungrow_unit),
        patch(f"{FLOW}_probes.async_hostname", return_value=None),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert hass.config_entries.async_entries(DOMAIN) == [ignored]
    assert ignored.data == {}


async def test_a_port_that_does_not_answer_is_not_added(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    result = await _discover(hass, _port())
    with patch_probe(sungrow_unit, only=set()):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_identified"


async def test_an_address_already_set_up_is_left_alone(hass: HomeAssistant) -> None:
    _inverter(hass)
    result = await _discover(hass, _port("192.168.1.50"))
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_another_vendor_is_not_offered(hass: HomeAssistant) -> None:
    info = DhcpServiceInfo(ip=PORT_HOST, hostname="printer", macaddress="f8a26d0000ff")
    result = await _discover(hass, info)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_supported"


async def test_one_device_seen_both_ways_is_offered_once(hass: HomeAssistant) -> None:
    """The mDNS record names the inverter; it takes over the DHCP offer."""
    first = await _discover(hass, _port(DONGLE_HOST))
    assert first["step_id"] == "dhcp_confirm"
    await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_ZEROCONF}, data=dongle_advert()
    )
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert [flow["context"]["source"] for flow in flows] == [SOURCE_ZEROCONF]
    again = await _discover(hass, _port(DONGLE_HOST))
    assert again["reason"] == "already_in_progress"


def test_the_rules() -> None:
    assert mac.is_sungrow_mac("AC:19:9F:12:34:56")
    assert mac.is_sungrow_mac("ac199f123456")
    assert not mac.is_sungrow_mac("ac1f09123456")
