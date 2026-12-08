"""Every ported register decodes against the simulator's seed.

The seed is derived from the register map, so every address is in it, in
its component's space and at its width. What this catches is the path
between: a block plan that misses a field, or a field that cannot decode the
words it is handed. Either produces an entity that is simply never
populated, which on real hardware looks like an unsupported model rather than
a bug.

So this drives the whole map against the seed the simulator uses, and requires
every field to come back with a value.
"""

from __future__ import annotations

import json
from pathlib import Path

from modbus_connection.mock import MockModbusConnection
import pytest
import pytest_asyncio

from custom_components.sungrow_modbus.sensor_descriptions import SENSOR_DESCRIPTIONS
from sungrow_modbus import TIER_COMPONENTS, SungrowInverter

SEED = (
    Path(__file__).resolve().parent.parent
    / "scripts"
    / "dev"
    / "simulator_registers.json"
)

# One event loop for the module, so the module-scoped `polled` can be awaited.
pytestmark = pytest.mark.asyncio(loop_scope="module")


@pytest.fixture(scope="module")
def inverter() -> SungrowInverter:
    """Return an inverter backed by the simulator's register seed."""
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    unit = MockModbusConnection().for_unit(1)
    unit.input = {int(a): v for a, v in seed.get("input", {}).items()}
    unit.holding = {int(a): v for a, v in seed.get("holding", {}).items()}
    return SungrowInverter(unit)


@pytest_asyncio.fixture(scope="module", loop_scope="module")
async def polled(inverter: SungrowInverter) -> SungrowInverter:
    """Return the same inverter, with every tier read once."""
    await inverter.async_update_identity()
    for tier in TIER_COMPONENTS:
        await inverter.async_update_tier(tier)
    return inverter


async def test_the_seed_covers_every_tier(polled: SungrowInverter) -> None:
    for tier in TIER_COMPONENTS:
        report = await polled.async_update_tier(tier)
        assert not report.failed, f"tier {tier}: {report.failed}"


@pytest.mark.parametrize("description", SENSOR_DESCRIPTIONS, ids=lambda d: d.key)
async def test_each_sensor_reads_a_value(polled: SungrowInverter, description) -> None:
    component = polled.component(description.component)
    value = getattr(component, description.field)
    assert value is not None, (
        f"{description.key} decoded to None — check its width and register space"
    )


async def test_the_identity_block_decodes(polled: SungrowInverter) -> None:
    assert polled.serial_number
    assert polled.device_type_code is not None
    assert polled.output_type is not None


async def test_the_ems_heartbeat_reads_the_seconds_left_at_13080() -> None:
    # Measured counting down 55, 50, ... once a second after 60 was written
    # (.wiki/raw/mkaiser-ems-heartbeat-2026-12-08.md); protocol 13079.
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    unit = MockModbusConnection().for_unit(1)
    unit.input = {int(a): v for a, v in seed.get("input", {}).items()}
    unit.holding = {int(a): v for a, v in seed.get("holding", {}).items()}
    unit.holding[13079] = [55]
    inverter = SungrowInverter(unit)
    await inverter.async_update_identity()
    for tier in TIER_COMPONENTS:
        await inverter.async_update_tier(tier)
    assert inverter.component("fast_holding").ems_heartbeat == 55
