"""Which inverters form a master/slave cluster, as the owner said.

Each inverter is a config entry of its own, and no register names the
cluster it is in: 33500 says that it is in one, and a device address other
than 1 that it is a slave, which a WiNet-S hides. So the owner is asked, in
setup and in the options, with what was measured as the suggestion.

The answer is one record, kept in the options of every entry it is about:

    {"master": serial or None, "slaves": [serials], "asked": [serials]}

By serial, because an inverter named in the question need not be set up yet.
`asked` is every inverter the question listed, so that setting the next one
up finds the answer (`known_answer`) instead of asking again. An inverter
that is neither master nor slave stands alone.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from homeassistant.config_entries import SOURCE_IGNORE, ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr

from .const import (
    CLUSTER_ASKED,
    CLUSTER_MASTER,
    CLUSTER_SLAVES,
    CONF_CLUSTER,
    CONF_KIND,
    CONF_UNIT_ID,
    DEFAULT_UNIT_ID,
    DOMAIN,
)

type Record = dict[str, Any]


def site_identifier(serial: str) -> tuple[str, str]:
    """Return what identifies the site device of the cluster this master leads."""
    return (DOMAIN, f"{serial}_site")


def record(master: str | None, slaves: Iterable[str], asked: Iterable[str]) -> Record:
    """Return the owner's answer as it is stored."""
    return {
        CLUSTER_MASTER: master,
        CLUSTER_SLAVES: sorted(slaves),
        CLUSTER_ASKED: sorted(asked),
    }


def members(answer: Mapping[str, Any] | None) -> frozenset[str]:
    """Return the serials of a record's cluster, empty where it has none."""
    if not answer or not answer.get(CLUSTER_MASTER):
        return frozenset()
    return frozenset({answer[CLUSTER_MASTER], *answer[CLUSTER_SLAVES]})


def slaves_of(entry: ConfigEntry) -> tuple[str, ...]:
    """Return the slaves' serials where this entry is a master, else nothing."""
    answer = entry.options.get(CONF_CLUSTER) or {}
    if entry.unique_id is None or answer.get(CLUSTER_MASTER) != entry.unique_id:
        return ()
    return tuple(answer[CLUSTER_SLAVES])


def problem(master: str | None, slaves: Iterable[str]) -> str | None:
    """Return the error key of an answer that describes no cluster, or None."""
    chosen = set(slaves)
    if chosen and not master:
        return "cluster_no_master"
    if master and not chosen:
        return "cluster_no_slave"
    if master in chosen:
        return "cluster_master_is_slave"
    return None


@callback
def hybrid_entries(hass: HomeAssistant) -> dict[str, ConfigEntry]:
    """Return the entries that can be in a cluster, by serial.

    An SG, a wallbox, an iHomeManager and a Logger have a `kind`; an SHx
    entry has none.
    """
    return {
        entry.unique_id: entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.unique_id is not None
        and entry.source != SOURCE_IGNORE
        and entry.data.get(CONF_KIND) is None
    }


def label(name: str, host: str | None, serial: str, role: str | None = None) -> str:
    """Return what tells an inverter from another of the same model.

    Where it answers and what its nameplate says, in no language, and the
    role the search worked out where it did.
    """
    return " · ".join(part for part in (name, host, serial, role) if part)


@callback
def entry_label(hass: HomeAssistant, entry: ConfigEntry) -> str:
    """Return the label of an inverter set up, under the name its owner sees."""
    assert entry.unique_id is not None
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.unique_id), entry.entry_id
    )
    name = (device and (device.name_by_user or device.name)) or entry.title
    return label(name, entry.data.get(CONF_HOST), entry.unique_id)


@callback
def known_answer(hass: HomeAssistant, serial: str) -> Record | None:
    """Return what an earlier question already said about this inverter."""
    for entry in hybrid_entries(hass).values():
        answer = entry.options.get(CONF_CLUSTER)
        if answer and serial in members(answer):
            return dict(answer)
    for entry in hybrid_entries(hass).values():
        answer = entry.options.get(CONF_CLUSTER)
        if answer and serial in answer[CLUSTER_ASKED]:
            return record(None, (), answer[CLUSTER_ASKED])
    return None


