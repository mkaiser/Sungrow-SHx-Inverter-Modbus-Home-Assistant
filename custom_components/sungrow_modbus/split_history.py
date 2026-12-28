"""Offering to join the years the YAML package left under an older entity id.

The package gave some sensors a new unique id or platform at its own updates
and kept the name. Home Assistant then made a second entity, `sensor.x_2`, and
the years up to that update stayed under `sensor.x`. The integration takes over
the living one, `_2`, and its history with it, so the older years look lost.

Found by what is recorded, never by a list of sensors: an entity that was
adopted on an id with a number, whose plain id has long-term statistics that
end before the entity's own begin (`async_find`). Each pair goes into the list
of changed ids, so a copy of an outside store takes the older series along,
and one Repairs issue per entry names them.

**It writes nothing by itself.** The fix flow's confirm imports the older
hours in front of the living series. No hour of the living series is replaced
and the old series stays where it is. A counter's running sum has to be one
line through both, so the old part is counted again from its states and every
sum of the living series is shifted by one constant, which changes none of its
hours but the first, whose growth now counts from the old series' end. That
shift goes first: cut off between the two, the next look finds the pair again
and the second shift comes out as 0.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from sqlalchemy.exc import SQLAlchemyError

from homeassistant.components.recorder import DOMAIN as RECORDER_DOMAIN
from homeassistant.components.repairs import RepairsFlow, RepairsFlowResult
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_RESTORED, Platform, UnitOfEnergy
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import EnergyConverter

from .const import DOMAIN
from .id_changes import WHY_SPLIT, async_load as async_load_id_changes, async_record
from .migration import (
    DESCRIPTIONS,
    _numbered,
    all_legacy_ids,
    legacy_entity_ids,
    stored_legacy_slot,
)

if TYPE_CHECKING:
    from homeassistant.components.recorder.models import (
        StatisticData,
        StatisticMetaData,
    )
    from homeassistant.components.recorder.statistics import StatisticsRow

_LOGGER = logging.getLogger(__name__)

ISSUE_PREFIX = "split_history"

#: More than any house these inverters serve uses or makes in an hour. An
#: hour above it is a misread, and would stand out in the Energy dashboard for
#: good; per hour passed, because a lifetime counter catches up after a gap.
MOST_KWH_PER_HOUR = 100.0

#: How far a counter may fall and still be the same count: the package
#: computed some from counters read at different moments.
JITTER_KWH = 1.0


@dataclass(frozen=True, slots=True)
class Split:
    """One entity's older series, and the living one it belongs in front of."""

    key: str
    old: str
    new: str
    #: The old series' first and last hour, before the living one's first.
    first: datetime
    last: datetime
    #: The hour the living series begins.
    begins: datetime


@dataclass(frozen=True, slots=True)
class Point:
    """A counter's state at the end of one hour."""

    start: datetime
    state: float


class Counter:
    """Counts a counter's growth again from its states.

    The recorded sums are not used: the package's daily consumption had one
    that grew many times faster than the consumption.
    """

    def __init__(self, *, daily: bool, scale: float) -> None:
        """Count a counter that starts again each day, or a lifetime one."""
        self._daily = daily
        self._most = MOST_KWH_PER_HOUR * scale
        self._jitter = JITTER_KWH * scale
        self._last: Point | None = None
        self._odd: Point | None = None
        self.sum = 0.0

    def _growth(self, since: Point, point: Point) -> float | None:
        """Return what was counted between two hours, None where it cannot be."""
        growth = point.state - since.state
        if growth < -self._jitter:
            if not self._daily or (
                dt_util.as_local(point.start).date()
                == dt_util.as_local(since.start).date()
            ):
                return None
            growth = point.state
        hours = (point.start - since.start).total_seconds() / 3600
        return growth if growth <= self._most * hours else None

    def add(self, point: Point) -> bool:
        """Count one hour; False where its state is a misread, to be left out.

        A state nothing leads to is left out, and so its return. Where the
        next hour carries on from it, it was a new count after all: a replaced
        inverter's, or a day's that began with the hour.
        """
        if self._last is None:
            self._last = point
            return True
        growth = self._growth(self._last, point)
        if growth is None and self._odd is not None:
            growth = self._growth(self._odd, point)
        if growth is None:
            self._odd = point
            return False
        self._last, self._odd = point, None
        self.sum += growth
        return True


