"""Which of its two addresses a wallbox's entry uses.

A wallbox on LAN and WLAN announces itself at both, one serial behind two
addresses, and either may announce again at any time. Following every
announcement moved a working entry back and forth, a reload each time (#786).
So an announcement is only **remembered**; the entry moves once the address it
has stops answering, and remembers that one in turn, so it can come back.

Remembered rather than ignored, because a wallbox given a new address may
announce it once, before the old one is known to be gone.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant, callback
from homeassistant.util.hass_dict import HassKey

from .const import CONF_HOST_TYPED, DOMAIN

_LOGGER = logging.getLogger(__name__)

#: The address an entry does not use, by entry id. Outside the entry, so it
#: survives the reload that moving it causes.
_OTHER: HassKey[dict[str, str]] = HassKey(f"{DOMAIN}_wallbox_other_address")


@callback
def async_announced(hass: HomeAssistant, entry: ConfigEntry, host: str) -> None:
    """Remember where a wallbox announced itself, and go there if its entry waits.

    No reload from here: Home Assistant sets a waiting entry up at once when
    its device is discovered (`_abort_if_unique_id_configured`), and a second
    reload would try the address just left again.
    """
    hass.data.setdefault(_OTHER, {})[entry.entry_id] = host
    if entry.state is ConfigEntryState.SETUP_RETRY:
        async_use_other(hass, entry)


@callback
def async_use_other(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Point the entry at its wallbox's other address, if it may and has one.

    Never one whose address the owner typed. The caller sees to the reload.
    """
    others = hass.data.setdefault(_OTHER, {})
    here, other = entry.data[CONF_HOST], others.get(entry.entry_id)
    if other is None or other == here or entry.data.get(CONF_HOST_TYPED):
        return False
    others[entry.entry_id] = here
    _LOGGER.info(
        "%s does not answer at its address; trying the other one it announced",
        entry.title,
    )
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_HOST: other})
    return True


@callback
def async_forget(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Drop what is remembered for an entry that is removed."""
    hass.data.get(_OTHER, {}).pop(entry.entry_id, None)
