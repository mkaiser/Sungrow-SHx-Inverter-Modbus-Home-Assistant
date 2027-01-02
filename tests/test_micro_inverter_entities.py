"""A microinverter's readings, from the two units measured.

The registers are those units' own words, from their committed documents
(two S1600S on PEARL-S_03001.02.04), so the decoding is checked against what a
device answered, and their owner checked those figures against the app. The
wiring is checked with them in Home Assistant: which entities exist, what they
show, and what a night does to them.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from modbus_connection import IllegalDataAddressError, ModbusTimeoutError
from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_KIND,
    CONF_UNIT_ID,
    DOMAIN,
    KIND_MICRO_INVERTER,
)
from custom_components.sungrow_modbus.micro_inverter_descriptions import (
    MICRO_INVERTER_DESCRIPTIONS,
    PREFIX,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from sungrow_modbus.micro_inverter import (
    MPPT_COUNTS,
    TIER_COMPONENTS,
    SungrowMicroInverter,
    readings,
)

from .flow_helpers import setup_inverter_entry

RESULTS = (
    Path(__file__).resolve().parent.parent
    / "device-diagnosis"
    / "results"
    / "micro_inverter"
)
#: Four inputs in use, its output limited, in the sun.
GARAGE = RESULTS / "s1600s-pvsonnenfreund-anon-067133.json"
#: Three inputs in use, no limit, in weak light.
BALCONY = RESULTS / "s1600s-pvsonnenfreund-anon-335471.json"

HOST = "192.168.1.80"
SERIAL = "A123456789"
#: The stand-in serial in the six words of input 5378, which a document masks.
SERIAL_WORDS = [0x4131, 0x3233, 0x3435, 0x3637, 0x3839, 0x0000]


def _dump(path: Path) -> dict[str, dict[str, int | None]]:
    document = json.loads(path.read_text(encoding="utf-8"))
    dump: dict[str, dict[str, int | None]] = document["micro_inverter"]["register_dump"]
    return dump


def _measured(path: Path = GARAGE, model: str | None = None) -> MockModbusUnit:
    """Return a unit answering the measured words, its serial a stand-in."""
    unit = MockModbusConnection().for_unit(1)
    dump = _dump(path)
    unit.input = {int(a): w for a, w in dump["input"].items() if w is not None}
    unit.holding = {int(a): w for a, w in dump["holding"].items() if w is not None}
    unit.input.update({5377 + i: word for i, word in enumerate(SERIAL_WORDS)})
    if model is not None:
        text = model.encode().ljust(6, b"\x00")
        unit.input.update(
            {2515 + i: int.from_bytes(text[2 * i : 2 * i + 2], "big") for i in range(3)}
        )
    return unit


async def _polled(unit: MockModbusUnit) -> SungrowMicroInverter:
    device = SungrowMicroInverter(unit)
    for tier in TIER_COMPONENTS:
        report = await device.async_update_tier(tier)
        assert not report.failed, report.failed
    return device


def test_every_description_reads_a_decoded_field() -> None:
    """A field that exists, never a `_raw` code, under the device's prefix."""
    names = SungrowMicroInverter(_measured()).field_names
    keys = [d.key for d in MICRO_INVERTER_DESCRIPTIONS]
    assert len(keys) == len(set(keys))
    for description in MICRO_INVERTER_DESCRIPTIONS:
        assert description.key == f"{PREFIX}{description.field}"
        assert description.field in names, description.field
        assert not description.field.endswith("_raw")


def test_every_component_is_polled_by_one_tier() -> None:
    polled = [c for components in TIER_COMPONENTS.values() for c in components]
    assert len(polled) == len(set(polled))
    assert {d.component for d in MICRO_INVERTER_DESCRIPTIONS} <= set(polled)


@pytest.mark.parametrize(
    ("path", "field", "expected"),
    [
        # Both figures the owner gave beside the app's (#773).
        (GARAGE, "total_yield", 1491.9),
        (GARAGE, "active_power", 589),
        (GARAGE, "total_dc_power", 632),
        (BALCONY, "total_yield", 594.9),
        (BALCONY, "active_power", 38),
        (BALCONY, "total_dc_power", 71),
        (GARAGE, "operating_state", "Running, power limited"),
        (BALCONY, "operating_state", "Running"),
        (GARAGE, "power_limitation", "on"),
        (BALCONY, "power_limitation", "off"),
        (GARAGE, "power_limit", 800),
        (GARAGE, "rated_active_power", 1.6),
        (GARAGE, "power_factor", 0.999),
        (GARAGE, "grid_frequency", 50.02),
        (GARAGE, "device_temperature", 33.2),
        (GARAGE, "grid_voltage", 229.1),
        (GARAGE, "grid_current", 2.6),
        (GARAGE, "mppt1_voltage", 43.5),
        (GARAGE, "mppt4_current", 3.6),
        (GARAGE, "mppt3_yield", 409.97),
        (BALCONY, "mppt4_power", 0),
    ],
)
async def test_the_measured_units_decode(
    path: Path, field: str, expected: object
) -> None:
    device = await _polled(_measured(path))
    assert device.field(field) == pytest.approx(expected)


