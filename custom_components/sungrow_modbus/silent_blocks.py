"""Blocks the inverter never answers: learned while polling, and a diagnosis asked for.

Some firmware stays silent on a block, or closes the connection, instead of
refusing it (`sungrow_modbus.device.RefusalMemory`). The device learns it after
three polls and stops asking until the entry reloads. That firmware is then
one nobody has measured yet -- a measured one is gated before it is ever asked
(`ABSENT_ON_FIRMWARE`) -- so the owner is told which blocks were given up, and
that a diagnosis of the inverter lets the next release know it from the start.

Not fixable here, and not persistent: a reload or restart asks the blocks
again, and the issue comes back only if they are silent again.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from sungrow_modbus import Capability

from .const import DOCS_URL, DOMAIN

_LOGGER = logging.getLogger(__name__)

#: One issue per config entry: one entry is one inverter.
ISSUE_PREFIX = "silent_blocks"

#: The blocks that hold battery settings alone. An inverter without a battery
#: may never answer them (two SH5K-V13, #786), and its owner misses nothing.
BATTERY_ONLY = frozenset(
    {
        "battery_power_limits",
        "battery_start_power",
        "discharge_weekday",
        "discharge_weekend",
        "forced_charging",
    }
)

#: How to run the diagnosis, step by step, from the Sungrow dashboard.
DIAGNOSIS_URL = f"{DOCS_URL}dashboard_diagnosis.md"


def issue_id(entry: ConfigEntry) -> str:
    """Return the issue id for one entry's silent blocks."""
    return f"{ISSUE_PREFIX}_{entry.entry_id}"


def worth_reporting(
    silent: frozenset[str], capabilities: frozenset[Capability]
) -> frozenset[str]:
    """Return the silent blocks an owner should hear of.

    Without a battery the battery's own are left out; still given up, and
    still in the diagnosis.
    """
    return silent if Capability.BATTERY in capabilities else silent - BATTERY_ONLY


@callback
def async_report(
    hass: HomeAssistant,
    entry: ConfigEntry,
    firmware: str | None,
    silent: frozenset[str],
) -> None:
    """Raise or widen the issue once the device has given blocks up.

    Called after every poll of every tier, so it does nothing while the issue
    already names exactly these blocks.
    """
    if not silent:
        return
    blocks = ", ".join(sorted(silent))
    current = ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))
    if (
        current is not None
        and (current.translation_placeholders or {}).get("blocks") == blocks
    ):
        return
    _LOGGER.warning(
        "%s: %s never answered (firmware %s); not asked again until reload",
        entry.title,
        blocks,
        firmware or "unknown",
    )
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id(entry),
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_PREFIX,
        translation_placeholders={
            "name": entry.title,
            "firmware": firmware or "unknown",
            "blocks": blocks,
        },
        learn_more_url=DIAGNOSIS_URL,
    )


@callback
def async_clear(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Take the issue down: a new setup asks every block again."""
    ir.async_delete_issue(hass, DOMAIN, issue_id(entry))
