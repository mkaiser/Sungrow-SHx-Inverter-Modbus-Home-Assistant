"""Which inverters a Site adds up, as the owner said.

A Site is one grid meter and every generator behind it. The inverter the
meter is wired to comes first; beside it are its slaves on Sungrow's cluster
cable, hybrids that work on their own behind the same meter (`independent`,
such as a retrofitted one), and inverters another integration reads
(`others`).

Each inverter is a config entry of its own, and no register names the
cluster it is in: 33500 says that it is in one, and a device address other
than 1 that it is a slave, which a WiNet-S hides. So the owner is asked, in
setup and in the options, with what was measured as the suggestion.

The **Site** is a config entry too, beside its inverters' entries: it holds
the answer, and `site.py` adds the members up on it. The answer is one record
in its options, `independent` only where there is one:

    {"master": serial, "slaves": [serials], "independent": [serials],
     "asked": [serials]}

Beside it, `other_inverters` has the inverters that make power in this house
and are read by no entry of this integration's hybrids (`others`), and
`meter_channel_2` what the meter's second clamp is on.

**On a Site is not in a cluster.** Only `cluster_members` follow one another's
commands; `members` are everyone the Site reads.

By serial, because an inverter named in the question need not be set up yet.
`asked` is every inverter the question listed, so that setting the next one
up finds the answer (`known_answer`) instead of asking again. An inverter
named in no role stands alone, and where that was the whole answer there is no
Site: the inverters remember having been asked
(`CONF_CLUSTER_ASKED`).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from homeassistant.config_entries import SOURCE_IGNORE, SOURCE_IMPORT, ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant, callback, split_entity_id
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)

from .const import (
    CHANNEL_2_GENERATOR,
    CHANNEL_2_MEMBER,
    CLUSTER_ASKED,
    CLUSTER_INDEPENDENT,
    CLUSTER_MASTER,
    CLUSTER_SLAVES,
    CONF_CLUSTER,
    CONF_CLUSTER_ASKED,
    CONF_EXTERNAL_SOURCES,
    CONF_KIND,
    CONF_METER_CHANNEL_2,
    CONF_OTHERS,
    CONF_UNIT_ID,
    DEFAULT_UNIT_ID,
    DOMAIN,
    KIND_SITE,
    OTHER_DAILY_ENERGY,
    OTHER_NAME,
    OTHER_POWER,
    ROLE_MASTER,
    ROLE_SLAVE,
)

type Record = dict[str, Any]

#: The field, and the sensor, of what the meter's second clamp measures.
CHANNEL_2_POWER = "meter_channel_2_total_active_power"

#: An inverter's corrected sensors, and the Site's that say the same.
CORRECTED: dict[str, str] = {
    "corrected_load_power": "site_load_power",
    "total_site_pv_power": "site_pv_power",
}


def site_identifier(site: ConfigEntry) -> tuple[str, str]:
    """Return what identifies a Site's device.

    By its entry and not by the master's serial: the owner may name another
    master, and the device, its sensors and their history stay.
    """
    return (DOMAIN, site.entry_id)


def record(
    master: str | None,
    slaves: Iterable[str],
    asked: Iterable[str],
    independent: Iterable[str] = (),
) -> Record:
    """Return the owner's answer, as a Site stores it."""
    alone = sorted(independent)
    return {
        CLUSTER_MASTER: master,
        CLUSTER_SLAVES: sorted(slaves),
        **({CLUSTER_INDEPENDENT: alone} if alone else {}),
        CLUSTER_ASKED: sorted(asked),
    }


def ordered_members(answer: Mapping[str, Any] | None) -> tuple[str, ...]:
    """Return the serials a Site reads: the meter's inverter, slaves, the rest."""
    if not answer or not answer.get(CLUSTER_MASTER):
        return ()
    return (
        answer[CLUSTER_MASTER],
        *answer[CLUSTER_SLAVES],
        *answer.get(CLUSTER_INDEPENDENT, ()),
    )


def members(answer: Mapping[str, Any] | None) -> frozenset[str]:
    """Return the serials a record's Site reads, empty where it has none."""
    return frozenset(ordered_members(answer))


def cluster_members(answer: Mapping[str, Any]) -> frozenset[str]:
    """Return the master and its slaves, empty where the record has no slave.

    The ones that follow one another's commands. An independent inverter does
    not, and a master with no slave named says nothing about a cluster.
    """
    if not answer[CLUSTER_SLAVES]:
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


