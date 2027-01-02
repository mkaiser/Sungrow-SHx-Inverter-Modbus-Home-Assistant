"""The other cluster members' battery power, recorded beside a battery check.

Two MG6RLs on one battery in master/slave mode (#786, by their owner): a
forced charge written to the master moves the battery through the slave, and
the master's own battery power stays at 0 W. A run on the master watches only
the master, so it would judge no effect. T-389 (Shared battery in cluster)
waits for a run that shows it; these readings are what lets one show it, and
no verdict looks at them.
"""

from __future__ import annotations

from types import SimpleNamespace

from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.cluster import members_battery, record
from custom_components.sungrow_modbus.const import (
    CONF_CLUSTER,
    CONF_KIND,
    DOMAIN,
    KIND_SITE,
)
from homeassistant.core import HomeAssistant
from sungrow_modbus.capability_test.engine import _effect_row
from sungrow_modbus.capability_test.records import EffectResult

from .capability_run_helpers import runner, scripted

#: Stand-ins, not serials.
MASTER, SLAVE, ALONE = "MASTER", "SLAVE", "ALONE"


async def _bracket(full_unit: MockModbusUnit, *, with_members: bool) -> EffectResult:
    """Run a check on a master whose battery stays at 0 W while the slave's moves."""
    run = runner(full_unit)
    scripted(run, [0.0] * 200)
    slave = {"now": 0.0}
    if with_members:
        run._members_battery = lambda: {"slave 1": slave["now"], "slave 2": None}

    async def apply() -> str | None:
        slave["now"] = -3000.0  # charging, through the slave
        return None

    async def undo() -> None:
        slave["now"] = 0.0

    return await run._bracket(
        "forced charge",
        run._charging,
        "battery charge power",
        3000.0,
        apply,
        undo,
        setpoint=True,
    )


async def test_the_members_battery_power_is_recorded_before_during_and_after(
    full_unit: MockModbusUnit,
) -> None:
    watched = await _bracket(full_unit, with_members=True)
    assert watched.members == {
        "slave 1": {"before": 0.0, "during": -3000.0, "after": 0.0},
        "slave 2": {"before": None, "during": None, "after": None},
    }


async def test_the_members_decide_no_verdict(full_unit: MockModbusUnit) -> None:
    watched = await _bracket(full_unit, with_members=True)
    alone = await _bracket(full_unit, with_members=False)
    assert alone.members is None
    assert watched._replace(members=None) == alone


async def test_a_row_without_members_is_published_as_before(
    full_unit: MockModbusUnit,
) -> None:
    alone = await _bracket(full_unit, with_members=False)
    watched = await _bracket(full_unit, with_members=True)
    assert "members" not in _effect_row(alone)
    assert _effect_row(watched)["members"]["slave 1"]["during"] == -3000.0


def _inverter(hass: HomeAssistant, serial: str, battery_power: float | None) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=serial, data={})
    entry.add_to_hass(hass)
    device = SimpleNamespace(field={"battery_power": battery_power}.__getitem__)
    entry.runtime_data = SimpleNamespace(
        inverter_coordinator=SimpleNamespace(device=device)
    )


async def test_the_members_are_read_by_role_never_by_serial(
    hass: HomeAssistant,
) -> None:
    """The readings go into a document, so a member is named by its role."""
    MockConfigEntry(
        domain=DOMAIN,
        data={CONF_KIND: KIND_SITE},
        options={CONF_CLUSTER: record(MASTER, [SLAVE], [MASTER, SLAVE])},
    ).add_to_hass(hass)
    _inverter(hass, MASTER, 0)
    _inverter(hass, SLAVE, -2950)

    on_master = members_battery(hass, MASTER)
    on_slave = members_battery(hass, SLAVE)
    assert on_master is not None and on_slave is not None
    assert on_master() == {"slave 1": -2950.0}
    assert on_slave() == {"master": 0.0}


async def test_no_reader_outside_a_cluster(hass: HomeAssistant) -> None:
    """An inverter on no Site, or one that stands alone beside the master."""
    MockConfigEntry(
        domain=DOMAIN,
        data={CONF_KIND: KIND_SITE},
        options={
            CONF_CLUSTER: record(
                MASTER,
                [],
                [MASTER, ALONE],
                independent=[ALONE],
            )
        },
    ).add_to_hass(hass)
    assert members_battery(hass, "NOWHERE") is None
    assert members_battery(hass, MASTER) is None
    assert members_battery(hass, ALONE) is None
