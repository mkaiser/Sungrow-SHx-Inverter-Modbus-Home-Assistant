"""Which inverters form a master/slave cluster, as the owner said.

Each inverter is a config entry of its own, and no register names the
cluster it is in: 33500 says that it is in one, and a device address other
than 1 that it is a slave, which a WiNet-S hides. So the owner is asked, in
setup and in the options, with what was measured as the suggestion.

A cluster is a config entry too, the **Site**, beside its inverters' entries:
it holds the answer, and `site.py` adds the members up on it. The answer is
one record in its options:

    {"master": serial, "slaves": [serials], "asked": [serials]}

Beside it, `other_inverters` has the inverters that make power in this house
and are in no cluster with it (`others`).

By serial, because an inverter named in the question need not be set up yet.
`asked` is every inverter the question listed, so that setting the next one
up finds the answer (`known_answer`) instead of asking again. An inverter
that is neither master nor slave stands alone, and where that was the whole
answer there is no Site: the inverters remember having been asked
(`CONF_CLUSTER_ASKED`).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from homeassistant.config_entries import SOURCE_IGNORE, SOURCE_IMPORT, ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant, callback, split_entity_id
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)

from .const import (
    CLUSTER_ASKED,
    CLUSTER_MASTER,
    CLUSTER_SLAVES,
    CONF_CLUSTER,
    CONF_CLUSTER_ASKED,
    CONF_EXTERNAL_PLACEMENT,
    CONF_EXTERNAL_SOURCES,
    CONF_KIND,
    CONF_OTHERS,
    CONF_UNIT_ID,
    DEFAULT_UNIT_ID,
    DOMAIN,
    KIND_SITE,
    OTHER_DAILY_ENERGY,
    OTHER_NAME,
    OTHER_OWN_METER,
    OTHER_POWER,
    PLACEMENT_BEHIND_METER,
    PLACEMENT_SEPARATE,
    ROLE_MASTER,
    ROLE_SLAVE,
)

type Record = dict[str, Any]


def site_identifier(site: ConfigEntry) -> tuple[str, str]:
    """Return what identifies a Site's device.

    By its entry and not by the master's serial: the owner may name another
    master, and the device, its sensors and their history stay.
    """
    return (DOMAIN, site.entry_id)


def record(master: str | None, slaves: Iterable[str], asked: Iterable[str]) -> Record:
    """Return the owner's answer, as a Site stores it."""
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


@callback
def site_entries(hass: HomeAssistant) -> list[ConfigEntry]:
    """Return the Site entries, one per cluster."""
    return [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.data.get(CONF_KIND) == KIND_SITE
    ]


@callback
def site_of(hass: HomeAssistant, serial: str) -> ConfigEntry | None:
    """Return the Site this inverter is counted on, or None."""
    for site in site_entries(hass):
        if serial in members(site.options[CONF_CLUSTER]):
            return site
    return None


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

    An SG, a wallbox, an iHomeManager, a Logger and a Site have a `kind`; an
    SHx entry has none.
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
    if (site := site_of(hass, serial)) is not None:
        return dict(site.options[CONF_CLUSTER])
    lists = [
        *(site.options[CONF_CLUSTER][CLUSTER_ASKED] for site in site_entries(hass)),
        *(
            entry.options.get(CONF_CLUSTER_ASKED, ())
            for entry in hybrid_entries(hass).values()
        ),
    ]
    for asked in lists:
        if serial in asked:
            return record(None, (), asked)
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
    entities = er.async_get(hass)

    def device_of(serial: str) -> str | None:
        if (entry := entries.get(serial)) is None:
            return None
        device = registry.async_get_device_by_identifier(
            (DOMAIN, serial), entry.entry_id
        )
        return device.id if device else None

    clusters = []
    for site in site_entries(hass):
        answer = site.options[CONF_CLUSTER]
        if (master := device_of(answer[CLUSTER_MASTER])) is None:
            continue
        device = registry.async_get_device_by_identifier(
            site_identifier(site), site.entry_id
        )
        clusters.append(
            {
                "master": master,
                "slaves": [
                    one for slave in answer[CLUSTER_SLAVES] if (one := device_of(slave))
                ],
                "site": device.id if device else None,
                "others": [
                    {
                        "name": one[OTHER_NAME],
                        "power": one[OTHER_POWER],
                        "daily_energy": one.get(OTHER_DAILY_ENERGY),
                        "own_meter": bool(one.get(OTHER_OWN_METER)),
                        "device": (
                            entity.device_id
                            if (entity := entities.async_get(one[OTHER_POWER]))
                            else None
                        ),
                    }
                    for one in others(hass, site)
                ],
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
def async_store(hass: HomeAssistant, answer: Record) -> None:
    """Keep an answer: a cluster on a Site, "none of them" on the inverters.

    The Site of the same master is changed and anything else becomes a new
    one, made by a flow of its own because an entry is made no other way. A
    cluster the answer does not touch is left alone: the question describes
    one, and a house may have two.
    """
    if not members(answer):
        _async_mark_asked(hass, answer[CLUSTER_ASKED])
        return
    site = next(
        (
            one
            for one in site_entries(hass)
            if one.options[CONF_CLUSTER][CLUSTER_MASTER] == answer[CLUSTER_MASTER]
        ),
        None,
    )
    async_replace_others(hass, answer, site)
    if site is not None:
        hass.config_entries.async_update_entry(
            site, options={**site.options, CONF_CLUSTER: answer}
        )
        return
    hass.async_create_task(
        hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_IMPORT}, data=answer
        ),
        "sungrow_modbus site",
    )


