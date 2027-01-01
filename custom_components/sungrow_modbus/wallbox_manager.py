"""What else in this Home Assistant says about who controls a wallbox entry.

A wallbox at its own address cannot say who drives it, and its owner's answer
in **Configure** decides what the capability test may write. The other entries
often know better, and this compares the two:

* an inverter whose charger access port (33539) reads a port manages a
  wallbox. Over its own LAN cable it never sees which one (gerd's), so where no
  wallbox is linked to it, it *probably* manages this one;
* an iHomeManager that reports a charger (8552 not 0, or 8049 on) drives one,
  *probably* this one. It has one charger at most, and nothing names it. Its
  charger power (8594) against this wallbox's own (21308) while a car charges
  settles it: the two agreeing is *managed*, the iHomeManager's near 0 while
  this one delivers is another charger (`observe_power`);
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
from sungrow_modbus.wallbox.management import MANAGED

from .const import (
    CONF_KIND,
    CONF_WALLBOX_MANAGED_BY,
    DOMAIN,
    KIND_IHOMEMANAGER,
    KIND_WALLBOX,
)
from .coordinator import SungrowConfigEntry, SungrowRuntimeData
from .texts import Texts
from .wallbox_capability_test import declared_standalone, managing_entry

#: What the other entries make of it, as the `management` attribute says it.
PROBABLY_MANAGED = "probably managed"
DETACHED = "detached"

#: Register 8049's word for a charger that is switched on.
_CHARGER_ON = 0xAA

ISSUE_PREFIX = "wallbox_manager_contradicts"

#: The repair where an iHomeManager drives the wallbox this entry keeps a
#: connection to: one house's charge was not regulated until the entry was
#: disabled (#816). How many clients a wallbox serves is not known.
BESIDE_PREFIX = "wallbox_beside_ihomemanager"
_IHOMEMANAGER_FINDINGS = frozenset(
    {"wallbox_manager_ihomemanager", "wallbox_manager_ihomemanager_proven"}
)

#: What the wallbox must deliver before the two powers are compared: a car at
#: the 6 A minimum on one phase draws about 1.4 kW, and below this a ramp or a
#: car topping up makes any comparison noise.
CHARGING_W = 1000

#: How far the iHomeManager's charger power may be from the wallbox's own and
#: still be the same charger: a share, with a floor in watts. The two are read
#: by different polls, seconds apart.
MATCH_SHARE = 0.1
MATCH_FLOOR_W = 300

#: Under this, the iHomeManager's charger delivers nothing.
IDLE_W = 100

#: Polls in a row that must agree before a verdict is kept: one poll can catch
#: a ramp on one side, and another wallbox could charge at the same power once.
POLLS_FOR_VERDICT = 3

#: The kept verdicts, by wallbox entry id.
SAME_CHARGER = "same"
OTHER_CHARGER = "other"
_PROOFS = f"{DOMAIN}_wallbox_power_proof"


class Finding(NamedTuple):
    """What another entry says about this wallbox."""

    state: str
    manager: str
    """The other entry's title."""
    text: str
    """The key of its sentence for the owner: in `selector.flow_text` for the
    notification, and the key of its repair and its options-page warning."""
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


def ihomemanager_with_charger(hass: HomeAssistant) -> str | None:
    """Return the title of a loaded iHomeManager that reports a charger, or None."""
    for other in hass.config_entries.async_loaded_entries(DOMAIN):
        runtime: Any = getattr(other, "runtime_data", None)
        if (
            runtime is not None
            and other.data.get(CONF_KIND) == KIND_IHOMEMANAGER
            and _reports_a_charger(runtime)
        ):
            return other.title
    return None


class _Proof:
    """Where the power comparison stands for one wallbox entry."""

    def __init__(self) -> None:
        self.verdict: str | None = None
        self.detail = ""
        self.candidate: str | None = None
        self.polls = 0


def _proof(hass: HomeAssistant, entry: SungrowConfigEntry) -> _Proof:
    proofs: dict[str, _Proof] = hass.data.setdefault(_PROOFS, {})
    return proofs.setdefault(entry.entry_id, _Proof())


