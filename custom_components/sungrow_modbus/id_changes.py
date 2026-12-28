"""Tell the owner when this entry's entity ids changed, and keep the list.

Home Assistant's recorder follows a renamed entity; nothing outside it does.
InfluxDB, and with it Grafana, Prometheus, MQTT statestream and Node-RED, keep
writing under the id they knew and start a new series under the new one. The
integration cannot reach those stores, so it does the two things it can: it
says so, in a repair naming the entities, and it keeps the list of old and new
ids for the entry's diagnostics download, which
`scripts/helpers/influx_migration.py --pairs` reads.

Ids change on three paths:

* the options flow's switch between the YAML package's ids and modern ones
  (`migration.async_switch_entity_ids`), recorded as it is carried out;
* setup **moving** the YAML package's entities to device-scoped ids: each is
  claimed on its old id before the platforms, which continues its history, and
  renamed once they are up (`async_finish_move`);
* setup **starting fresh** beside YAML ids that still have recorded history:
  the new entities do not continue those series. Looked for once per entry,
  after its platforms are up, so each pair is the id the entity really got.

A later rename by the owner is followed (`_follow_renames`), so the list
always ends at the ids the entities have now.

A renamed entity name in a release changes no existing id -- an entity keeps
the id it was created with -- so that is the changelog's to announce, not
this module's.
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.repairs import RepairsFlow, RepairsFlowResult
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOCS_URL, DOMAIN, INFLUX_SKILL_URL, MIGRATION_SKILL_URL
from .migration import (
    IdSwitch,
    RecorderSilentError,
    async_legacy_ids_with_history,
    async_plan_id_switch,
    async_switch_entity_ids,
    keys_for,
)

_LOGGER = logging.getLogger(__name__)

ISSUE_PREFIX = "ids_changed"
STORAGE_VERSION = 1

#: What each path says it did, the `why` of a recorded change.
WHY_TO_LEGACY = "switched_to_legacy"
WHY_TO_MODERN = "switched_to_modern"
WHY_FRESH = "fresh_beside_yaml"
WHY_MOVED = "moved_from_yaml"
#: Not a change of ours: older years the package left (`split_history`).
WHY_SPLIT = "split_by_yaml"

#: Pairs shown in the repair itself; the rest are in the download.
SHOWN = 10

#: Where a user moving an external store is sent from the repair.
GUIDE_URL = f"{DOCS_URL}influx_migration_llm_guide.md"
IDS_URL = f"{DOCS_URL}entity_ids.md"


def issue_id(entry: ConfigEntry) -> str:
    """Return the id of this entry's repair."""
    return f"{ISSUE_PREFIX}_{entry.entry_id}"


def _store(hass: HomeAssistant, entry: ConfigEntry) -> Store[dict[str, Any]]:
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.id_changes.{entry.entry_id}")


