"""Offering to repair the Energy dashboard's sums after a long migration gap.

An adopted counter continues its history on the YAML package's id, but its
long-term statistics' running sum is continued from the *short-term*
statistics, which the recorder keeps for ten days by default. After a longer
gap between the YAML package's last statistics and the integration's first
start there is nothing to continue from, so the sum starts again at 0 and the
Energy dashboard shows that hour as minus everything the series had built up
(`.wiki/wiki/sources/gerd-ha-migration-2026-11-21-summary.md`). Home
Assistant's own statistics validation does not see it.

This finds that hour per counter and raises one Repairs issue per entry naming
each affected sensor and the size of its jump. What it looks for is the
consequence rather than the gap: the first hour after the counter was adopted
holds a sum that fell, by more than the sum it now holds, below the last one
before it. How long a gap it takes depends on the recorder's
`purge_keep_days`, so testing the gap's length would only guess at the cause.

**It writes nothing by itself.** The only write is the fix flow's confirm,
which shifts each affected series from its first new hour by the jump, through
the recorder's `adjust_sum_statistics` -- the repair the migration guide gives
by hand. The confirm looks again before it writes, so a series already
repaired by hand is not shifted a second time, and once every series is
continuous the next look finds nothing and the issue goes.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from typing import Any

from sqlalchemy.exc import SQLAlchemyError

from homeassistant.components.recorder import DOMAIN as RECORDER_DOMAIN
from homeassistant.components.repairs import RepairsFlow, RepairsFlowResult
from homeassistant.components.sensor import SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.event import async_track_utc_time_change
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .migration import DESCRIPTIONS

_LOGGER = logging.getLogger(__name__)

ISSUE_PREFIX = "energy_sum_restart"

#: How long after an entity's registry entry was created its first compiled
#: hour is looked for. The first start compiles its first hour within the
#: hour; a week leaves room for an installation that was set up and then
#: stopped, without reading a counter's whole history on every start.
WINDOW = timedelta(days=7)

#: When, past each hour, to look again while a counter has no compiled hour
#: yet: the recorder compiles the past hour a few seconds after it ends.
RECHECK_MINUTE = 12

#: The counters whose sum a restart breaks: every sensor that can be adopted
#: from the YAML package and keeps a running sum. The lifetime totals are
#: `total`, as the YAML package had them; the daily and history counters
#: `total_increasing`.
COUNTER_KEYS: frozenset[str] = frozenset(
    description.key
    for platform, description in DESCRIPTIONS
    if platform == Platform.SENSOR.value
    and description.legacy_unique_id
    and getattr(description, "state_class", None)
    in (SensorStateClass.TOTAL, SensorStateClass.TOTAL_INCREASING)
)


@dataclass(frozen=True, slots=True)
class Jump:
    """One counter's restarted sum: where it fell, and by how much."""

    statistic_id: str
    start: datetime
    size: float
    unit: str | None


def _restarted(total: float, change: float) -> bool:
    """Whether a first new hour's sum started again from 0.

    Its sum fell, and by more than the sum it now holds: a restarted sum is
    only that hour's growth, far below what the series had built up. A `total`
    counter may fall a little in an ordinary hour; that is no restart.
    """
    return change < 0 and total < -change


def issue_id(entry: ConfigEntry) -> str:
    """Return the issue id for one entry's restarted sums."""
    return f"{ISSUE_PREFIX}_{entry.entry_id}"


@callback
def _counters(
    hass: HomeAssistant, entry: ConfigEntry, serial: str
) -> dict[str, datetime]:
    """Return each counter's entity id, with the hour its registry entry began.

    The registry entry is created when the id is claimed, at the first start
    after the migration, so its hour is where the new series begins.
    """
    registry = er.async_get(hass)
    found: dict[str, datetime] = {}
    for key in COUNTER_KEYS:
        entity_id = registry.async_get_entity_id(
            Platform.SENSOR, DOMAIN, f"{serial}_{key}"
        )
        if entity_id is None:
            continue
        entity = registry.async_get(entity_id)
        if entity is None or entity.config_entry_id != entry.entry_id:
            continue
        found[entity_id] = entity.created_at.replace(minute=0, second=0, microsecond=0)
    return found