def problem(
    master: str | None,
    slaves: Iterable[str],
    independent: Iterable[str] = (),
    *,
    elsewhere: bool = False,
) -> str | None:
    """Return the error key of an answer that describes no Site, or None.

    `elsewhere` where another generator is named too, one the Site does not
    read itself: the meter's inverter is then enough.
    """
    following, alone = set(slaves), set(independent)
    if (following or alone) and not master:
        return "cluster_no_master"
    if master and not (following or alone or elsewhere):
        return "cluster_no_slave"
    if master in following | alone or following & alone:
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


#: What a cluster member's battery power is read as, beside a capability test.
BATTERY_POWER = "battery_power"


def members_battery(
    hass: HomeAssistant, serial: str | None
) -> Callable[[], dict[str, float | None]] | None:
    """Return a reader of the other cluster members' battery power, or None.

    For a capability test on `serial`, which records the readings beside its
    battery checks and judges nothing by them (T-389 (Shared battery in
    cluster)): two MG6RLs on one battery move it through the slave when the
    master is commanded (#786). None unless a Site names `serial` in a
    cluster with a slave. The members by role, never by serial, since the
    readings go into a document; each as its own entry last polled it, so
    the run reads nothing more, and None where that entry is not loaded.
    """
    site = site_of(hass, serial) if serial else None
    if site is None:
        return None
    answer = site.options[CONF_CLUSTER]
    if serial not in cluster_members(answer):
        return None
    roles = {
        answer[CLUSTER_MASTER]: ROLE_MASTER,
        **{
            slave: f"{ROLE_SLAVE} {number}"
            for number, slave in enumerate(answer[CLUSTER_SLAVES], start=1)
        },
    }
    del roles[serial]

    def read() -> dict[str, float | None]:
        entries = hybrid_entries(hass)
        readings: dict[str, float | None] = {}
        for other, role in roles.items():
            runtime = getattr(entries.get(other), "runtime_data", None)
            value = None
            if runtime is not None:
                try:
                    value = runtime.inverter_coordinator.device.field(BATTERY_POWER)
                except AttributeError:
                    value = None
            readings[role] = None if value is None else float(value)
        return readings

    return read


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
                "independent": [
                    one
                    for alone in answer.get(CLUSTER_INDEPENDENT, ())
                    if (one := device_of(alone))
                ],
                "site": device.id if device else None,
                # A generator on the meter's second clamp, read from the
                # master's own sensor, which is negative while it produces.
                "channel_2": (
                    entities.async_get_entity_id(
                        Platform.SENSOR,
                        DOMAIN,
                        f"{answer[CLUSTER_MASTER]}_{CHANNEL_2_POWER}",
                    )
                    if site.options.get(CONF_METER_CHANNEL_2) == CHANNEL_2_GENERATOR
                    else None
                ),
                "others": [
                    {
                        "name": one[OTHER_NAME],
                        "power": one[OTHER_POWER],
                        "daily_energy": one.get(OTHER_DAILY_ENERGY),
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

    An inverter is behind one grid meter, and one counted on two Sites would be
    in both sums.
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
    """Return a Site's inverters that it does not read itself.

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
    channel_2 = site.options.get(CONF_METER_CHANNEL_2)
    for serial in ordered_members(answer):
        if (entry := entries.get(serial)) is None:
            continue
        rest = dict(entry.options)
        sources = rest.pop(CONF_EXTERNAL_SOURCES, None)
        clamp = rest.pop(CONF_METER_CHANNEL_2, None)
        if sources is None and clamp is None:
            continue
        cleared.append((entry, rest))
        if clamp is not None and serial == answer[CLUSTER_MASTER]:
            # Said before the Site could read the second inverter itself. With
            # one on its own here, the clamp is taken to be on that one: added
            # twice it would be wrong, and the Site's page asks again.
            channel_2 = (
                CHANNEL_2_MEMBER
                if clamp == CHANNEL_2_GENERATOR and answer.get(CLUSTER_INDEPENDENT)
                else clamp
            )
        known = {one[OTHER_POWER] for one in told}
        told += [
            {
                OTHER_NAME: _name_of(hass, source),
                OTHER_POWER: source,
            }
            for source in sources or ()
            if source not in known
        ]
    options = dict(site.options)
    if told != site.options.get(CONF_OTHERS, []):
        options[CONF_OTHERS] = told
    if channel_2 is not None:
        options[CONF_METER_CHANNEL_2] = channel_2
    if options != dict(site.options):
        hass.config_entries.async_update_entry(site, options=options)
    for entry, rest in cleared:
        hass.config_entries.async_update_entry(entry, options=rest)


@callback
def _corrected_rows(
    hass: HomeAssistant, site: ConfigEntry, *, back: bool
) -> list[tuple[str, str]]:
    """Return the rows to hand over: an entity id, and its unique id after it.

    From the inverter to its Site, or `back`. None where the other side has
    the sensor already: two rows cannot say the same, and the one there is in
    use. None with slaves: the inverter's corrected load left those out, so it
    is not what the Site's says.
    """
    answer = site.options[CONF_CLUSTER]
    if answer[CLUSTER_SLAVES]:
        return []
    registry = er.async_get(hass)
    found = []
    for corrected, summed in CORRECTED.items():
        ids = (f"{answer[CLUSTER_MASTER]}_{corrected}", f"{site.entry_id}_{summed}")
        old, new = reversed(ids) if back else ids
        entity_id = registry.async_get_entity_id(Platform.SENSOR, DOMAIN, old)
        taken = registry.async_get_entity_id(Platform.SENSOR, DOMAIN, new)
        if entity_id is not None and taken is None:
            found.append((entity_id, new))
    return found


@callback
def _async_hand_over(
    hass: HomeAssistant, rows: list[tuple[str, str]], entry: ConfigEntry
) -> None:
    """Give registry rows to another entry, and their history with them.

    History and statistics follow the entity id, which stays. The device is
    set when the entry that has the row now adds its sensor.
    """
    registry = er.async_get(hass)
    for entity_id, unique_id in rows:
        registry.async_update_entity(
            entity_id,
            config_entry_id=entry.entry_id,
            device_id=None,
            new_unique_id=unique_id,
        )


async def async_take_over_corrected(hass: HomeAssistant, site: ConfigEntry) -> None:
    """Make an inverter's two corrected sensors the Site's own.

    Before the Site adds its sensors, and before `async_adopt_external` takes
    the options they are built on: the inverter would then delete their rows.
    The inverter is unloaded for it, because an entity that is still there
    holds its id against the Site's.
    """
    if not _corrected_rows(hass, site, back=False):
        return
    inverter = hybrid_entries(hass).get(site.options[CONF_CLUSTER][CLUSTER_MASTER])
    if inverter is not None and inverter.state.recoverable:
        await hass.config_entries.async_unload(inverter.entry_id)
    # Looked up again: the unload was waited for.
    _async_hand_over(hass, _corrected_rows(hass, site, back=False), site)
    async_adopt_external(hass, site)
    if inverter is not None:
        hass.config_entries.async_schedule_reload(inverter.entry_id)


@callback
def async_site_removed(hass: HomeAssistant, site: ConfigEntry) -> None:
    """Take a deleted Site for the answer that its inverters stand alone.

    What it knew of other inverters goes back to the master, whose own
    sensors need it again, and those take their history back.
    """
    ir.async_delete_issue(hass, DOMAIN, missing_issue_id(site))
    master = hybrid_entries(hass).get(site.options[CONF_CLUSTER][CLUSTER_MASTER])
    given: dict[str, Any] = {}
    if told := site.options.get(CONF_OTHERS):
        given[CONF_EXTERNAL_SOURCES] = [one[OTHER_POWER] for one in told]
    if clamp := site.options.get(CONF_METER_CHANNEL_2):
        given[CONF_METER_CHANNEL_2] = (
            CHANNEL_2_GENERATOR if clamp == CHANNEL_2_MEMBER else clamp
        )
    if master is not None and given:
        if told or given.get(CONF_METER_CHANNEL_2) == CHANNEL_2_GENERATOR:
            _async_hand_over(hass, _corrected_rows(hass, site, back=True), master)
        hass.config_entries.async_update_entry(
            master, options={**master.options, **given}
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
    slaves = answer[CLUSTER_SLAVES]
    roles = {answer[CLUSTER_MASTER]: ROLE_MASTER} if slaves else {}
    roles |= dict.fromkeys(slaves, ROLE_SLAVE)
    missing = [
        f"{roles.get(serial, 'inverter').capitalize()} {serial}"
        for serial in ordered_members(answer)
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