@callback
def async_replace_others(
    hass: HomeAssistant, answer: Record, keep: ConfigEntry | None
) -> None:
    """Remove every other Site that counts an inverter of this answer.

    An inverter is in one cluster, and one counted on two Sites would be in
    both sums.
    """
    for other in site_entries(hass):
        if other is not keep and members(other.options[CONF_CLUSTER]) & members(answer):
            hass.async_create_task(
                hass.config_entries.async_remove(other.entry_id),
                "sungrow_modbus site replaced",
            )


@callback
def _async_mark_asked(hass: HomeAssistant, asked: Iterable[str]) -> None:
    """Have the inverters set up remember that the question was answered."""
    serials = sorted(asked)
    for serial, entry in hybrid_entries(hass).items():
        if serial in serials and entry.options.get(CONF_CLUSTER_ASKED) != serials:
            hass.config_entries.async_update_entry(
                entry, options={**entry.options, CONF_CLUSTER_ASKED: serials}
            )


@callback
def others(hass: HomeAssistant, site: ConfigEntry) -> list[dict[str, Any]]:
    """Return a Site's inverters that are neither master nor slave.

    Without one whose sensor is a member's own, which is in the sums already:
    naming the slave there is how an owner corrected the master's load before
    there was a Site.
    """
    entries = hybrid_entries(hass)
    counted = members(site.options[CONF_CLUSTER])
    own = {entry.entry_id for serial, entry in entries.items() if serial in counted}
    registry = er.async_get(hass)
    return [
        one
        for one in site.options.get(CONF_OTHERS, [])
        if (entity := registry.async_get(one[OTHER_POWER])) is None
        or entity.config_entry_id not in own
    ]


def _name_of(hass: HomeAssistant, entity_id: str) -> str:
    """Return what to call the inverter a sensor belongs to, until it is named."""
    if (entity := er.async_get(hass).async_get(entity_id)) is not None:
        device = entity.device_id and dr.async_get(hass).async_get(entity.device_id)
        if device and (name := device.name_by_user or device.name):
            return name
        if name := entity.name or entity.original_name:
            return name
    return split_entity_id(entity_id)[1].replace("_", " ")


