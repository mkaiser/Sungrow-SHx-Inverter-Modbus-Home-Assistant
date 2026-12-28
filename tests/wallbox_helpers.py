"""A wallbox from the committed diagnosis's words, and its entry at its own address."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from modbus_connection.mock import MockModbusConnection, MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_KIND,
    CONF_UNIT_ID,
    DOMAIN,
    KIND_WALLBOX,
    WALLBOX_TLS_PORT,
    WALLBOX_TLS_UNIT,
)
from custom_components.sungrow_modbus.links import link_of
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant

REPO = Path(__file__).resolve().parent.parent


#: A session that had just completed (status 6), which the published document
#: no longer is: it was replaced by an idle reading. Completed is the state
#: that tells the status table apart from a guess, so the tests keep it.
SESSION_DOCUMENT = REPO / "tests" / "data" / "wallbox_ac22e01_completed_session.json"


def document_words() -> dict[str, dict[int, int]]:
    """Return what the AC22E-01 answered, by register space."""
    dump = json.loads(SESSION_DOCUMENT.read_text(encoding="utf-8"))["wallbox"][
        "register_dump"
    ]
    return {
        space: {int(a): v for a, v in values.items() if v is not None}
        for space, values in dump.items()
    }


WORDS = document_words()


def wallbox_unit(unit_id: int, words: dict | None = None) -> MockModbusUnit:
    """Return a mock wallbox answering on its unit."""
    unit = MockModbusConnection().for_unit(unit_id)
    source = WORDS if words is None else words
    unit.input = dict(source.get("input", {}))
    unit.holding = dict(source.get("holding", {}))
    return unit


#: A stand-in serial, in the registers a wallbox keeps it: input 21201-21206.
WALLBOX_SERIAL = "W123456789"


HOST = "192.168.1.60"


DATA = {
    CONF_HOST: HOST,
    CONF_PORT: WALLBOX_TLS_PORT,
    CONF_UNIT_ID: WALLBOX_TLS_UNIT,
    CONF_KIND: KIND_WALLBOX,
}


def wallbox_serial_words(text: str) -> dict[int, int]:
    raw = text.encode("ascii").ljust(12, b"\x00")
    return {21201 + i: int.from_bytes(raw[2 * i : 2 * i + 2], "big") for i in range(6)}


def tls_wallbox() -> MockModbusUnit:
    words = {
        **WORDS,
        "input": {**WORDS["input"], **wallbox_serial_words(WALLBOX_SERIAL)},
    }
    return wallbox_unit(WALLBOX_TLS_UNIT, words)


async def setup_wallbox_entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=WALLBOX_SERIAL)
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=tls_wallbox(),
    ) as get_unit:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    # Over TLS at the wallbox's own address, never the inverter's endpoint.
    params = get_unit.call_args.args[2]
    assert (params.host, params.port) == (HOST, WALLBOX_TLS_PORT)
    assert params == link_of(entry.data)
    assert get_unit.call_args.args[3] == WALLBOX_TLS_UNIT
    return entry