@callback
def _async_candidates(
    hass: HomeAssistant, entry: ConfigEntry, changes: Collection[dict[str, str]]
) -> list[tuple[str, str, str]]:
    """Return `(key, plain id, id now)` where the entity was adopted numbered."""
    if (suffix := stored_legacy_slot(entry)) is None:
        return []
    registry = er.async_get(hass)
    taken = legacy_entity_ids(suffix)
    found = []
    for platform, description in DESCRIPTIONS:
        if platform != Platform.SENSOR.value or not (
            plain_ids := all_legacy_ids(platform, description, suffix)
        ):
            continue
        now = registry.async_get_entity_id(
            platform, DOMAIN, f"{entry.unique_id}_{description.key}"
        )
        if now is None or (held := registry.async_get(now)) is None:
            continue
        been = {now, f"{platform}.{held.suggested_object_id}"} | {
            change["old"]
            for change in changes
            if change.get("key") == description.key and change["why"] != WHY_SPLIT
        }
        found += [
            (description.key, plain, now)
            for plain in plain_ids
            if plain not in been
            and any(_numbered(was, plain) for was in been - taken)
            and _async_left_behind(hass, registry, plain)
        ]
    return found


@callback
def _async_left_behind(
    hass: HomeAssistant, registry: er.EntityRegistry, entity_id: str
) -> bool:
    """Whether nothing uses this id any more but the recorder.

    The package's orphan counts as nothing; an entity of this or another
    integration, or one that is running, does not.
    """
    held = registry.async_get(entity_id)
    if held is not None and held.config_entry_id is not None:
        return False
    state = hass.states.get(entity_id)
    return state is None or bool(state.attributes.get(ATTR_RESTORED))


async def _async_read(hass: HomeAssistant, job: Any, *args: Any) -> Any:
    """Run a query on the recorder, None where it gives no answer."""
    from homeassistant.components.recorder import get_instance

    try:
        return await get_instance(hass).async_add_executor_job(job, *args)
    except (SQLAlchemyError, RuntimeError) as err:
        # An unanswered question raises no issue and fails no setup; the next
        # start asks again.
        _LOGGER.debug("Could not read the statistics: %s", err)
        return None


def _rows(
    hass: HomeAssistant, metadata: StatisticMetaData, end: datetime | None = None
) -> list[StatisticsRow]:
    """Return a series' hours up to `end`, in the unit it is stored in."""
    from homeassistant.components.recorder.statistics import statistics_during_period

    unit, unit_class = metadata["unit_of_measurement"], metadata.get("unit_class")
    return statistics_during_period(
        hass,
        dt_util.utc_from_timestamp(0),
        end,
        {metadata["statistic_id"]},
        "hour",
        {unit_class: unit} if unit_class and unit else None,
        {"state", "sum", "mean", "min", "max"},
    ).get(metadata["statistic_id"], [])


def _alike(old: StatisticMetaData, new: StatisticMetaData) -> bool:
    """Whether the hours of one series can stand in the other as they are."""
    return all(
        old.get(name) == new.get(name)
        for name in ("has_sum", "mean_type", "unit_class", "unit_of_measurement")
    )


async def async_find(hass: HomeAssistant, entry: ConfigEntry) -> list[Split]:
    """Return each older series that ends before its entity's own begins."""
    if RECORDER_DOMAIN not in hass.config.components:
        return []
    changes = (await async_load_id_changes(hass, entry))["changes"]
    candidates = _async_candidates(hass, entry, changes)
    if not candidates:
        return []

    from homeassistant.components.recorder import get_instance
    from homeassistant.components.recorder.statistics import get_metadata

    def _query() -> list[Split]:
        ids = {entity_id for _, *pair in candidates for entity_id in pair}
        metadata = {
            statistic_id: meta
            for statistic_id, (_, meta) in get_metadata(hass, statistic_ids=ids).items()
        }
        splits = []
        for key, old, new in candidates:
            if (
                old not in metadata
                or new not in metadata
                or not _alike(metadata[old], metadata[new])
                or not (living := _rows(hass, metadata[new]))
            ):
                continue
            begins = dt_util.utc_from_timestamp(living[0]["start"])
            if not (older := _rows(hass, metadata[old], begins)):
                continue
            splits.append(
                Split(
                    key,
                    old,
                    new,
                    dt_util.utc_from_timestamp(older[0]["start"]),
                    dt_util.utc_from_timestamp(older[-1]["start"]),
                    begins,
                )
            )
        return splits

    # A move has just queued the renames of these series.
    await get_instance(hass).async_block_till_done()
    return await _async_read(hass, _query) or []


def describe(splits: Sequence[Split]) -> str:
    """List each older series with its days, one line each."""
    return "\n".join(
        f"- `{split.old}` → `{split.new}`: "
        f"{dt_util.as_local(split.first):%Y-%m-%d} - "
        f"{dt_util.as_local(split.last):%Y-%m-%d}"
        for split in splits
    )


