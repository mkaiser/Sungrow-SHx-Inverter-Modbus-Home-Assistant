"""A Sungrow microinverter (S450S, S800S, S1000S, S1600S): found and diagnosed.

Nothing of its map is published or measured, so it has no readings here yet:
the search recognises it by its model text and serial (`registers`), and its
diagnosis reads it raw (`BANDS`) into a document of its own (`document`).
"""

from ..dump import MICRO_INVERTER_BANDS as BANDS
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
    "SERIAL_ADDRESS",
    "SERIAL_COUNT",
    "UNIT",
    "document",
    "label_for",
    "model_of",
    "readings",
    "section",
    "serial",
]
