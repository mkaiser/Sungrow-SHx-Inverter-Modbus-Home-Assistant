"""An SG's power limit as a control: where it exists, and what it writes.

Granted by type code, ARM and DSP together, because an SG10RT reads the same
two strings as the SG15RT it was watched on, and an SG15RT-P2 refuses the
registers.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from modbus_connection import IllegalDataAddressError, IllegalDataValueError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import documented_capability_test as dct
from custom_components.sungrow_modbus.const import (
    CONF_MODE,
    DOMAIN,
    MODE_DEVICES,
    MODE_DIAGNOSTICS,
)
from custom_components.sungrow_modbus.write_owner import async_test_owns_writes
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from sungrow_modbus.capability_test.documented import CONFIRMED
from sungrow_modbus.string_inverter.firmware import POWER_LIMITATION_CONFIRMED

from .conftest import SERIAL, encode_string
from .sg_helpers import ENTRY_DATA, SG_INPUT, sg_unit

RESULTS = (
    Path(__file__).resolve().parent.parent
    / "device-diagnosis"
    / "results"
    / "string_inverter"
)
ARM, DSP = "LCD_BERYL-S_V11_V01_A", "MDSP_BERYL-S_V11_V01_A"
SG10RT, SG15RT, SG15RT_P2 = 0x2433, 0x2435, 0x2445
SWITCH, SETTING = 5006, 5007  # 5007, 5008
UNIQUE_ID = f"{SERIAL}_sg_power_limitation_setting"


class Sg(MockModbusUnit):
    """Names the unit's recorded writes for the type checker."""

    written: list[tuple[int, int]]


def _unit(code: int = SG15RT, dsp: str = DSP, limited: bool = True) -> Sg:
    """Return an SG-RT holding 110 %, its limitation switched on."""
    unit = sg_unit(
        {
            **SG_INPUT,
            **dict(enumerate(encode_string(ARM, 15), start=4953)),
            **dict(enumerate(encode_string(dsp, 15), start=4968)),
            4999: code,
            5000: 150,
            5001: 1,
        }
    )
    unit.holding = {5005: 0xCF, SWITCH: 0xAA, SETTING: 1100} if limited else {}
    unit.written = []  # type: ignore[attr-defined]

    async def answer(address: int, count: int) -> list[int]:
        if any(a not in unit.holding for a in range(address, address + count)):
            raise IllegalDataAddressError(message="illegal data address")
        return [unit.holding[a] for a in range(address, address + count)]

    async def write(address: int, value: int) -> None:
        unit.written.append((address, value))  # type: ignore[attr-defined]
        unit.holding[address] = value

    unit.read_holding_registers = answer  # type: ignore[method-assign]
    unit.write_register = write  # type: ignore[method-assign]
    return unit  # type: ignore[return-value]


async def _setup(
    hass: HomeAssistant, unit: Sg, mode: str = MODE_DEVICES
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, CONF_MODE: mode},
        unique_id=SERIAL,
        title="SG15RT",
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


def _ids(hass: HomeAssistant) -> dict[str, str]:
    """Return the limit's entity ids by domain."""
    registry = er.async_get(hass)
    return {
        item.domain: item.entity_id
        for item in registry.entities.values()
        if item.unique_id == UNIQUE_ID
    }


async def _set(hass: HomeAssistant, value: float) -> None:
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": _ids(hass)["number"], "value": value},
        blocking=True,
    )


def test_every_confirmed_key_names_a_diagnosis_that_watched_it() -> None:
    watched = set()
    for path in RESULTS.glob("*.json"):
        section = json.loads(path.read_text("utf-8")).get("sg_capability_test") or {}
        for run in section.get("runs", []):
            if any(
                step["check"] == "power_limitation_effect"
                and step["verdict"] == CONFIRMED
                for step in run["steps"]
            ):
                watched.add(run["firmware"])
    assert watched >= POWER_LIMITATION_CONFIRMED


