"""The address alone finds a device: the ports nobody typed are tried as well.

Somebody who types an iHomeManager's or a Logger's address leaves the port at
502, where a Logger does not answer and another program may hold an
iHomeManager's one connection. The search tries every port; so does the form.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch

from modbus_connection import ModbusConnectionError, ModbusTcpParams, ModbusTlsParams
import pytest

from custom_components.sungrow_modbus.const import (
    CONF_KIND,
    CONF_TLS,
    CONF_UNIT_ID,
    DOMAIN,
    KIND_IHOMEMANAGER,
    KIND_LOGGER,
    KIND_WALLBOX,
)
from custom_components.sungrow_modbus.links import link_of
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from sungrow_modbus.discovery import Identity

from .conftest import SERIAL
from .wallbox_helpers import WALLBOX_SERIAL

FLOW = "custom_components.sungrow_modbus.config_flow"
HOST = "192.168.1.80"


def _inverter(serial: str | None = SERIAL) -> SimpleNamespace:
    return SimpleNamespace(
        serial_number=serial, device_type_code=0x0E0F, model="SH10RT"
    )


@contextmanager
def _device(
    answers: dict[int, object], *, also_open: tuple[int, ...] = ()
) -> Iterator[list[tuple[str, int]]]:
    """Answer on each port as an inverter, a kind at unit 247, or a wallbox.

    Yields what was asked, with its port, in order.
    """
    asked: list[tuple[str, int]] = []

    async def inverter(
        hass: HomeAssistant, host: str, port: int, unit: int, *, tls: bool = False
    ) -> tuple:
        # Inside TLS on 516 and only there, as a WiNet-S serves it.
        assert tls is (port == 516)
        asked.append(("inverter", port))
        if isinstance(found := answers.get(port), SimpleNamespace):
            return found, True, None
        raise ModbusConnectionError(f"refused on {port}")

    async def unit_247(
        hass: HomeAssistant, host: str, port: int, *, tls: bool
    ) -> Identity | None:
        asked.append(("unit 247", port))
        kind = answers.get(port)
        if kind not in (KIND_IHOMEMANAGER, KIND_LOGGER):
            return None
        return Identity(None, None, f"a {kind}", kind=kind)

    async def wallbox(hass: HomeAssistant, host: str) -> tuple[str, str] | None:
        asked.append(("wallbox", 516))
        if answers.get(516) == KIND_WALLBOX:
            return "AC22E-01", WALLBOX_SERIAL
        return None

    async def port_open(host: str, port: int) -> bool:
        return port in answers or port in also_open

    with (
        patch(f"{FLOW}_probes.async_probe", inverter),
        patch(f"{FLOW}_probes.async_probe_unit_247", unit_247),
        patch(f"{FLOW}_probes.async_probe_wallbox", wallbox),
        patch(f"{FLOW}_search.async_port_open", port_open),
        patch(f"{FLOW}_probes.async_port_open", port_open),
        patch(f"{FLOW}_probes.async_hostname", return_value=None),
        patch("custom_components.sungrow_modbus.async_setup_entry", return_value=True),
    ):
        yield asked


async def _type(hass: HomeAssistant, port: int = 502) -> dict:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "manual"}
    )
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: HOST, CONF_PORT: port, CONF_UNIT_ID: 1}
    )


@pytest.mark.parametrize(
    ("port", "kind", "tls"),
    [
        (504, KIND_IHOMEMANAGER, False),
        (503, KIND_LOGGER, False),
        (505, KIND_LOGGER, False),
        (516, KIND_LOGGER, True),
    ],
)
async def test_unit_247_is_found_on_the_port_it_serves(
    hass: HomeAssistant, port: int, kind: str, tls: bool
) -> None:
    with _device({port: kind}):
        result = await _type(hass)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_KIND] == kind
    assert result["data"][CONF_PORT] == port
    assert result["data"][CONF_TLS] is tls


async def test_an_inverter_is_found_on_the_other_port(hass: HomeAssistant) -> None:
    with _device({502: _inverter()}):
        result = await _type(hass, 503)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == SERIAL
    assert result["data"][CONF_PORT] == 502


async def test_a_closed_port_is_not_asked_and_the_wallbox_comes_last(
    hass: HomeAssistant,
) -> None:
    """An inverter is asked for where the search asks for one: 502 and 503."""
    with _device({516: KIND_WALLBOX}, also_open=(503, 504)) as asked:
        result = await _type(hass)

    assert result["data"][CONF_KIND] == KIND_WALLBOX
    assert asked == [
        ("inverter", 502),
        ("unit 247", 502),
        ("inverter", 503),
        ("unit 247", 503),
        ("unit 247", 504),
        ("wallbox", 516),
    ]


async def test_what_answers_on_the_typed_port_wins(hass: HomeAssistant) -> None:
    with _device({502: _inverter(), 504: KIND_IHOMEMANAGER}) as asked:
        result = await _type(hass)

    assert result["result"].unique_id == SERIAL
    assert asked == [("inverter", 502), ("unit 247", 502)]


async def test_an_answer_without_a_serial_ends_it(hass: HomeAssistant) -> None:
    """The device is there; its error says more than the next port would."""
    with _device({502: _inverter(serial=None), 503: _inverter()}) as asked:
        result = await _type(hass)

    assert result["errors"] == {"base": "no_serial_number"}
    assert ("inverter", 503) not in asked


async def test_nothing_anywhere_is_the_typed_ports_error(hass: HomeAssistant) -> None:
    with _device({}, also_open=(503, 516)):
        result = await _type(hass)

    assert result["errors"] == {"base": "cannot_connect"}
    assert "refused on 502" in result["description_placeholders"]["error"]


async def test_an_inverter_behind_tls_alone_is_found_on_516(
    hass: HomeAssistant,
) -> None:
    """A WiNet-S with 502 off serves its inverter inside TLS on 516 alone.

    The wallbox is asked first and once: it refuses connections in quick
    succession. The entry records TLS, which its link is built from.
    """
    with _device({516: _inverter()}) as asked:
        result = await _type(hass)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == SERIAL
    assert result["data"][CONF_PORT] == 516
    assert result["data"][CONF_TLS] is True
    assert asked == [
        ("inverter", 502),
        ("unit 247", 502),
        ("wallbox", 516),
        ("inverter", 516),
        ("unit 247", 516),
    ]


async def test_an_inverter_typed_on_516_is_asked_inside_tls(
    hass: HomeAssistant,
) -> None:
    with _device({516: _inverter()}) as asked:
        result = await _type(hass, 516)

    assert result["data"][CONF_PORT] == 516
    assert result["data"][CONF_TLS] is True
    assert asked[:2] == [("wallbox", 516), ("inverter", 516)]


async def test_an_inverter_on_502_is_not_marked_tls(hass: HomeAssistant) -> None:
    with _device({502: _inverter()}):
        result = await _type(hass)

    assert result["data"][CONF_TLS] is False


@pytest.mark.parametrize(
    ("data", "link"),
    [
        ({CONF_HOST: HOST, CONF_PORT: 516, CONF_TLS: True}, ModbusTlsParams),
        ({CONF_HOST: HOST, CONF_PORT: 502, CONF_TLS: False}, ModbusTcpParams),
        # Every entry made before inverters could be reached inside TLS.
        ({CONF_HOST: HOST, CONF_PORT: 502}, ModbusTcpParams),
    ],
)
def test_an_inverter_entry_is_reached_the_way_it_was_found(
    data: dict, link: type
) -> None:
    params = link_of(data)

    assert type(params) is link
    assert (params.host, params.port) == (HOST, data[CONF_PORT])
