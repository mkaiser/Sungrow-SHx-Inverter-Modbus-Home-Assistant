"""A Sungrow microinverter: recognised by its model text, diagnosed raw.

The registers are built: the model text at input 2516, the serial at 5378, and
0 elsewhere. These tests check the wiring; what a unit answers, and the sensors
it gives, are in `test_micro_inverter_entities.py`, on two units' own words.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import sys
from typing import Any
from unittest.mock import patch

from modbus_connection import ModbusConnectionError, ModbusTimeoutError
from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import interactive_diagnosis
from custom_components.sungrow_modbus.const import (
    CONF_KIND,
    CONF_UNIT_ID,
    KIND_MICRO_INVERTER,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from sungrow_modbus import micro_inverter
from sungrow_modbus.discovery import async_identify
from sungrow_modbus.dump import MICRO_INVERTER_BANDS

from .flow_helpers import finish_sweep, open_search, setup_inverter_entry

DIAGNOSIS = (
    Path(__file__).resolve().parents[1] / "device-diagnosis" / "scripts" / "python"
)
sys.path.insert(0, str(DIAGNOSIS))

import ihomemanager_direct  # noqa: E402
import probe  # noqa: E402

HOST = "192.168.1.80"
SERIAL = "A123456789"

#: "S1600S", three words, as the owner's list gives it.
MODEL_WORDS = [0x5331, 0x3630, 0x3053]
#: The placeholder serial in six words, NUL-padded.
SERIAL_WORDS = [0x4131, 0x3233, 0x3435, 0x3637, 0x3839, 0x0000]
#: Text where a second copy of a serial could be, in a register no field reads.
GAP_TEXT = [0x4131, 0x3233, 0x3435, 0x3637, 0x3839]


def _words(text: str) -> list[int]:
    raw = text.encode().ljust(2 * ((len(text) + 1) // 2), b"\x00")
    return [int.from_bytes(raw[i : i + 2], "big") for i in range(0, len(raw), 2)]


def micro_registers(model: list[int] = MODEL_WORDS) -> dict[int, int]:
    """Protocol address to word: every band answered, the identity planted."""
    inputs: dict[int, int] = {}
    for space, start, count, _why in MICRO_INVERTER_BANDS:
        if space == "input":
            for address in range(start, start + count):
                inputs[address] = 0
    inputs.update({2515 + i: w for i, w in enumerate(model)})
    inputs.update({5377 + i: w for i, w in enumerate(SERIAL_WORDS)})
    inputs.update({2504 + i: w for i, w in enumerate(GAP_TEXT)})
    # 4990 answers empty, as a micro that answers the hybrid's block might.
    for address in range(4989, 4999):
        inputs[address] = 0
    return inputs


def micro_unit() -> MockModbusUnit:
    unit = MockModbusConnection().for_unit(1)
    unit.input = micro_registers()
    unit.holding = {
        address: 0
        for space, start, count, _why in MICRO_INVERTER_BANDS
        if space == "holding"
        for address in range(start, start + count)
    }
    return unit


class _Unit:
    """A unit holding protocol addresses, refusing everything else."""

    def __init__(self, registers: dict[int, int]) -> None:
        self.registers = registers

    async def read_input_registers(self, address: int, count: int) -> list[int]:
        if address not in self.registers:
            raise ModbusTimeoutError
        return [self.registers.get(address + i, 0) for i in range(count)]

    async def read_holding_registers(self, address: int, count: int) -> list[int]:
        raise ModbusTimeoutError


class _Connection:
    def __init__(self, units: dict[int, dict[int, int]]) -> None:
        self.units = units

    def for_unit(self, unit: int) -> _Unit:
        return _Unit(self.units.get(unit, {}))

    async def close(self) -> None:
        return None


def _factory(connection: _Connection) -> Any:
    return lambda *_args, **_kwargs: connection


# -- the library --------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "model"),
    [("S1600S", "S1600S"), ("S800S\x00", "S800S"), ("SH10RT", None), ("", None)],
)
def test_only_a_micros_model_text_names_one(text: str, model: str | None) -> None:
    assert micro_inverter.model_of(text) == model


@pytest.mark.asyncio
async def test_the_search_recognises_one_where_4990_names_nothing() -> None:
    registers = micro_registers()
    connection = _Connection({1: registers})

    who = await async_identify(HOST, connection_factory=_factory(connection))

    assert who.kind == "micro_inverter"
    assert (who.serial, who.model, who.unit) == (SERIAL, "S1600S", 1)


@pytest.mark.asyncio
async def test_the_search_recognises_one_that_refuses_4990() -> None:
    registers = {
        address: word
        for address, word in micro_registers().items()
        if not 4989 <= address < 4999
    }
    connection = _Connection({1: registers})

    who = await async_identify(HOST, connection_factory=_factory(connection))

    assert who.kind == "micro_inverter"
    assert who.serial == SERIAL


@pytest.mark.asyncio
async def test_another_text_at_2516_is_not_taken_for_one() -> None:
    connection = _Connection({1: micro_registers(_words("SH10RT"))})

    who = await async_identify(HOST, connection_factory=_factory(connection))

    assert who.kind is None
    assert who.error == "answered, but reported no serial"


def _raw() -> dict[str, dict[str, int]]:
    return {"input": {str(a): w for a, w in micro_registers().items()}}


def test_its_document_publishes_no_serial() -> None:
    section = micro_inverter.section(_raw(), port=502)
    words = section["register_dump"]["input"]

    assert [words[str(5377 + i)] for i in range(6)] == [None] * 6
    assert section["serial_anonymized_hashed"].startswith("anon-")
    assert [record["register"] for record in section["masked_text"]] == [2505]
    assert section["readings"]["model"]["value"] == "S1600S"
    assert section["readings"]["model"]["known_model"] is True
    assert SERIAL not in json.dumps(section)


def test_its_document_is_named_by_model_and_stand_in() -> None:
    from sungrow_modbus import label_for

    section = micro_inverter.section(_raw(), port=502)
    document = micro_inverter.document(
        command_line="test",
        read_at="2026-12-20T12:00:00+00:00",
        user_inputs={"reporter": "Someone"},
        host="",
        connection={"protocol": "Modbus TCP", "port": 502},
        micro_inverter=section,
    )

    assert label_for(document) == (
        f"s1600s-someone-{section['serial_anonymized_hashed']}"
    )


def test_the_scripts_read_it_by_its_own_package() -> None:
    assert ihomemanager_direct.PACKAGES["micro_inverter"] is micro_inverter
    who = probe.Identity(SERIAL, None, "S1600S", None, 1, "micro_inverter")
    assert "a microinverter" in probe.described(who)


# -- Home Assistant -----------------------------------------------------------


async def test_the_search_offers_it_for_its_diagnosis(
    hass: HomeAssistant, no_setup: None
) -> None:
    async def sweep(network: str, *, port: int, **kwargs: object) -> list[str]:
        return [HOST] if port == 502 else []

    class _Temporary:
        async def __aenter__(self) -> MockModbusUnit:
            return micro_unit()

        async def __aexit__(self, *args: object) -> None:
            return None

    def temporary_unit(hass, params, unit_id):
        if unit_id != 1:
            raise ModbusConnectionError("nothing listening")
        return _Temporary()

    with (
        patch("custom_components.sungrow_modbus.config_flow_search.async_sweep", sweep),
        patch(
            "custom_components.sungrow_modbus.config_flow_probes.async_hostname",
            return_value=None,
        ),
        patch(
            "custom_components.sungrow_modbus.config_flow_probes.async_mac_prefix",
            return_value=None,
        ),
        patch(
            "custom_components.sungrow_modbus.config_flow_probes.async_get_temporary_unit",
            side_effect=temporary_unit,
        ),
    ):
        result = await finish_sweep(hass, await open_search(hass))

        assert result["step_id"] == "pick"
        options = result["data_schema"].schema[CONF_HOST].config["options"]
        label = next(o["label"] for o in options if o["value"] == HOST)
        assert "S1600S" in label
        assert "diagnosis only" in label
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: HOST}
        )
        while result["type"] is FlowResultType.FORM:
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {}
            )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_KIND] == KIND_MICRO_INVERTER
    assert result["data"][CONF_UNIT_ID] == 1
    assert result["context"]["unique_id"] == SERIAL


async def _setup(hass: HomeAssistant, unit: MockModbusUnit) -> MockConfigEntry:
    return await setup_inverter_entry(
        hass,
        unit,
        data={CONF_HOST: HOST, CONF_PORT: 502, CONF_KIND: KIND_MICRO_INVERTER},
        title="S1600S",
        check=False,
    )


async def test_its_entry_has_its_diagnosis_and_no_options(
    hass: HomeAssistant,
) -> None:
    entry = await _setup(hass, micro_unit())

    assert entry.state is ConfigEntryState.LOADED
    keys = {
        e.unique_id.removeprefix(f"{entry.unique_id}_")
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    }
    assert {key for key in keys if not key.startswith("micro_")} == {
        "diagnosis_start",
        "diagnosis_stop",
        "diagnosis_progress",
        "diagnosis_step",
        "diagnosis_finished",
        "diagnosis_recording",
        "clear_diagnosis_recording",
    }
    options = await hass.config_entries.options.async_init(entry.entry_id)
    assert options["reason"] == "micro_inverter_entry"


async def test_it_offers_its_power_limit_step(hass: HomeAssistant) -> None:
    unit = micro_unit()
    unit.input.update({2581 + i: w for i, w in enumerate(_words("V11.2"))})
    unit.input.update({5505: 5, 5506: 0, 5507: 0, 5508: 0})
    entry = await _setup(hass, unit)

    runner = entry.runtime_data.interactive_diagnosis
    assert [step.id for step in runner.steps] == ["micro_inverter_power_limit"]
    assert runner._firmware() == "V11.2"
    unit.input[5508] = 800
    runner.async_start("micro_inverter_power_limit", {"limit_w": 800})
    await asyncio.sleep(0)
    await hass.async_block_till_done()
    runner.async_end("done")
    await hass.async_block_till_done(wait_background_tasks=True)

    [result] = runner.results
    assert result["verdict"]["limit_unit"] == "W"
    document: dict[str, Any] = {}
    await interactive_diagnosis.async_attach(document, entry)
    assert document["interactive_diagnosis"]
    assert SERIAL not in json.dumps(document)


async def test_its_diagnosis_masks_its_serial(hass: HomeAssistant) -> None:
    entry = await _setup(hass, micro_unit())
    runner = entry.runtime_data.diagnosis
    with patch(
        "custom_components.sungrow_modbus.device_diagnosis.persistent_notification"
    ):
        assert runner.async_start()
        await hass.async_block_till_done(wait_background_tasks=True)

    assert runner.state.error is None, runner.state.error
    document = runner.state.document
    assert document["document"] == "micro_inverter"
    assert document["micro_inverter"]["masked_text"]
    assert SERIAL not in json.dumps(document)


async def test_a_unit_offline_at_night_waits(hass: HomeAssistant) -> None:
    silent = MockModbusConnection().for_unit(1)
    silent.input = {}
    silent.holding = {}

    entry = await _setup(hass, silent)

    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_a_moved_entry_is_set_up_again_at_its_new_address(
    hass: HomeAssistant,
) -> None:
    """A move changes a loaded entry's data and leaves the reload to it."""
    entry = await _setup(hass, micro_unit())
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=micro_unit(),
    ) as opened:
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, CONF_PORT: 503}
        )
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert opened.call_args.args[2].port == 503
