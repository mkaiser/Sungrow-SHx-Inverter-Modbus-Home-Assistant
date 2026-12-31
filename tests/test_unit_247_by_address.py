"""An iHomeManager or a Logger added by its address, and its entry moved.

The search finds one by asking unit 247 on every open port; somebody who types
the address has to get the same device, and not only the inverter an
iHomeManager passes on (reported twice: the wiki's `device-ihomemanager`).
The registers are `unit_247_helpers`', built from Sungrow's documents.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch

from modbus_connection import ModbusConnectionError, ModbusTlsParams
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_KIND,
    CONF_TLS,
    CONF_UNIT_ID,
    DOMAIN,
    KIND_IHOMEMANAGER,
    KIND_LOGGER,
)
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

from .conftest import SERIAL
from .unit_247_helpers import HOST, setup_unit_247, temporary_unit, unit_247

FLOW = "custom_components.sungrow_modbus.config_flow"
INVERTER = SimpleNamespace(
    serial_number=SERIAL, device_type_code=0x0E0F, model="SH10RT"
)


@contextmanager
def _network(
    answers: dict[int, str], inverter: SimpleNamespace | None = None
) -> Iterator[list[tuple[int, bool]]]:
    """Answer at unit 247 on each port of `answers`, and as `inverter` on all.

    Yields what was asked at unit 247: the port, and whether inside TLS.
    """
    asked: list[tuple[int, bool]] = []

    def temporary(hass, params, unit_id):
        asked.append((params.port, isinstance(params, ModbusTlsParams)))
        if (kind := answers.get(params.port)) is None:
            raise ModbusConnectionError("nothing here")
        return temporary_unit(unit_247(kind))

    probe = (
        {"side_effect": ModbusConnectionError("refused")}
        if inverter is None
        else {"return_value": (inverter, True, None)}
    )
    with (
        patch(f"{FLOW}_probes.async_probe", **probe),
        patch(f"{FLOW}_probes.async_get_temporary_unit", side_effect=temporary),
        patch(f"{FLOW}_probes.async_probe_wallbox", return_value=None),
        patch(f"{FLOW}_search.async_port_open", return_value=False),
        patch(f"{FLOW}_probes.async_port_open", return_value=False),
        patch(f"{FLOW}_probes.async_hostname", return_value=None),
        patch(f"{FLOW}_probes.async_mac_prefix", return_value=None),
        patch("custom_components.sungrow_modbus.async_setup_entry", return_value=True),
    ):
        yield asked


async def _type(hass: HomeAssistant, port: int) -> dict:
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
    [(504, KIND_IHOMEMANAGER, False), (516, KIND_LOGGER, True)],
)
async def test_a_typed_address_adds_what_answers_at_unit_247(
    hass: HomeAssistant, port: int, kind: str, tls: bool
) -> None:
    with _network({port: kind}) as asked:
        result = await _type(hass, port)

    assert asked == [(port, tls)]
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {
        CONF_HOST: HOST,
        CONF_PORT: port,
        CONF_UNIT_ID: 247,
        CONF_KIND: kind,
        CONF_TLS: tls,
    }


async def test_an_inverter_that_names_nothing_does_not_hide_it(
    hass: HomeAssistant,
) -> None:
    """An iHomeManager answered for its inverter without a serial, once."""
    nameless = SimpleNamespace(serial_number=None, device_type_code=None, model=None)
    with _network({504: KIND_IHOMEMANAGER}, nameless):
        result = await _type(hass, 504)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_KIND] == KIND_IHOMEMANAGER


@pytest.mark.parametrize("configured", [False, True])
async def test_where_both_answer_the_owner_chooses(
    hass: HomeAssistant, configured: bool
) -> None:
    """Also where the inverter has an entry: it is not offered a move first."""
    if configured:
        MockConfigEntry(
            domain=DOMAIN,
            data={CONF_HOST: "192.0.2.5", CONF_PORT: 502, CONF_UNIT_ID: 1},
            unique_id=SERIAL,
        ).add_to_hass(hass)
    with _network({504: KIND_IHOMEMANAGER}, INVERTER):
        result = await _type(hass, 504)

        assert result["step_id"] == "pick"
        options = result["data_schema"].schema[CONF_HOST].config["options"]
        assert [option["value"] for option in options] == [
            HOST,
            f"unit247:{HOST}:504",
            "__not_listed__",
        ]
        assert "passes on" in result["description_placeholders"]["pick"]
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: f"unit247:{HOST}:504"}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_KIND] == KIND_IHOMEMANAGER


async def test_where_both_answer_the_inverter_can_still_be_picked(
    hass: HomeAssistant,
) -> None:
    with _network({504: KIND_IHOMEMANAGER}, INVERTER):
        result = await _type(hass, 504)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: HOST}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == SERIAL
    assert result["data"][CONF_PORT] == 504


async def test_nothing_there_is_the_inverters_error(hass: HomeAssistant) -> None:
    with _network({}):
        result = await _type(hass, 504)

    assert result["step_id"] == "manual"
    assert result["errors"] == {"base": "cannot_connect"}
    assert "refused" in result["description_placeholders"]["error"]


async def _reconfigure(hass: HomeAssistant, entry: MockConfigEntry, port: int) -> dict:
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure_unit_247"
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: HOST, CONF_PORT: port}
    )


async def test_reconfigure_moves_the_port_and_keeps_every_entity(
    hass: HomeAssistant,
) -> None:
    entry = await setup_unit_247(hass, KIND_IHOMEMANAGER)
    registry = er.async_get(hass)

    def entities() -> dict[str, str]:
        return {
            e.entity_id: e.unique_id
            for e in er.async_entries_for_config_entry(registry, entry.entry_id)
        }

    before = entities()
    with (
        _network({504: KIND_IHOMEMANAGER}),
        patch(
            "custom_components.sungrow_modbus.entry_setup.async_get_unit",
            return_value=unit_247(KIND_IHOMEMANAGER),
        ),
    ):
        result = await _reconfigure(hass, entry, 504)
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "connection_moved"
    assert entry.state is ConfigEntryState.LOADED
    assert (entry.data[CONF_PORT], entry.data[CONF_TLS]) == (504, False)
    assert entry.unique_id == f"{KIND_IHOMEMANAGER}-{HOST}-502"
    assert before and entities() == before

    # Typed at its new port it is the entry there already is.
    with _network({504: KIND_IHOMEMANAGER}):
        result = await _type(hass, 504)
    assert result["reason"] == "already_configured"


@pytest.mark.parametrize("answers", [{}, {504: KIND_LOGGER}], ids=["none", "other"])
async def test_reconfigure_stays_put_where_its_kind_does_not_answer(
    hass: HomeAssistant, answers: dict[int, str]
) -> None:
    entry = await setup_unit_247(hass, KIND_IHOMEMANAGER)
    with _network(answers):
        result = await _reconfigure(hass, entry, 504)

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "unit_247_not_there"}
    assert entry.data[CONF_PORT] == 502


async def test_reconfigure_to_the_same_connection_asks_nothing(
    hass: HomeAssistant,
) -> None:
    entry = await setup_unit_247(hass, KIND_IHOMEMANAGER)
    with _network({502: KIND_IHOMEMANAGER}) as asked:
        result = await _reconfigure(hass, entry, 502)

    assert result["reason"] == "connection_unchanged"
    assert asked == []
