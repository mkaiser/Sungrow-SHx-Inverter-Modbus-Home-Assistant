"""An SG string inverter as a device: the entry's own inverter.

Not a sub-device: where input 5000 names an SG (`identity.inverter_kind`), it
takes the place `SungrowInverter` takes for a hybrid, on unit 1 of the
entry's endpoint. It reads the identity block both inverters share
(`identity.InverterIdentity`) as the hybrid does, once and outside the tiers,
so the device registry is built from it alike; the rest is `MappedDevice`.

**The hybrid's tier names**, so an entry's interval options mean the same on
both: `realtime` moves second to second; the meter and the trackers past
three move with it but cost a read each, so they go on `fast` and `medium`;
the precise totals and the power limitation as set change rarely
(`slowest`).

**A lost connection is the hybrid's case too** (`lost_link_fails_the_poll`):
one retry per component, then the poll fails as a whole, because as an
entry's own inverter "the link is gone" is the one thing worth telling apart
from a refused block.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from modbus_connection import ModbusConnectionError, ModbusError

from ..clock import SystemClock
from ..device import MappedDevice
from ..identity import InverterIdentity
from ..model import UpdateReport
from .firmware import POWER_LIMITATION_CONFIRMED, firmware_key
from .registers import (
    COMPONENTS,
    MPPT_COUNTS,
    SgMeter,
    SgPowerLimit,
    SgPrecision,
    SgRealtime,
    SgTrackers,
    model_for,
)

if TYPE_CHECKING:
    from modbus_connection import ModbusUnit

#: Which components each tier polls, keyed as `hybrid_inverter`'s are.
TIER_COMPONENTS: dict[str, tuple[str, ...]] = {
    "realtime": ("sg_realtime",),
    "fast": ("sg_meter",),
    "medium": ("sg_trackers",),
    "slowest": ("sg_precision", "sg_power_limit", "sg_clock"),
}


class SungrowStringInverter(MappedDevice):
    """An SG on its own Modbus unit, normally 1."""

    # Declared for `mypy --strict`, as on `SungrowWallbox`.
    sg_realtime: SgRealtime
    sg_meter: SgMeter
    sg_trackers: SgTrackers
    sg_precision: SgPrecision
    sg_power_limit: SgPowerLimit
    sg_clock: SystemClock

    lost_link_fails_the_poll = True

    def __init__(self, unit: ModbusUnit, unit_id: int = 1) -> None:
        """Bind the identity and every component to a unit handle."""
        super().__init__(unit, COMPONENTS, unit_id)
        self.identity = InverterIdentity(unit)

    @property
    def serial_number(self) -> str | None:
        """Serial number, or None until the identity has been read."""
        return self.identity.serial_number or None

    @property
    def device_type_code(self) -> int | None:
        """Raw model code, or None until the identity has been read."""
        return self.identity.device_type_code

    @property
    def output_type(self) -> int | None:
        """0 single phase, 1 three-phase 3P4L, 2 three-phase 3P3L, or None."""
        return self.identity.output_type

    def serves(self, field: str) -> bool:
        """Whether a field belongs here: it read a value, and the hardware exists.

        A value is not enough for phases or trackers: a single-phase SG5.0RS
        reads phases B and C, and MPPT3 and up, as 0 rather than as the
        unavailable value. So the output type (input 5002) decides the phases,
        and the model's tracker count (`MPPT_COUNTS`) the trackers; a model
        with no count keeps every tracker that read.
        """
        if self.field(field) is None:
            return False
        if self.output_type == 0 and field.startswith(("phase_b_", "phase_c_")):
            return False
        tracker = re.fullmatch(r"mppt(\d+)_(voltage|current|power)", field)
        count = MPPT_COUNTS.get(self.device_type_code or -1)
        return tracker is None or count is None or int(tracker[1]) <= count

    @property
    def model(self) -> str | None:
        """Name the SG from input 5000, or None for a code nobody mapped."""
        return model_for(self.device_type_code)

    @property
    def limits_power(self) -> bool:
        """Whether the power limitation was watched working on this firmware."""
        return firmware_key(self) in POWER_LIMITATION_CONFIRMED

    async def async_update_identity(self) -> None:
        """Read the identity block. Raises on failure; the caller decides."""
        await self.identity.async_update()

    async def async_update_tier(self, tier: str) -> UpdateReport:
        """Poll every component belonging to one tier."""
        return await self._async_update_components(TIER_COMPONENTS[tier])

    async def async_update(self, only: tuple[str, ...] | None = None) -> UpdateReport:
        """Refresh the components in `only`, each failing alone.

        Without `only`, the identity first, as a config flow probe reads a
        hybrid; a refused identity is a failure like any component's.
        """
        report = UpdateReport()
        if only is None:
            try:
                await self.async_update_identity()
            except ModbusConnectionError:
                raise
            except ModbusError as err:
                report = UpdateReport(failed={"identity": err})
            else:
                report = UpdateReport(updated=frozenset({"identity"}))
        return report | await self._async_update_components(only)
