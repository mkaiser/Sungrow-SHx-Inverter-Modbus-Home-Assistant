"""A microinverter as a device: its own entry's readings, read only.

Unit 1 on its own address (`registers.UNIT`). `MappedDevice` holds the map;
this adds the tiers and the poll.

**The hybrid's tier names**, so an entry's interval options mean the same on
every kind: power and the PV inputs on `fast`, the yields and the power limit
on `medium`, what it is on `slowest`. Nothing on `realtime`: how many
connections one takes is not known, and its WLAN is often weak.

**Offline every night** (Sungrow's manual), so a lost connection is the
poll's (`lost_link_fails_the_poll`), as on an SG, and no fault.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from ..device import MappedDevice
from ..model import UpdateReport
from .registers import (
    COMPONENTS,
    MPPT_COUNTS,
    UNIT,
    MicroInverterIdentity,
    MicroInverterInputPower,
    MicroInverterInputs,
    MicroInverterInputYield,
    MicroInverterOutput,
    MicroInverterPowerLimit,
    MicroInverterRating,
    MicroInverterYield,
    model_of,
)

if TYPE_CHECKING:
    from modbus_connection import ModbusUnit

#: Which components each tier polls, keyed as `hybrid_inverter`'s are.
TIER_COMPONENTS: dict[str, tuple[str, ...]] = {
    "fast": ("output", "inputs", "input_power"),
    "medium": ("total", "input_yield", "power_limit"),
    "slowest": ("identity", "rating"),
}


class SungrowMicroInverter(MappedDevice):
    """A microinverter at unit 1."""

    # Declared for `mypy --strict`, as on `SungrowStringInverter`.
    identity: MicroInverterIdentity
    rating: MicroInverterRating
    output: MicroInverterOutput
    inputs: MicroInverterInputs
    input_power: MicroInverterInputPower
    total: MicroInverterYield
    input_yield: MicroInverterInputYield
    power_limit: MicroInverterPowerLimit

    lost_link_fails_the_poll = True

    def __init__(self, unit: ModbusUnit, unit_id: int = UNIT) -> None:
        """Bind every component to a unit handle."""
        super().__init__(unit, COMPONENTS, unit_id)

    @property
    def model(self) -> str | None:
        """The model, or None until it has been read."""
        text = self.field("model")
        return model_of(text) if isinstance(text, str) else None

    @property
    def firmware(self) -> str | None:
        """The firmware text, or None until it has been read."""
        text = self.field("firmware")
        return text if isinstance(text, str) and text else None

    def serves(self, field: str) -> bool:
        """Whether a field gets an entity: its block answered, and the input exists.

        Not whether it read a value, as on an SG: an entry is often set up at
        dawn, when a unit is still starting, and an entity left out then would
        be missing until the next reload. The model decides the PV inputs
        (`MPPT_COUNTS`); one that did not read keeps them all.
        """
        if self._fields[field] not in self._answered:
            return False
        tracker = re.match(r"mppt(\d+)_", field)
        count = MPPT_COUNTS.get(self.model or "")
        return tracker is None or count is None or int(tracker[1]) <= count

    async def async_update_tier(self, tier: str) -> UpdateReport:
        """Poll every component belonging to one tier."""
        return await self._async_update_components(TIER_COMPONENTS[tier])
