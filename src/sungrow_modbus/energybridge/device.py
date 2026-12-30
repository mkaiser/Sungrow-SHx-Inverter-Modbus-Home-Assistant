"""An EnergyBridge as a device, on a forwarding unit of its own behind a WiNet-S.

Like the wallbox, separate hardware on a unit of its own, reached through the
inverter entry's connection and hung off the inverter in the registry. Read
only: the point table has nothing to write.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from modbus_connection import ModbusExceptionError

from ..device import MappedDevice
from ..document_probes import UNAVAILABLE
from ..model import SETTLES_NOTHING, UpdateReport, words_text
from .registers import (
    COMPONENTS,
    SERIAL_COUNT,
    SERIAL_START,
    EnergyBridgeCounters,
    EnergyBridgeIdentity,
    EnergyBridgeLive,
)

if TYPE_CHECKING:
    from modbus_connection import ModbusUnit

#: The unit a WiNet-S forwards it on where nothing else comes first: device
#: address 246 in the dongle's device list, forwarding address 3 (#806). At
#: #839 two packs took 2 and 3 and the bridge got 4, so setup takes the unit
#: the sweep found (`sungrow_modbus.sweep`), and the cable path asks this one.
UNIT = 3

#: Worth reading often: switch, voltage, frequency, power and current. The
#: identity, and the counters with the reactive power, are on the slow tier.
FAST = ("energybridge_live",)
SLOW = tuple(name for name in COMPONENTS if name not in FAST)


class SungrowEnergyBridge(MappedDevice):
    """A Sungrow EnergyBridge's meter block on its own unit."""

    energybridge_identity: EnergyBridgeIdentity
    energybridge_live: EnergyBridgeLive
    energybridge_counters: EnergyBridgeCounters

    def __init__(self, unit: ModbusUnit, unit_id: int = UNIT) -> None:
        """Bind every component."""
        super().__init__(unit, COMPONENTS, unit_id)

    @property
    def model(self) -> str | None:
        """Name the model, from its text or its device code."""
        return self.energybridge_identity.model

    async def async_read_serial(self) -> str | None:
        """Read the bridge's serial for the device registry, never a document.

        None where the words are not text. Raises on a failed read, because
        only the caller can tell a refusal from a timeout.
        """
        words = await self.async_read_words("input", SERIAL_START, SERIAL_COUNT)
        text = words_text(words).strip()
        if not text or not all(32 <= ord(character) < 127 for character in text):
            return None
        return text

    async def async_update(self, only: tuple[str, ...] | None = None) -> UpdateReport:
        """Refresh the components in `only`, each failing alone."""
        return await self._async_update_components(only or None)


async def async_probe(unit: Any) -> bool:
    """Whether a meter answers its device code here (input 4127).

    A code, not a dongle's 0 or the unavailable sentinel. The same test the
    diagnosis makes (`document_probes.meter_unit`). An exception response
    is an answer, False; a timeout or a lost link raises, so a caller can
    tell "nothing here" from "could not ask". So does a busy dongle's 0x04 or
    0x06, which says "ask me later" of any register (`SETTLES_NOTHING`), as
    the pack's probe reads it (`battery/discovery.py`).
    """
    from ..addresses import METER_DEVICE_CODE

    try:
        words = await unit.read_input_registers(METER_DEVICE_CODE.address, 1)
    except SETTLES_NOTHING:
        raise
    except ModbusExceptionError:
        return False
    return bool(words) and int(words[0]) != 0 and int(words[0]) not in UNAVAILABLE
