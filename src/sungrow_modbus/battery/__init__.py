"""The SBR battery: a device of its own, on a unit of its own.

Reached through the inverter's connection on whichever unit answers
(`discovery`), read as a device with its own map (`device`, `registers`),
and the source of the charge ceiling the integration offers (`power`).
"""

from .device import SungrowBattery
from .discovery import INVERTER_TYPE, PACK_UNITS, PACK_VOLTAGE, probe_units
from .power import (
    FALLBACK_W,
    LIMIT_FIELDS,
    MODELS,
    BatteryModel,
    ceiling,
    family_of,
    is_sungrow_capacity,
    model_for_capacity,
    power_from_bms,
    stacks_for_capacity,
)

__all__ = [
    "FALLBACK_W",
    "INVERTER_TYPE",
    "LIMIT_FIELDS",
    "MODELS",
    "PACK_UNITS",
    "PACK_VOLTAGE",
    "BatteryModel",
    "SungrowBattery",
    "ceiling",
    "family_of",
    "is_sungrow_capacity",
    "model_for_capacity",
    "power_from_bms",
    "probe_units",
    "stacks_for_capacity",
]
