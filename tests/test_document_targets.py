"""No error text carries a device's address out of the house.

The Modbus library says where a connection could not be reopened to, pymodbus
and the operating system do the same in words of their own, and a run keeps
the error's text as the reason a step failed.
"""

from __future__ import annotations

from dataclasses import replace
from http import HTTPStatus
import json
from typing import Any
from unittest.mock import patch

from modbus_connection import ModbusConnectionError
from modbus_connection.mock import MockModbusUnit
from modbus_connection.tmodbus import connect_tcp
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from custom_components.sungrow_modbus.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.sungrow_modbus.download import async_download_url
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from sungrow_modbus.capability_test import documented, documented_ledger, engine
from sungrow_modbus.capability_test.records import Outcome
from sungrow_modbus.document_privacy import without_targets
from sungrow_modbus.wallbox import capability_test as wct, ledger, managed_test as mt

from .conftest import SERIAL

HOST = "inverter.home.example"
LOST = f"ModbusConnectionError: could not connect to {HOST}:502"


@pytest.mark.parametrize(
    ("text", "left"),
    [
        (f"{LOST}, so nothing", "could not connect to the device, so nothing"),
        ("could not open serial port /dev/ttyUSB0", "serial port the device"),
        (f"Not connected[AsyncModbusTcpClient {HOST}:502]", "[AsyncModbusTcpClient]"),
        (f"[Errno 111] Connect call failed ('{HOST}', 502)", "Connect call failed"),
        ("exception 0x02 at 13000", "exception 0x02 at 13000"),
    ],
)
def test_the_target_goes_and_the_reason_stays(text: str, left: str) -> None:
    cleaned = without_targets({"steps": [{"detail": text}], "n": (1, None)})
    assert cleaned["n"] == [1, None]
    (step,) = cleaned["steps"]
    assert left in step["detail"]
    assert HOST not in step["detail"] and "ttyUSB0" not in step["detail"]


async def test_the_library_still_words_it_this_way(
    unused_tcp_port: int, socket_enabled: None
) -> None:
    """The pattern rests on the library's text, so ask the library."""
    with pytest.raises(ModbusConnectionError) as caught:
        await connect_tcp("127.0.0.1", port=unused_tcp_port)
    assert "127.0.0.1" in str(caught.value)
    assert "127.0.0.1" not in without_targets(str(caught.value))


def _blocks() -> dict[str, dict[str, Any]]:
    """Return one run's block of each kind, its guard naming the host."""
    conditions = {"guard": f"the device stopped answering: {LOST}"}
    return {
        "hybrid": engine.document(Outcome(1, (), (), (), None, dict(conditions), ())),
        "documented": documented_ledger.block(
            documented.Outcome(1, (), (), dict(conditions)),
            documented.Options(),
            device="SG10RT",
            firmware="x",
            read_at="2026-12-01T10:00:00+00:00",
        ),
        "wallbox": ledger.block(
            wct.Outcome(1, (), (), dict(conditions), ()),
            wct.Options(),
            transport="dongle",
            fresh=False,
        ),
        "managed": ledger.managed_block(
            mt.Outcome(1, (), True, dict(conditions)), mt.Options()
        ),
    }


@pytest.mark.parametrize("kind", ["hybrid", "documented", "wallbox", "managed"])
def test_a_runs_block_names_no_address(kind: str) -> None:
    block = _blocks()[kind]
    assert "stopped answering" in json.dumps(block)
    assert HOST not in json.dumps(block)


async def test_neither_download_names_an_address_kept_earlier(
    hass: HomeAssistant, hass_client_no_auth: Any, sungrow_unit: MockModbusUnit
) -> None:
    """A run kept before its block was cleaned still holds the text."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: HOST, CONF_PORT: 502, CONF_UNIT_ID: 1},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    runner = entry.runtime_data.diagnosis
    runner.state = replace(
        runner.state, document={"block_read_test": {"answered": [LOST]}}
    )

    report = await async_get_config_entry_diagnostics(hass, entry)
    assert report["block_read_test"]["answered"]
    assert HOST not in json.dumps(report, default=str)

    client = await hass_client_no_auth()
    response = await client.get(async_download_url(hass, entry))
    assert response.status == HTTPStatus.OK
    text = await response.text()
    assert "could not connect to the device" in text
    assert HOST not in text
