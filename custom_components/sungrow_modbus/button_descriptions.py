"""Button descriptions, generated from the write table.

Do not edit by hand: `scripts/generate/descriptions.py buttons` writes this
file from `scripts/generate/tables/writes.py`, and CI checks that it matches.

Each is a command register: a press writes one word, and there is no state to
show, because a command does not read back what was sent.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from homeassistant.const import EntityCategory
from sungrow_modbus import Capability

from .entity import SungrowButtonDescription

BUTTON_DESCRIPTIONS: tuple[SungrowButtonDescription, ...] = (
    SungrowButtonDescription(
        key="global_mpp_scan",
        component="global_mpp_scan",
        field="global_mpp_scan_raw",
        translation_key="global_mpp_scan",
        requires=Capability.GLOBAL_MPP_SCAN_CONTROL,
        press_value=0xAA,
        entity_category=EntityCategory.CONFIG,
    ),
)