def joined(
    split: Split, older: list[StatisticsRow], living: StatisticsRow, *, scale: float
) -> tuple[list[StatisticData], float]:
    """Return the hours to import, and what to shift the living sums by.

    `scale` is one kWh in the counter's unit; a series without a sum is copied
    as it is, and shifts nothing.
    """
    from homeassistant.components.recorder.models import StatisticData

    if living.get("sum") is None:
        return [
            StatisticData(
                start=dt_util.utc_from_timestamp(row["start"]),
                mean=mean,
                min=low,
                max=high,
            )
            for row in older
            if (mean := row.get("mean")) is not None
            and (low := row.get("min")) is not None
            and (high := row.get("max")) is not None
        ], 0.0
    counter = Counter(daily=split.key.startswith("daily_"), scale=scale)
    hours = []
    for row in older:
        if (state := row.get("state")) is None:
            continue
        start = dt_util.utc_from_timestamp(row["start"])
        if counter.add(Point(start, state)):
            hours.append(StatisticData(start=start, state=state, sum=counter.sum))
    if (state := living.get("state")) is not None:
        counter.add(Point(split.begins, state))
    return hours, counter.sum - (living["sum"] or 0.0)


async def async_join(hass: HomeAssistant, entry: ConfigEntry) -> list[Split]:
    """Put each older series in front of its living one; return those joined."""
    from homeassistant.components.recorder import get_instance
    from homeassistant.components.recorder.statistics import (
        async_import_statistics,
        get_metadata,
    )

    recorder = get_instance(hass)
    done = []
    for split in await async_find(hass, entry):

        def _query(split: Split = split) -> Any:
            metadata = get_metadata(hass, statistic_ids={split.old, split.new})
            old, new = metadata[split.old][1], metadata[split.new][1]
            living = _rows(hass, new, split.begins + timedelta(hours=1))
            return new, _rows(hass, old, split.begins), living

        if (answer := await _async_read(hass, _query)) is None:
            continue
        metadata, older, living = answer
        unit = metadata["unit_of_measurement"]
        scale = (
            EnergyConverter.convert(1, UnitOfEnergy.KILO_WATT_HOUR, unit)
            if metadata["has_sum"]
            else 1.0
        )
        hours, shift = joined(split, older, living[0], scale=scale)
        if not hours:
            continue
        _LOGGER.info(
            "%s: putting %d hours of %s in front of %s, whose sums move by %s %s",
            entry.title,
            len(hours),
            split.old,
            split.new,
            shift,
            unit,
        )
        if shift:
            recorder.async_adjust_statistics(split.new, split.begins, shift, unit or "")
        async_import_statistics(hass, metadata, hours)
        done.append(split)
    return done


def issue_id(entry: ConfigEntry) -> str:
    """Return the issue id for one entry's split series."""
    return f"{ISSUE_PREFIX}_{entry.entry_id}"


async def async_check(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Name the split series in an issue and in the list, or take the issue down."""
    splits = await async_find(hass, entry)
    if not splits:
        ir.async_delete_issue(hass, DOMAIN, issue_id(entry))
        return
    listed = {
        change["old"]
        for change in (await async_load_id_changes(hass, entry))["changes"]
        if change["why"] == WHY_SPLIT
    }
    await async_record(
        hass,
        entry,
        {split.old: split.new for split in splits if split.old not in listed},
        WHY_SPLIT,
    )
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id(entry),
        is_fixable=True,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_PREFIX,
        translation_placeholders={"name": entry.title, "series": describe(splits)},
        data={"entry_id": entry.entry_id},
    )


@callback
def async_setup(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Look once, in the background, so setup does not wait on the database."""
    entry.async_create_background_task(
        hass, async_check(hass, entry), f"{DOMAIN} split history"
    )


class SplitHistoryRepairFlow(RepairsFlow):
    """Name the older series, and join them on confirmation."""

    def __init__(self, entry: ConfigEntry) -> None:
        """Hold the entry whose series are split."""
        self.entry = entry

    async def async_step_init(
        self, user_input: dict[str, str] | None = None
    ) -> RepairsFlowResult:
        """Offer the join."""
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, str] | None = None
    ) -> RepairsFlowResult:
        """Join what is still split, looked up again rather than remembered."""
        if user_input is None:
            splits = await async_find(self.hass, self.entry)
            return self.async_show_form(
                step_id="confirm",
                description_placeholders={"series": describe(splits)},
            )
        await async_join(self.hass, self.entry)
        ir.async_delete_issue(self.hass, DOMAIN, issue_id(self.entry))
        return self.async_create_entry(data={})