async def test_the_limit_is_a_number_where_it_was_watched(hass: HomeAssistant) -> None:
    unit = _unit()
    await _setup(hass, unit)

    ids = _ids(hass)
    assert set(ids) == {"number"}, "one entity for the register"
    state = hass.states.get(ids["number"])
    assert state is not None
    assert float(state.state) == 110
    assert (state.attributes["min"], state.attributes["max"]) == (0, 110)
    held = er.async_get(hass).async_get_entity_id(
        "binary_sensor", DOMAIN, f"{SERIAL}_controls_held_by_test"
    )
    assert held is not None

    await _set(hass, 2.1)

    assert unit.written == [(SWITCH, 0xAA), (SETTING, 21)]
    state = hass.states.get(ids["number"])
    assert state is not None
    assert float(state.state) == 2.1


@pytest.mark.parametrize(
    "unit",
    [
        pytest.param(lambda: _unit(code=SG10RT), id="same firmware, another model"),
        pytest.param(lambda: _unit(code=SG15RT_P2), id="the P2"),
        pytest.param(lambda: _unit(dsp="MDSP_BERYL-S_V11_V01_B"), id="another DSP"),
    ],
)
async def test_the_limit_stays_a_sensor_elsewhere(hass: HomeAssistant, unit) -> None:
    await _setup(hass, unit())
    assert set(_ids(hass)) == {"sensor"}


async def test_a_refused_block_gives_neither(hass: HomeAssistant) -> None:
    await _setup(hass, _unit(limited=False))
    assert _ids(hass) == {}


async def test_a_diagnostics_entry_has_no_control(hass: HomeAssistant) -> None:
    await _setup(hass, _unit(), MODE_DIAGNOSTICS)
    assert _ids(hass) == {}


async def test_a_dongles_stale_first_answer_is_not_shown(hass: HomeAssistant) -> None:
    """A WiNet-S answers the first read after a write from its cache."""
    unit = _unit()
    await _setup(hass, unit)
    real = unit.read_holding_registers
    stale = [[0xCF, 0xAA, 1100]]

    async def cached(address: int, count: int) -> list[int]:
        return stale.pop() if stale else await real(address, count)

    unit.read_holding_registers = cached  # type: ignore[method-assign]
    await _set(hass, 50)

    assert not stale
    state = hass.states.get(_ids(hass)["number"])
    assert state is not None
    assert float(state.state) == 50


async def test_a_refused_write_is_an_error(hass: HomeAssistant) -> None:
    unit = _unit()
    entry = await _setup(hass, unit)

    async def refuse(address: int, value: int) -> None:
        raise IllegalDataValueError(message="illegal data value")

    unit.write_register = refuse  # type: ignore[method-assign]
    with pytest.raises(HomeAssistantError) as raised:
        await _set(hass, 50)
    assert raised.value.translation_key == "write_failed"
    assert entry.runtime_data.owner_writes == {}, "a refusal changed nothing"


async def test_the_limit_refuses_while_a_test_holds_it(hass: HomeAssistant) -> None:
    unit = _unit()
    entry = await _setup(hass, unit)

    async with async_test_owns_writes([entry], entry.title):
        with pytest.raises(ServiceValidationError) as raised:
            await _set(hass, 50)
    assert raised.value.translation_key == "test_has_link"
    assert unit.written == []


async def test_a_leftover_puts_the_owners_limit_back(hass: HomeAssistant) -> None:
    """The owner's limit outlives the snapshot of a run that never finished."""
    unit = _unit()
    entry = await _setup(hass, unit)
    await dct.snapshot_store(hass, entry).async_save(
        {
            "raw": {"power_limitation_switch": 0x55, "power_limitation_setting": 1100},
            "touched": ["power_limitation_switch", "power_limitation_setting"],
            "stopped_at": None,
        }
    )

    await _set(hass, 50)
    leftover = await dct.async_leftover(hass, entry)

    assert leftover is not None
    assert leftover["raw"] == {
        "power_limitation_switch": 0xAA,
        "power_limitation_setting": 500,
    }
    assert "sg_power_limit" in entry.runtime_data.owner_writes
