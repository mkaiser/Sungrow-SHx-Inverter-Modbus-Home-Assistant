"""What else in this Home Assistant says about who controls a wallbox entry.

A wallbox at its own address cannot say who drives it, and its owner's answer
in **Configure** decides what the capability test may write. The other entries
often know better, and this compares the two:

* an inverter whose charger access port (33539) reads a port manages a
  wallbox. Over its own LAN cable it never sees which one (gerd's), so where no
  wallbox is linked to it, it *probably* manages this one;
* an iHomeManager that reports a charger (8552 not 0, or 8049 on) drives one,
  *probably* this one. It has one charger at most, and nothing names it;
* an inverter named as this wallbox's manager whose port reads Off manages
  none: the wallbox was *detached* (wiki: register-33539).

It warns and never refuses, since a house can have two wallboxes: a repair
where the owner's answer contradicts what is read, and the same sentence in
**Configure** and before an extended test. An entry that is not loaded, or a
register without an answer, says nothing: neither raises the repair, and
neither takes it down.
"""

from __future__ import annotations

from typing import Any, NamedTuple

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from sungrow_modbus.hybrid_inverter.capabilities import Capability
from sungrow_modbus.hybrid_inverter.ev_charger import wallbox_on_port

from .const import (
    CONF_KIND,
    CONF_WALLBOX_MANAGED_BY,
    DOMAIN,
    KIND_IHOMEMANAGER,
    KIND_WALLBOX,
)
from .coordinator import SungrowConfigEntry, SungrowRuntimeData
from .texts import Texts, async_cached_texts
from .wallbox_capability_test import declared_standalone, managing_entry

#: What the other entries make of it, as the `management` attribute says it.
PROBABLY_MANAGED = "probably managed"
DETACHED = "detached"

#: Register 8049's word for a charger that is switched on.
_CHARGER_ON = 0xAA

ISSUE_PREFIX = "wallbox_manager_contradicts"


class Finding(NamedTuple):
    """What another entry says about this wallbox."""

    state: str
    manager: str
    """The other entry's title."""
    text: str
    """The key of its sentence for the owner, in `selector.flow_text`."""
    detail: str
    """The reading behind it, for the attribute, in English."""


def _port_open(runtime: SungrowRuntimeData) -> bool | None:
    """Whether the inverter's charger access port couples a wallbox, as last read."""
    try:
        raw = runtime.inverter_coordinator.device.field("ev_charger_access_port_raw")
    except AttributeError:
        raw = None
    if raw is not None:
        return wallbox_on_port(int(raw))
    return True if Capability.EV_CHARGER_PORT in runtime.capabilities else None


def _reports_a_charger(runtime: SungrowRuntimeData) -> bool:
    """Whether an iHomeManager reports a charger (wiki: device-ihomemanager)."""
    coordinator = next(iter(runtime.ihomemanager.values()), None)
    if coordinator is None:
        return False
    device = coordinator.device
    return (
        bool(device.field("charger_status_raw"))
        or device.field("charger_enabled_raw") == _CHARGER_ON
    )


def finding(hass: HomeAssistant, entry: SungrowConfigEntry) -> Finding | None:
    """Return what another entry says about who controls this wallbox, or None.

    None too where the linked inverter manages it, as everything here expects.
    """
    if entry.data.get(CONF_KIND) != KIND_WALLBOX:
        return None
    if (linked := managing_entry(hass, entry)) is not None:
        if _port_open(linked.runtime_data) is not False:
            return None
        return Finding(
            DETACHED,
            linked.title,
            "wallbox_manager_detached",
            "the inverter linked to it has its charger access port (register "
            "33539) Off, so it manages no wallbox",
        )
    for other in hass.config_entries.async_loaded_entries(DOMAIN):
        # A Site has no `runtime_data`.
        runtime: Any = getattr(other, "runtime_data", None)
        if runtime is None or other.data.get(CONF_KIND) not in (
            None,
            KIND_IHOMEMANAGER,
        ):
            continue
        if other.data.get(CONF_KIND) == KIND_IHOMEMANAGER:
            if _reports_a_charger(runtime):
                return Finding(
                    PROBABLY_MANAGED,
                    other.title,
                    "wallbox_manager_ihomemanager",
                    "an iHomeManager here reports a charger, and it has one at most",
                )
        elif (
            runtime.wallbox is None
            and runtime.wallbox_elsewhere is None
            and _port_open(runtime)
        ):
            return Finding(
                PROBABLY_MANAGED,
                other.title,
                "wallbox_manager_inverter",
                "an inverter here has a wallbox at its charger access port "
                "(register 33539), and none is linked to it",
            )
    return None


def warning(texts: Texts, found: Finding | None) -> str:
    """Return the finding as a sentence for the owner, "" for none."""
    return "" if found is None else texts(found.text, manager=found.manager)


def issue_id(entry: SungrowConfigEntry) -> str:
    """Return the id of this entry's repair; it ends in the entry's id."""
    return f"{ISSUE_PREFIX}_{entry.entry_id}"


def _contradicts(entry: SungrowConfigEntry, found: Finding) -> bool:
    """Whether the owner's answer says otherwise than what was read."""
    if found.state == DETACHED:
        return bool(entry.options.get(CONF_WALLBOX_MANAGED_BY))
    return declared_standalone(entry)


def _all_heard(hass: HomeAssistant, entry: SungrowConfigEntry) -> bool:
    """Whether every entry that could contradict the owner is loaded and read.

    Until then an issue stands: taken down and raised again at each restart,
    it would come back to somebody who had chosen to ignore it.
    """
    for other in hass.config_entries.async_entries(DOMAIN):
        if other.entry_id == entry.entry_id or other.disabled_by is not None:
            continue
        if other.data.get(CONF_KIND) not in (None, KIND_IHOMEMANAGER):
            continue
        if other.source != "ignore" and other.state is not ConfigEntryState.LOADED:
            return False
    return True


@callback
def async_check(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Raise the repair where the owner's answer contradicts the readings."""
    found = finding(hass, entry)
    if found is not None and _contradicts(entry, found):
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id(entry),
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_PREFIX,
            translation_placeholders={
                "name": entry.title,
                "what": warning(async_cached_texts(hass), found),
            },
        )
        return
    if found is None and not _all_heard(hass, entry):
        return
    ir.async_delete_issue(hass, DOMAIN, issue_id(entry))