async def async_load(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    """Return the entry's record: every change, and whether it was seen."""
    data = await _async_stored(hass, entry)
    _follow_renames(hass, entry, data["changes"])
    return data


async def _async_stored(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    """Return the record as it is on disk."""
    return await _store(hass, entry).async_load() or {
        "changes": [],
        "acknowledged": True,
        "fresh_checked": False,
    }


@callback
def _follow_renames(
    hass: HomeAssistant, entry: ConfigEntry, changes: list[dict[str, str]]
) -> None:
    """Bring each entity's last change up to the id the entity has now.

    An owner can rename an entity afterwards, and Home Assistant's screen for
    a new device's name and area renames them all; the list would then lead a
    copy of an outside store into ids nothing writes to. The entity is
    remembered by its key, which a rename leaves alone.
    """
    registry = er.async_get(hass)
    prefix = f"{entry.unique_id}_"
    followed: set[tuple[str, str, bool]] = set()
    for change in reversed(changes):
        if not (new := change["new"]):
            continue
        if "key" not in change:
            held = registry.async_get(new)
            if (
                held is None
                or held.config_entry_id != entry.entry_id
                or not held.unique_id.startswith(prefix)
            ):
                continue
            change["key"] = held.unique_id.removeprefix(prefix)
        platform = new.partition(".")[0]
        # A split series leads to the entity beside its own change, not after it.
        entity = (platform, change["key"], change["why"] == WHY_SPLIT)
        if entity in followed:
            continue
        followed.add(entity)
        change["new"] = (
            registry.async_get_entity_id(platform, DOMAIN, prefix + change["key"])
            or new
        )


async def async_record(
    hass: HomeAssistant, entry: ConfigEntry, pairs: dict[str, str], why: str
) -> None:
    """Add `{old id: new id}` to the record and raise the repair.

    A new id of "" is an entity removed on the way, whose history stays under
    the old id. Nothing is recorded, and nothing raised, where nothing moved.
    """
    if not pairs:
        return
    # Renames are followed only once these are in: they have been carried out
    # already, and would read as the owner's renames of the changes before.
    data = await _async_stored(hass, entry)
    at = dt_util.utcnow().isoformat()
    data["changes"].extend(
        {"old": old, "new": new, "why": why, "at": at}
        for old, new in sorted(pairs.items())
    )
    _follow_renames(hass, entry, data["changes"])
    if why != WHY_SPLIT:
        # The split series have a repair of their own, which names them.
        data["acknowledged"] = False
    await _store(hass, entry).async_save(data)
    async_raise(hass, entry, data)


async def async_record_switch(
    hass: HomeAssistant, entry: ConfigEntry, plan: IdSwitch
) -> None:
    """Record what a switch between legacy and modern ids just did."""
    pairs = {**plan.renames, **plan.joins, **dict.fromkeys(plan.dropped, "")}
    await async_record(
        hass, entry, pairs, WHY_TO_LEGACY if plan.to_legacy else WHY_TO_MODERN
    )


def describe(changes: list[dict[str, str]]) -> str:
    """Return the changes as lines, old id to new, at most `SHOWN` of them."""
    lines = [
        f"- `{change['old']}` → `{change['new']}`"
        if change["new"]
        else f"- `{change['old']}` (removed)"
        for change in changes[:SHOWN]
    ]
    if len(changes) > SHOWN:
        lines.append(f"- … {len(changes) - SHOWN} more")
    return "\n".join(lines)


def _placeholders(entry: ConfigEntry, data: dict[str, Any]) -> dict[str, str]:
    """Fill the repair's title and its confirm step alike."""
    return {
        "name": entry.title,
        "count": str(len(data["changes"])),
        "ids": describe(data["changes"]),
        "guide": GUIDE_URL,
        "table": IDS_URL,
        "influx_skill": INFLUX_SKILL_URL,
        "migration_skill": MIGRATION_SKILL_URL,
    }


async def async_note_moving(
    hass: HomeAssistant, entry: ConfigEntry, claimed: list[str]
) -> None:
    """Remember the YAML ids just claimed, until they have been moved.

    On disk before the platforms start, so a setup that stops in between is
    finished by the next one, and only these move: an entity its owner later
    renamed to an old id stays there.
    """
    if not claimed:
        return
    data = await async_load(hass, entry)
    data["moving"] = sorted({*data.get("moving", ()), *claimed})
    await _store(hass, entry).async_save(data)


async def async_finish_move(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Rename what was claimed to device-scoped ids, its history with it."""
    moving = (await async_load(hass, entry)).get("moving")
    if not moving:
        return
    try:
        plan = await async_plan_id_switch(hass, entry, to_legacy=False, only=moving)
    except RecorderSilentError as err:
        # Kept as moving: the next setup finishes it. Renamed without the
        # answer, an id the recorder holds would keep its rows apart.
        _LOGGER.warning(
            "%s: its entities stay on the YAML package's ids for now, because %s",
            entry.title,
            err,
        )
        return
    async_switch_entity_ids(hass, entry, plan)
    await async_record(hass, entry, plan.renames, WHY_MOVED)
    # What its platform has not added yet has no name to make an id from.
    registry = er.async_get(hass)
    data = await async_load(hass, entry)
    data["moving"] = [
        entity_id
        for entity_id in moving
        if (held := registry.async_get(entity_id)) is not None
        and held.config_entry_id == entry.entry_id
        and held.object_id_base is None
    ]
    await _store(hass, entry).async_save(data)


def async_raise(hass: HomeAssistant, entry: ConfigEntry, data: dict[str, Any]) -> None:
    """Raise the repair while the record holds changes nobody acknowledged."""
    if data.get("acknowledged", True) or not data.get("changes"):
        ir.async_delete_issue(hass, DOMAIN, issue_id(entry))
        return
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id(entry),
        is_fixable=True,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_PREFIX,
        translation_placeholders=_placeholders(entry, data),
        data={"entry_id": entry.entry_id},
    )


async def async_check(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """At setup: raise the repair again for changes not yet acknowledged."""
    data = await async_load(hass, entry)
    if data["changes"]:
        # With what a list from before the keys lacked, while its ids still
        # name the entities.
        await _store(hass, entry).async_save(data)
    async_raise(hass, entry, data)


async def async_check_fresh(
    hass: HomeAssistant, entry: ConfigEntry, serial: str, slot: str | None
) -> None:
    """Once per entry: record YAML ids with history that a fresh setup left behind.

    `slot` is the YAML package's slot for this inverter; None where it could
    not be determined, and then no YAML id can be tied to this inverter, so
    nothing is recorded.
    """
    data = await async_load(hass, entry)
    if data.get("fresh_checked"):
        return
    pairs: dict[str, str] = {}
    if slot is not None:
        with_history = await async_legacy_ids_with_history(hass, slot)
        if with_history is None:
            # No answer from the recorder: the next setup asks again.
            return
        registry = er.async_get(hass)
        for (platform, key), old in keys_for(with_history, slot).items():
            new = registry.async_get_entity_id(platform, DOMAIN, f"{serial}_{key}")
            if new is not None and new != old:
                pairs[old] = new
    data["fresh_checked"] = True
    await _store(hass, entry).async_save(data)
    await async_record(hass, entry, pairs, WHY_FRESH)


async def async_remove(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Forget the record with the entry."""
    await _store(hass, entry).async_remove()


class IdChangesRepairFlow(RepairsFlow):
    """Name the changed ids again, and take the repair down when confirmed."""

    def __init__(self, entry: ConfigEntry) -> None:
        """Hold the entry whose ids changed."""
        self.entry = entry

    async def async_step_init(
        self, user_input: dict[str, str] | None = None
    ) -> RepairsFlowResult:
        """Show the changes."""
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, str] | None = None
    ) -> RepairsFlowResult:
        """Mark the changes seen; the list stays in the diagnostics download."""
        data = await async_load(self.hass, self.entry)
        if user_input is None:
            return self.async_show_form(
                step_id="confirm",
                description_placeholders=_placeholders(self.entry, data),
            )
        data["acknowledged"] = True
        await _store(self.hass, self.entry).async_save(data)
        ir.async_delete_issue(self.hass, DOMAIN, issue_id(self.entry))
        return self.async_create_entry(data={})