@pytest.mark.parametrize("path", sorted(RESULTS.glob("*.json")), ids=lambda p: p.stem)
def test_the_inputs_add_up_to_the_total(path: Path) -> None:
    """Every document read so far: 5236 is the sum of the four inputs."""
    found = readings(_dump(path))
    inputs = [found[f"mppt{n}_power"]["value"] for n in range(1, 5)]
    assert sum(inputs) == found["total_dc_power"]["value"]


@pytest.mark.parametrize(
    ("raw", "celsius"), [(0xFFFF, -0.1), (0xFF9C, -10.0), (0, 0.0)]
)
async def test_a_temperature_below_zero_is_a_reading(raw: int, celsius: float) -> None:
    """0xFFFF is -0.1 here, and not "unavailable" as elsewhere."""
    unit = _measured()
    unit.input[5244] = raw
    assert (await _polled(unit)).field("device_temperature") == pytest.approx(celsius)


@pytest.mark.parametrize("raw", [32, 256, 8192])
async def test_a_limitation_code_nobody_settled_is_no_state(raw: int) -> None:
    unit = _measured()
    unit.input[5505] = raw
    device = await _polled(unit)
    assert device.field("power_limitation") is None
    assert device.field("power_limit") == 800


async def _setup(hass: HomeAssistant, unit: MockModbusUnit) -> MockConfigEntry:
    return await setup_inverter_entry(
        hass,
        unit,
        data={
            CONF_HOST: HOST,
            CONF_PORT: 502,
            CONF_UNIT_ID: 1,
            CONF_KIND: KIND_MICRO_INVERTER,
        },
        unique_id=SERIAL,
        title="Garage",
    )


def _readings(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, str]:
    """Each reading's key without its prefix, to its entity id."""
    return {
        key.removeprefix(PREFIX): e.entity_id
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if (key := e.unique_id.removeprefix(f"{SERIAL}_")).startswith(PREFIX)
    }


def _state(hass: HomeAssistant, entity_id: str) -> str:
    found = hass.states.get(entity_id)
    assert found is not None, entity_id
    return found.state


async def test_the_entry_shows_the_measured_values(hass: HomeAssistant) -> None:
    # The version passed to `DeviceInfo`, never set by key (deprecated in core).
    with patch.object(dr, "_report_deprecated_mapping_use") as deprecated:
        entry = await _setup(hass, _measured())
    deprecated.assert_not_called()

    assert entry.state is ConfigEntryState.LOADED
    found = _readings(hass, entry)
    assert set(found) == {d.field for d in MICRO_INVERTER_DESCRIPTIONS}
    assert float(_state(hass, found["active_power"])) == 589
    assert float(_state(hass, found["total_yield"])) == 1491.9
    assert _state(hass, found["operating_state"]) == "running_power_limited"
    assert _state(hass, found["power_limitation"]) == "on"
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert (DOMAIN, SERIAL) in device.identifiers
    assert (device.model, device.sw_version) == ("S1600S", "PEARL-S_03001.02.04")


@pytest.mark.parametrize(("model", "inputs"), sorted(MPPT_COUNTS.items()))
async def test_the_model_decides_the_pv_inputs(
    hass: HomeAssistant, model: str, inputs: int
) -> None:
    """Datasheet V10: an S800S has two, whatever the registers behind them read."""
    entry = await _setup(hass, _measured(model=model))

    found = _readings(hass, entry)
    powers = {key for key in found if key.startswith("mppt") and key.endswith("_power")}
    assert powers == {f"mppt{n}_power" for n in range(1, inputs + 1)}


async def test_a_unit_set_up_while_starting_has_every_entity(
    hass: HomeAssistant,
) -> None:
    """At dawn a block may answer without a value: unknown, and not left out."""
    unit = _measured()
    unit.input.update({5220: 0x1600, 5246: 0xFFFF, 5332: 0xFFFF})
    entry = await _setup(hass, unit)

    found = _readings(hass, entry)
    assert _state(hass, found["operating_state"]) == "starting"
    assert _state(hass, found["grid_voltage"]) == STATE_UNKNOWN
    assert _state(hass, found["mppt1_voltage"]) == STATE_UNKNOWN


async def test_a_refused_block_makes_no_entities(hass: HomeAssistant) -> None:
    """Another model may not have the yields per input: nothing is invented."""
    unit = _measured()
    real = unit.read_input_registers

    async def refuse_the_yields(address: int, count: int) -> list[int]:
        if address >= 6000:
            raise IllegalDataAddressError(message="illegal data address")
        return await real(address, count)

    unit.read_input_registers = refuse_the_yields  # type: ignore[method-assign]
    entry = await _setup(hass, unit)

    found = _readings(hass, entry)
    assert not any(key.endswith("_yield") and key != "total_yield" for key in found)
    assert "mppt1_power" in found


async def test_a_night_makes_the_readings_unavailable_and_the_morning_ends_it(
    hass: HomeAssistant,
) -> None:
    unit = _measured()
    entry = await _setup(hass, unit)
    found = _readings(hass, entry)
    coordinator = entry.runtime_data.micro_inverter["output"]

    async def offline(_address: int, _count: int) -> list[int]:
        raise ModbusTimeoutError("timed out")

    with patch.object(unit, "read_input_registers", offline):
        for _ in range(5):
            await coordinator.async_refresh()
        await hass.async_block_till_done()
        assert _state(hass, found["active_power"]) == STATE_UNAVAILABLE

    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert float(_state(hass, found["active_power"])) == 589