@callback
def async_forget(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Drop a wallbox entry's kept verdict when it unloads.

    A disabled one has given up its connection, which was all the repair
    asked for. A reload keeps the repair, and the owner's choice to ignore it.
    """
    hass.data.get(_PROOFS, {}).pop(entry.entry_id, None)
    if entry.disabled_by is not None:
        ir.async_delete_issue(hass, DOMAIN, beside_issue_id(entry))


def _charger_power(runtime: SungrowRuntimeData) -> int | None:
    coordinator = next(iter(runtime.ihomemanager.values()), None)
    if coordinator is None:
        return None
    value = coordinator.device.field("charger_power")
    return None if value is None else int(value)


def _own_power(entry: SungrowConfigEntry) -> int | None:
    runtime: Any = getattr(entry, "runtime_data", None)
    coordinator = getattr(runtime, "wallbox", None)
    if coordinator is None or not coordinator.just_read("wallbox_live"):
        # A lost or waiting link still holds the power of its last poll.
        return None
    value = coordinator.device.field("charging_power")
    return None if value is None else int(value)


def compare(own: int | None, charger: int | None) -> str | None:
    """Return what one pair of readings says, or None where it says nothing."""
    if own is None or charger is None or own < CHARGING_W:
        return None
    if abs(charger - own) <= max(MATCH_SHARE * own, MATCH_FLOOR_W):
        return SAME_CHARGER
    if abs(charger) < IDLE_W:
        return OTHER_CHARGER
    return None


@callback
def observe_power(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Compare this wallbox's power with a loaded iHomeManager's, once per poll.

    A verdict is kept after `POLLS_FOR_VERDICT` polls in a row say the same,
    until another is; a poll that says nothing breaks the row.
    """
    proof = _proof(hass, entry)
    own = _own_power(entry)
    for other in hass.config_entries.async_loaded_entries(DOMAIN):
        runtime: Any = getattr(other, "runtime_data", None)
        if runtime is None or other.data.get(CONF_KIND) != KIND_IHOMEMANAGER:
            continue
        charger = _charger_power(runtime)
        said = compare(own, charger)
        if said is None or said != proof.candidate:
            proof.candidate, proof.polls = said, 0
        if said is None:
            return
        proof.polls += 1
        if proof.polls >= POLLS_FOR_VERDICT:
            proof.verdict = said
            proof.detail = (
                f"while this wallbox delivered {own} W (register 21308), the "
                f"iHomeManager's charger read {charger} W (register 8594)"
            )
        return
    proof.candidate, proof.polls = None, 0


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
            proof = hass.data.get(_PROOFS, {}).get(entry.entry_id)
            if proof is not None and proof.verdict == SAME_CHARGER:
                return Finding(
                    MANAGED,
                    other.title,
                    "wallbox_manager_ihomemanager_proven",
                    proof.detail,
                )
            if proof is not None and proof.verdict == OTHER_CHARGER:
                continue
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


def beside_issue_id(entry: SungrowConfigEntry) -> str:
    """Return the id of the repair about sharing the wallbox's connection."""
    return f"{BESIDE_PREFIX}_{entry.entry_id}"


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
def async_poll(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """After each poll of the wallbox: compare the powers, then check."""
    observe_power(hass, entry)
    async_check(hass, entry)


@callback
def async_check(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Raise the repairs: a contradicted answer, and a shared wallbox."""
    found = finding(hass, entry)
    _check_beside(hass, entry, found)
    if found is not None and _contradicts(entry, found):
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id(entry),
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            # One issue per finding, so its words are the translation's
            # (`texts.py`); the id stays one per entry.
            translation_key=found.text,
            translation_placeholders={"name": entry.title, "manager": found.manager},
        )
        return
    if found is None and not _all_heard(hass, entry):
        return
    ir.async_delete_issue(hass, DOMAIN, issue_id(entry))


@callback
def _check_beside(
    hass: HomeAssistant, entry: SungrowConfigEntry, found: Finding | None
) -> None:
    """Say that an iHomeManager uses this wallbox too, whatever the owner answered."""
    if found is not None and found.text in _IHOMEMANAGER_FINDINGS:
        ir.async_create_issue(
            hass,
            DOMAIN,
            beside_issue_id(entry),
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=BESIDE_PREFIX,
            translation_placeholders={"name": entry.title, "manager": found.manager},
        )
    elif found is not None or _all_heard(hass, entry):
        ir.async_delete_issue(hass, DOMAIN, beside_issue_id(entry))