@callback
def async_adopt_external(hass: HomeAssistant, site: ConfigEntry) -> None:
    """Move what a member's options say of another inverter onto its Site.

    The house has one answer to that, and the member's own page no longer
    shows it. Called whenever an entry changes, so it does not matter whether
    the Site or the member's options are written first.
    """
    entries = hybrid_entries(hass)
    told = list(site.options.get(CONF_OTHERS, []))
    cleared: list[tuple[ConfigEntry, dict[str, Any]]] = []
    answer = site.options[CONF_CLUSTER]
    for serial in (answer[CLUSTER_MASTER], *answer[CLUSTER_SLAVES]):
        if (entry := entries.get(serial)) is None:
            continue
        rest = dict(entry.options)
        sources = rest.pop(CONF_EXTERNAL_SOURCES, None)
        placement = rest.pop(CONF_EXTERNAL_PLACEMENT, None)
        if sources is None and placement is None:
            continue
        cleared.append((entry, rest))
        known = {one[OTHER_POWER] for one in told}
        told += [
            {
                OTHER_NAME: _name_of(hass, source),
                OTHER_POWER: source,
                OTHER_OWN_METER: placement == PLACEMENT_SEPARATE,
            }
            for source in sources or ()
            if source not in known
        ]
    if told != site.options.get(CONF_OTHERS, []):
        hass.config_entries.async_update_entry(
            site, options={**site.options, CONF_OTHERS: told}
        )
    for entry, rest in cleared:
        hass.config_entries.async_update_entry(entry, options=rest)


@callback
def async_site_removed(hass: HomeAssistant, site: ConfigEntry) -> None:
    """Take a deleted Site for the answer that its inverters stand alone.

    What it knew of other inverters goes back to the master, whose own
    sensors need it again. An inverter has one placement for all of them, so
    where they differ only those behind its meter go: they are the ones that
    make its load read low.
    """
    ir.async_delete_issue(hass, DOMAIN, missing_issue_id(site))
    master = hybrid_entries(hass).get(site.options[CONF_CLUSTER][CLUSTER_MASTER])
    if master is not None and (told := site.options.get(CONF_OTHERS)):
        behind = [one for one in told if not one.get(OTHER_OWN_METER)]
        given = behind or told
        hass.config_entries.async_update_entry(
            master,
            options={
                **master.options,
                CONF_EXTERNAL_SOURCES: [one[OTHER_POWER] for one in given],
                CONF_EXTERNAL_PLACEMENT: (
                    PLACEMENT_BEHIND_METER if behind else PLACEMENT_SEPARATE
                ),
            },
        )
    _async_mark_asked(hass, site.options[CONF_CLUSTER][CLUSTER_ASKED])


@callback
def async_inverter_removed(hass: HomeAssistant, serial: str) -> None:
    """Follow the removal of an inverter's entry.

    Its Site stays, says that it is missing and counts it again once it is
    set up again, so that replacing an entry costs no sensor its history. A
    Site left with no inverter at all goes. An inverter that stood alone is
    asked about again.
    """
    remaining = {one: e for one, e in hybrid_entries(hass).items() if one != serial}
    for site in site_entries(hass):
        if not members(site.options[CONF_CLUSTER]) & set(remaining):
            hass.async_create_task(
                hass.config_entries.async_remove(site.entry_id),
                "sungrow_modbus site without inverters",
            )
    for entry in remaining.values():
        asked = entry.options.get(CONF_CLUSTER_ASKED, [])
        if serial in asked:
            hass.config_entries.async_update_entry(
                entry,
                options={
                    **entry.options,
                    CONF_CLUSTER_ASKED: [one for one in asked if one != serial],
                },
            )


def missing_issue_id(site: ConfigEntry) -> str:
    """Return the id of the repair naming a Site's missing inverters."""
    return f"site_inverter_missing_{site.entry_id}"


@callback
def async_check_members(hass: HomeAssistant, site: ConfigEntry) -> None:
    """Say which of a Site's inverters are not set up, or take that back.

    Not one that is offline: its own entry says so, and it comes back by
    itself.
    """
    answer = site.options[CONF_CLUSTER]
    entries = hybrid_entries(hass)
    missing = [
        f"{role.capitalize()} {serial}"
        for role, serial in (
            (ROLE_MASTER, answer[CLUSTER_MASTER]),
            *((ROLE_SLAVE, slave) for slave in answer[CLUSTER_SLAVES]),
        )
        if serial not in entries
    ]
    if not missing:
        ir.async_delete_issue(hass, DOMAIN, missing_issue_id(site))
        return
    ir.async_create_issue(
        hass,
        DOMAIN,
        missing_issue_id(site),
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="site_inverter_missing",
        translation_placeholders={
            "title": site.title,
            "missing": ", ".join(missing),
        },
    )