async def async_find_jumps(
    hass: HomeAssistant, entry: ConfigEntry, serial: str
) -> tuple[list[Jump], bool]:
    """Return each counter whose sum restarted, and whether any is still to come.

    The second value is true while a counter has no compiled hour inside its
    window yet, which is the case for the whole of the first start's first
    hour. Read through the recorder's executor, never on the event loop.
    """
    if RECORDER_DOMAIN not in hass.config.components:
        return [], False
    counters = _counters(hass, entry, serial)
    if not counters:
        return [], False

    from homeassistant.components.recorder import get_instance
    from homeassistant.components.recorder.statistics import (
        get_metadata,
        statistics_during_period,
    )

    now = dt_util.utcnow()

    def _query() -> tuple[list[Jump], bool]:
        metadata = get_metadata(hass, statistic_ids=set(counters))
        jumps: list[Jump] = []
        pending = False
        # Group counters by (began, unit_class, unit) so adopted entities from
        # the same migration share a single statistics query instead of issuing
        # one query per counter.
        groups: dict[tuple[datetime, str | None, str | None], list[str]] = {}
        for statistic_id, began in sorted(counters.items()):
            if statistic_id not in metadata:
                pending = pending or began + WINDOW > now
                continue
            meta = metadata[statistic_id][1]
            unit = meta["unit_of_measurement"]
            unit_class = meta.get("unit_class")
            groups.setdefault((began, unit_class, unit), []).append(statistic_id)

        rows_by_id: dict[str, list[Any]] = {}
        for (began, unit_class, unit), statistic_ids in groups.items():
            # Each row's change is its sum less the last sum before it,
            # however far back that is: the hour the Energy dashboard draws.
            period_rows = statistics_during_period(
                hass,
                began,
                began + WINDOW,
                set(statistic_ids),
                "hour",
                {unit_class: unit} if unit_class and unit else None,
                {"sum", "change"},
            )
            for statistic_id in statistic_ids:
                rows_by_id[statistic_id] = period_rows.get(statistic_id, [])

        for statistic_id, began in sorted(counters.items()):
            if statistic_id not in rows_by_id:
                continue
            rows = rows_by_id[statistic_id]
            if not rows:
                pending = pending or began + WINDOW > now
                continue
            first = rows[0]
            change, total = first.get("change"), first.get("sum")
            if change is None or total is None or not _restarted(total, change):
                continue
            unit = metadata[statistic_id][1]["unit_of_measurement"]
            jumps.append(
                Jump(
                    statistic_id,
                    dt_util.utc_from_timestamp(first["start"]),
                    -change,
                    unit,
                )
            )
        return jumps, pending

    try:
        return await get_instance(hass).async_add_executor_job(_query)
    except (SQLAlchemyError, RuntimeError) as err:
        # An unanswered question raises no issue and fails no setup; the next
        # start asks again.
        _LOGGER.debug("Could not read the counters' statistics: %s", err)
        return [], False


def describe(jumps: list[Jump]) -> str:
    """List each jump, one line each, in the owner's time zone."""
    return "\n".join(
        f"- {jump.statistic_id}: {jump.size:,.1f} {jump.unit or ''}".rstrip()
        + f", {dt_util.as_local(jump.start):%Y-%m-%d %H:%M %Z}"
        for jump in jumps
    )


async def async_check(hass: HomeAssistant, entry: ConfigEntry, serial: str) -> bool:
    """Raise the issue where a sum restarted, take it down where none did.

    Returns whether a counter has no compiled hour yet. Never writes to the
    statistics.
    """
    jumps, pending = await async_find_jumps(hass, entry, serial)
    if jumps:
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id(entry),
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_PREFIX,
            translation_placeholders={"name": entry.title, "sensors": describe(jumps)},
            data={"entry_id": entry.entry_id, "serial": serial},
        )
    elif not pending:
        ir.async_delete_issue(hass, DOMAIN, issue_id(entry))
    return pending


@callback
def async_setup(hass: HomeAssistant, entry: ConfigEntry, serial: str) -> None:
    """Look once now, and past every hour while a counter's first hour is to come.

    In the background, so setup does not wait on the database.
    """
    unsub: Callable[[], None] | None = None

    async def _look(_now: Any = None) -> None:
        nonlocal unsub
        pending = await async_check(hass, entry, serial)
        if pending and unsub is None:
            unsub = async_track_utc_time_change(
                hass, _look, minute=RECHECK_MINUTE, second=0
            )
        elif not pending and unsub is not None:
            unsub()
            unsub = None

    @callback
    def _stop() -> None:
        if unsub is not None:
            unsub()

    entry.async_on_unload(_stop)
    entry.async_create_background_task(hass, _look(), f"{DOMAIN} energy sums")


class EnergySumRepairFlow(RepairsFlow):
    """Name the restarted sums, and shift them back on confirmation."""

    def __init__(self, entry: ConfigEntry, serial: str) -> None:
        """Hold the entry whose counters to repair."""
        self.entry = entry
        self.serial = serial

    async def async_step_init(
        self, user_input: dict[str, str] | None = None
    ) -> RepairsFlowResult:
        """Offer the repair."""
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, str] | None = None
    ) -> RepairsFlowResult:
        """Shift each restarted series by its jump, from its first new hour.

        Looked up again rather than taken from the issue, so a series repaired
        by hand in between is not shifted twice.
        """
        jumps, _pending = await async_find_jumps(self.hass, self.entry, self.serial)
        if user_input is None:
            return self.async_show_form(
                step_id="confirm",
                description_placeholders={"sensors": describe(jumps)},
            )
        from homeassistant.components.recorder import get_instance

        recorder = get_instance(self.hass)
        for jump in jumps:
            _LOGGER.info(
                "%s: shifting %s by %s %s from %s, where its sum restarted",
                self.entry.title,
                jump.statistic_id,
                jump.size,
                jump.unit,
                jump.start.isoformat(),
            )
            recorder.async_adjust_statistics(
                jump.statistic_id, jump.start, jump.size, jump.unit or ""
            )
        ir.async_delete_issue(self.hass, DOMAIN, issue_id(self.entry))
        return self.async_create_entry(data={})
