"""A Sungrow microinverter (S450S, S800S, S1000S, S1600S): found, read, diagnosed.

The search recognises it by its model text and serial, its readings come from
an owner's map (`registers`, `device`), read only, and its diagnosis reads it
raw (`BANDS`) into a document of its own (`document`).
"""

from ..dump import MICRO_INVERTER_BANDS as BANDS
from .device import TIER_COMPONENTS, SungrowMicroInverter
from .document import (
    MASKED,
    MICRO_INVERTER_DOCUMENT,
    document,
    label_for,
    readings,
    section,
    serial,
)
from .registers import (
    COMPONENTS,
    CONFIDENCE,
    MODEL_ADDRESS,
    MODEL_COUNT,
    MODELS,
    MPPT_COUNTS,
    SERIAL_ADDRESS,
    SERIAL_COUNT,
    UNIT,
    model_of,
)

DOCUMENT = MICRO_INVERTER_DOCUMENT

__all__ = [
    "BANDS",
    "COMPONENTS",
    "CONFIDENCE",
    "DOCUMENT",
    "MASKED",
    "MICRO_INVERTER_DOCUMENT",
    "MODELS",
    "MODEL_ADDRESS",
    "MODEL_COUNT",
    "MPPT_COUNTS",
    "SERIAL_ADDRESS",
    "SERIAL_COUNT",
    "TIER_COMPONENTS",
    "UNIT",
    "SungrowMicroInverter",
    "document",
    "label_for",
    "model_of",
    "readings",
    "section",
    "serial",
]