def suggestion(units: Mapping[str, int]) -> tuple[str | None, list[str]]:
    """Return the master and slaves to preselect, from the measured addresses.

    Only what was measured: a device address other than 1 is a slave, and the
    one inverter left beside it is its master. Battery ownership is a hint the
    picker's list states, not a reason to preselect two inverters that may
    stand alone.
    """
    slaves = sorted(s for s, unit in units.items() if unit != DEFAULT_UNIT_ID)
    rest = [serial for serial in units if serial not in slaves]
    if not slaves or len(rest) != 1:
        return None, []
    return rest[0], slaves


@callback
def devices(hass: HomeAssistant) -> dict[str, Any]:
    """Return the clusters by device id, for the dashboard, which knows no serial.

    `unanswered` says that the device addresses make two inverters look like a
    cluster and that neither was ever asked about.
    """
    entries = hybrid_entries(hass)
    registry = dr.async_get(hass)

    def device_of(serial: str) -> str | None:
        if (entry := entries.get(serial)) is None:
            return None
        device = registry.async_get_device_by_identifier(
            (DOMAIN, serial), entry.entry_id
        )
        return device.id if device else None

    clusters = []
    for serial, entry in entries.items():
        if (master := device_of(serial)) is None or not (slaves := slaves_of(entry)):
            continue
        site = registry.async_get_device_by_identifier(
            site_identifier(serial), entry.entry_id
        )
        clusters.append(
            {
                "master": master,
                "slaves": [one for slave in slaves if (one := device_of(slave))],
                "site": site.id if site else None,
            }
        )
    unasked = {
        serial: unit_of(entry)
        for serial, entry in entries.items()
        if known_answer(hass, serial) is None
    }
    return {"clusters": clusters, "unanswered": suggestion(unasked)[0] is not None}


def unit_of(entry: ConfigEntry) -> int:
    """Return the device address an entry reads its inverter at."""
    return int(entry.data.get(CONF_UNIT_ID, DEFAULT_UNIT_ID))


@callback
def async_apply(hass: HomeAssistant, subject: str, answer: Record) -> None:
    """Store an answer in every entry it changes, which reloads them.

    `subject` is the inverter the question was asked for. A cluster that
    lost a member to this answer, or that the subject left, is dissolved; one
    the answer does not touch is left alone, because the question describes a
    single cluster and a house may have two.
    """
    chosen = members(answer)
    entries = hybrid_entries(hass)
    touched = set(chosen) | {subject}
    for entry in entries.values():
        old = members(entry.options.get(CONF_CLUSTER))
        if old & (chosen | {subject}):
            touched |= old
    for serial in touched & set(entries):
        entry = entries[serial]
        new = answer if serial in chosen else record(None, (), answer[CLUSTER_ASKED])
        if entry.options.get(CONF_CLUSTER) != new:
            hass.config_entries.async_update_entry(
                entry, options={**entry.options, CONF_CLUSTER: new}
            )


@callback
def async_forget(hass: HomeAssistant, serial: str) -> None:
    """Take a removed inverter out of every record that names it.

    Its cluster goes on without it, and ends where the master or the last
    slave went. Setting the inverter up again asks again.
    """
    for entry in hybrid_entries(hass).values():
        answer = entry.options.get(CONF_CLUSTER)
        if not answer or entry.unique_id == serial:
            continue
        if serial not in {*members(answer), *answer[CLUSTER_ASKED]}:
            continue
        master = answer[CLUSTER_MASTER]
        slaves = [s for s in answer[CLUSTER_SLAVES] if s != serial]
        if master == serial or not slaves:
            master, slaves = None, []
        asked = [s for s in answer[CLUSTER_ASKED] if s != serial]
        hass.config_entries.async_update_entry(
            entry,
            options={**entry.options, CONF_CLUSTER: record(master, slaves, asked)},
        )
