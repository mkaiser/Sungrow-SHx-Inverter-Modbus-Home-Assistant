#!/usr/bin/env python3
"""Copy InfluxDB history from entity ids that changed to the ids that replaced them.

Home Assistant's recorder follows a renamed entity; an InfluxDB does not. It
keeps every point under the `entity_id` tag it was written with, so an id
change splits each series in two. `influx_migration.py` prints the artefacts
to read (Grafana regexes, the table of ids); this script does the copy, guided:

* **read-only unless `--write`**: without it, it connects, looks and prints a
  table per pair -- the measurement, the cut-off, how many points it would
  copy, and whether the two series overlap;
* **copy, never move**: the old series stays where it is, and nothing is ever
  deleted;
* **only points where the new series holds none** are copied: those older
  than its first point (the cut-off), and on 1.x those inside each gap of a
  day or more in it, where the YAML package's two ids took turns (#836). So no
  point the new series already holds is overwritten. Where the two series
  overlap, two sources wrote at once (a pre-release of the integration running
  beside the YAML package, say): the table says so, and the overlap keeps the
  new series' own points. The gaps are found day by day, a week per query,
  never by reading a series whole; 2.x copies before the cut-off only;
* one pair first (`--only`), checked, then the rest;
* **the cut-offs are decided once**: the dry run writes them to a plan file
  (`--plan`, `influx_copy_plan.json`), and `--write` copies by that file. A
  copy that stops half-way (InfluxDB restarted, the connection dropped) is
  resumed by running the same command again: a copied point moves the new
  series' first point, so planning afresh would find nothing left to copy.
  Each time window is compared old against new and skipped when it is there.
* **deleting the old series is never done here**: `--delete-statements`
  prints the 1.x DELETE per pair whose copy checks out, bounded at the plan's
  cut-off, for the person to run when they decide to.

On InfluxDB 1.x, writing into old shards brings each one's index and write
cache into memory until it goes cold (10 minutes by default), so a fast copy
over years can grow the server by gigabytes; one killed for memory replays
those writes when it starts. Watch its memory during the first pair; on a
small host, `--pause 30 --since <date> --max-heap-mb 700` paces it: every
pair is copied in one 7-day window (one shard) before the next window is
touched, no old series is asked for its first point, and a window waits while
the server's heap is above the limit. The dry run before it is not paced: it
asks every new series for its first point and counts every old series whole.

The pairs come from the entry's diagnostics download (`id_changes`), which
holds the ids Home Assistant really gave. Nothing but the standard library is
used, so the file runs on its own, inside the Home Assistant container
included. Credentials come from the environment, never from the command line:
`INFLUX_USERNAME` / `INFLUX_PASSWORD` (1.x) or `INFLUX_TOKEN` (2.x).

    # InfluxDB 1.x (the Home Assistant add-on: --url http://a0d7b954-influxdb:8086)
    python influx_copy.py --pairs diag.json --url http://influx:8086 \
        --database home_assistant
    python influx_copy.py --pairs diag.json ... --only total_pv_generation --write
    # InfluxDB 2.x (never run on a 2.x server: check one pair before the rest)
    python influx_copy.py --pairs diag.json --url http://influx:8086 \
        --org home --bucket "Home Assistant"

Guide: `doc/influx_migration_llm_guide.md`; skill: `skills/sungrow-influx-migration/`.
"""

from __future__ import annotations

import argparse
import base64
from collections.abc import Callable, Iterator
import csv
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import io
from itertools import groupby
import json
import os
from pathlib import Path
import sys
import time
from typing import Any, NamedTuple
import urllib.parse
import urllib.request

#: Points per write request.
BATCH = 5000

#: One UTC day, the grain a gap in the new series is found at.
DAY_NS = 86_400 * 1_000_000_000

#: How much of the overlap one gap query counts: a week, one shard group.
GAP_SCAN = 7 * DAY_NS


class Pair(NamedTuple):
    """One entity's id change, as object ids: what the `entity_id` tag holds."""

    why: str
    #: The entity's domain, the `domain` tag. Part of what is matched: the
    #: YAML package's `sensor.export_power_limit` and
    #: `switch.export_power_limit` share an object id and move to two.
    domain: str
    old: str
    new: str
    #: When Home Assistant made the change (ISO 8601), if the source says.
    at: str = ""


#: What a pair read from `influx_migration.py --format table` lines says.
WHY_LISTED = "listed"


def _listed_changes(text: str) -> list[dict[str, str]]:
    """Return `old -> new` lines as changes, one step (no time).

    For ids that changed before the integration recorded them (0.1.72): the
    lines `influx_migration.py --device ... --format table` prints, kept to
    the ones whose new id exists. `#` starts a comment.
    """
    changes = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        old, arrow, new = line.partition("->")
        if not arrow or "." not in old or "." not in new:
            raise SystemExit(f"not an `old -> new` line: {raw!r}")
        changes.append({"old": old.strip(), "new": new.strip(), "why": WHY_LISTED})
    return changes


def pairs_from_download(*paths: Path) -> list[Pair]:
    """Return each recorded change as the id it led to in the end.

    From a diagnostics download, whose report sits under `data`, or from a
    file of `old -> new` lines; several are read in the order given, so put
    the older changes first. Changes are in the order they happened, and one
    entity can have moved more than once: every id it ever had is paired with
    the last one, so no series ends under an id nothing writes to any more. A
    change to "" removed the entity: its series has nowhere to go, so it is
    left out.
    """
    changes: list[dict[str, str]] = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        try:
            document = json.loads(text)
        except json.JSONDecodeError:
            changes += _listed_changes(text)
            continue
        recorded = document.get("data", document).get("id_changes")
        if recorded is None:
            raise SystemExit(
                f"{path} has no id_changes: a diagnostics download from an "
                "integration version that records them is needed"
            )
        changes += recorded
    last: dict[str, tuple[str, str, str]] = {}
    # One step renames many ids at once, so each step is applied as a whole.
    for at, step in groupby(changes, key=lambda change: change.get("at")):
        moved = {
            change["old"]: (change["new"], change["why"], at or "") for change in step
        }
        for old, (now, _why, _at) in list(last.items()):
            if now in moved:
                last[old] = moved[now]
        last.update(moved)
    found = []
    for old, (new, why, at) in last.items():
        if new and new != old:
            domain, _, old_object = old.partition(".")
            found.append(Pair(why, domain, old_object, new.partition(".")[2], at))
    sources = {(pair.domain, pair.old) for pair in found}
    if clash := [pair for pair in found if (pair.domain, pair.new) in sources]:
        raise SystemExit(
            "An id was taken over by another entity, which rewriting one pair "
            "after the other would mix up: "
            + ", ".join(f"{p.domain}.{p.old} -> {p.domain}.{p.new}" for p in clash)
        )
    return sorted(found)


@dataclass
class Plan:
    """What would be copied for one pair, in one measurement."""

    pair: Pair
    measurement: str
    #: Copy points strictly older than this, in nanoseconds since the epoch.
    cutoff_ns: int
    #: Points (rows) of the old series before the cut-off and in the gaps.
    to_copy: int
    #: The new series' first point, or None when it has none yet.
    new_first_ns: int | None
    #: The old series' last point.
    old_last_ns: int | None
    #: The measurement the copy is written to: the new series' own, where the
    #: entity's unit changed (a YAML sensor with a wrong unit, say), else the
    #: old one. Empty means the same as `measurement`.
    target: str = ""
    #: Windows [start, stop) after the cut-off where the new series holds no
    #: point and the old one does: a gap of a day or more, edge to edge.
    #: `to_copy` counts their points too.
    gaps: tuple[tuple[int, int], ...] = ()

    @property
    def into(self) -> str:
        """Return the measurement the copy lands in."""
        return self.target or self.measurement

    @property
    def overlap(self) -> bool:
        """Both series hold points in the same stretch of time."""
        return (
            self.new_first_ns is not None
            and self.old_last_ns is not None
            and self.old_last_ns >= self.new_first_ns
        )


def to_ns(value: str | datetime) -> int:
    """Return an ISO 8601 time (or a datetime) as nanoseconds since the epoch."""
    moment = datetime.fromisoformat(value) if isinstance(value, str) else value
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return int(moment.timestamp()) * 1_000_000_000 + moment.microsecond * 1000


def iso(ns: int | None) -> str:
    """Return nanoseconds since the epoch as RFC 3339 UTC, as InfluxDB reads it."""
    if ns is None:
        return "-"
    moment = datetime.fromtimestamp(ns // 1_000_000_000, UTC)
    return moment.strftime("%Y-%m-%dT%H:%M:%S") + f".{ns % 1_000_000_000:09d}Z"


def quote_ident(name: str) -> str:
    """Return an InfluxQL identifier, double-quoted."""
    return '"' + name.replace("\\", "\\\\").replace('"', '\\"') + '"'


def quote_str(value: str) -> str:
    """Return an InfluxQL string literal, single-quoted."""
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def lp_escape(value: str, specials: str) -> str:
    """Escape a line-protocol name, tag key or tag value."""
    for char in "\\" + specials:
        value = value.replace(char, "\\" + char)
    return value


def lp_field(value: Any, kind: str) -> str | None:
    """Return a field value in line protocol by its InfluxDB type, None to drop it."""
    if value is None:
        return None
    if kind == "string":
        return '"' + str(value).replace("\\", "\\\\").replace('"', '\\"') + '"'
    if kind == "integer":
        return f"{int(value)}i"
    if kind == "unsigned":
        return f"{int(value)}u"
    if kind == "boolean":
        return "true" if value in (True, "true") else "false"
    return repr(float(value))


def line(
    measurement: str, tags: dict[str, str], fields: dict[str, str], ns: int
) -> str:
    """Return one point in line protocol."""
    key = lp_escape(measurement, ", ")
    for tag, value in sorted(tags.items()):
        if value != "":
            key += f",{lp_escape(tag, ',= ')}={lp_escape(value, ',= ')}"
    body = ",".join(f"{lp_escape(k, ',= ')}={v}" for k, v in sorted(fields.items()))
    return f"{key} {body} {ns}"


class V1:
    """InfluxDB 1.x through its HTTP API: InfluxQL to read, line protocol to write."""

    def __init__(
        self,
        url: str,
        database: str,
        opener: Callable[[urllib.request.Request], Any] = urllib.request.urlopen,
    ) -> None:
        """Connect to a 1.x server; credentials from the environment."""
        self.url = url.rstrip("/")
        self.database = database
        self.opener = opener
        user, password = (
            os.environ.get("INFLUX_USERNAME"),
            os.environ.get("INFLUX_PASSWORD"),
        )
        self.headers = {}
        if user:
            token = base64.b64encode(f"{user}:{password or ''}".encode()).decode()
            self.headers["Authorization"] = "Basic " + token
        self._field_kinds: dict[str, dict[str, str]] = {}

    def query(self, statement: str) -> list[dict[str, Any]]:
        """Run one read-only statement; return its series."""
        if not statement.lstrip().upper().startswith(("SELECT", "SHOW")):
            raise ValueError("only SELECT and SHOW are run")
        params = {"db": self.database, "q": statement, "epoch": "ns"}
        request = urllib.request.Request(
            f"{self.url}/query?{urllib.parse.urlencode(params)}", headers=self.headers
        )
        with self.opener(request) as response:
            result = json.load(response)["results"][0]
        if "error" in result:
            raise RuntimeError(f"{statement}: {result['error']}")
        return list(result.get("series", []))

    def heap_mb(self) -> float:
        """Return the server's Go heap in use plus its write caches, in MB.

        From `/debug/vars`, which 1.x serves without credentials: what grows
        while old shards are written, before the kernel kills the server.
        """
        request = urllib.request.Request(f"{self.url}/debug/vars", headers=self.headers)
        with self.opener(request) as response:
            stats = json.load(response)
        caches = sum(
            value.get("values", {}).get("memBytes", 0)
            for key, value in stats.items()
            if key.startswith("tsm1_cache")
        )
        return (stats["memstats"]["HeapInuse"] + caches) / 2**20

    def write(self, lines: list[str]) -> None:
        """Write points in line protocol (nanosecond precision)."""
        params = {"db": self.database, "precision": "ns"}
        request = urllib.request.Request(
            f"{self.url}/write?{urllib.parse.urlencode(params)}",
            data="\n".join(lines).encode(),
            headers=self.headers,
            method="POST",
        )
        with self.opener(request):
            pass

    def where(self, pair: Pair, object_id: str) -> str:
        """Return the condition selecting one entity's series: both tags."""
        return (
            f"{quote_ident('entity_id')} = {quote_str(object_id)} "
            f"AND {quote_ident('domain')} = {quote_str(pair.domain)}"
        )

    def measurements(self, pair: Pair, object_id: str) -> list[str]:
        """Return the measurements an entity's series live in."""
        rows = self.query(f"SHOW SERIES WHERE {self.where(pair, object_id)}")
        found = set()
        for series in rows:
            for (key,) in series.get("values", []):
                found.add(split_series_key(key)[0])
        return sorted(found)

    def field_kinds(self, measurement: str) -> dict[str, str]:
        """Return each field's type in a measurement (float, integer, string, ...)."""
        if measurement not in self._field_kinds:
            rows = self.query(f"SHOW FIELD KEYS FROM {quote_ident(measurement)}")
            self._field_kinds[measurement] = {
                name: kind for series in rows for name, kind in series.get("values", [])
            }
        return self._field_kinds[measurement]

    def edge(
        self, measurement: str, pair: Pair, object_id: str, first: bool
    ) -> int | None:
        """Return the first or last point's time of an entity in a measurement."""
        order = "ASC" if first else "DESC"
        rows = self.query(
            f"SELECT * FROM {quote_ident(measurement)} "
            f"WHERE {self.where(pair, object_id)} "
            f"ORDER BY time {order} LIMIT 1"
        )
        return int(rows[0]["values"][0][0]) if rows and rows[0].get("values") else None

    def count(
        self,
        measurement: str,
        pair: Pair,
        object_id: str,
        before_ns: int,
        after_ns: int | None = None,
    ) -> int:
        """Return how many points (rows) an entity has before a time (and from one)."""
        since = f" AND time >= {after_ns}" if after_ns is not None else ""
        rows = self.query(
            f"SELECT COUNT(*) FROM {quote_ident(measurement)} "
            f"WHERE {self.where(pair, object_id)}{since} AND time < {before_ns}"
        )
        if not rows or not rows[0].get("values"):
            return 0
        return max(int(v or 0) for v in rows[0]["values"][0][1:])

    def day_counts(
        self, measurement: str, pair: Pair, object_id: str, start_ns: int, stop_ns: int
    ) -> dict[int, int]:
        """Return an entity's points per UTC day in [start, stop), by day start."""
        rows = self.query(
            f"SELECT COUNT(*) FROM {quote_ident(measurement)} "
            f"WHERE {self.where(pair, object_id)} AND time >= {start_ns} "
            f"AND time < {stop_ns} GROUP BY time(1d)"
        )
        return {
            int(values[0]): max((int(v or 0) for v in values[1:]), default=0)
            for series in rows
            for values in series.get("values", [])
        }

    def near(
        self, measurements: list[str], pair: Pair, at_ns: int, before: bool
    ) -> int | None:
        """Return the new series' point nearest `at`, within a day on one side."""
        if before:
            bounds, order = f"time >= {at_ns - DAY_NS} AND time < {at_ns}", "DESC"
        else:
            bounds, order = f"time >= {at_ns} AND time < {at_ns + DAY_NS}", "ASC"
        found = []
        for measurement in measurements:
            rows = self.query(
                f"SELECT * FROM {quote_ident(measurement)} "
                f"WHERE {self.where(pair, pair.new)} AND {bounds} "
                f"ORDER BY time {order} LIMIT 1"
            )
            if rows and rows[0].get("values"):
                found.append(int(rows[0]["values"][0][0]))
        if not found:
            return None
        return max(found) if before else min(found)

    def gaps(
        self,
        measurement: str,
        pair: Pair,
        new_measurements: list[str],
        start_ns: int,
        stop_ns: int,
    ) -> list[tuple[int, int]]:
        """Return the windows in [start, stop) where only the old series wrote.

        Whole UTC days without a point of the new series, in any of its
        measurements, and with one of the old series in `measurement`, merged
        into runs; each run then reaches out to the new series' last point
        before it and its first after, within a day. Counted a week per query
        (`GAP_SCAN`), so no query reads a series whole.
        """
        first_day = start_ns // DAY_NS * DAY_NS
        # Whole days: a day cut at the old series' last point would miss the
        # new series' points later that day, and read as empty.
        stop_ns = -(-stop_ns // DAY_NS) * DAY_NS
        new: dict[int, int] = {}
        old: dict[int, int] = {}
        at = first_day
        while at < stop_ns:
            until = min(at + GAP_SCAN, stop_ns)
            for into in new_measurements:
                for day, count in self.day_counts(
                    into, pair, pair.new, at, until
                ).items():
                    new[day] = new.get(day, 0) + count
            old.update(self.day_counts(measurement, pair, pair.old, at, until))
            at = until
        runs: list[list[int]] = []
        for day in range(first_day, stop_ns, DAY_NS):
            if new.get(day, 0):
                continue
            if runs and runs[-1][1] == day:
                runs[-1][1] = day + DAY_NS
            else:
                runs.append([day, day + DAY_NS])
        windows = []
        for run_start, run_stop in runs:
            if not any(old.get(day, 0) for day in range(run_start, run_stop, DAY_NS)):
                continue
            before = self.near(new_measurements, pair, run_start, before=True)
            after = self.near(new_measurements, pair, run_stop, before=False)
            windows.append(
                (
                    run_start if before is None else before + 1,
                    run_stop if after is None else after,
                )
            )
        return windows

    def points(
        self,
        measurement: str,
        pair: Pair,
        start_ns: int,
        stop_ns: int,
    ) -> Iterator[tuple[int, dict[str, str], dict[str, Any]]]:
        """Yield the old series' points in [start, stop): time, tags, fields."""
        rows = self.query(
            f"SELECT * FROM {quote_ident(measurement)} "
            f"WHERE {self.where(pair, pair.old)} "
            f"AND time >= {start_ns} AND time < {stop_ns} GROUP BY *"
        )
        for series in rows:
            tags = dict(series.get("tags") or {})
            columns = series["columns"]
            for values in series.get("values", []):
                row = dict(zip(columns, values, strict=True))
                ns = int(row.pop("time"))
                yield ns, tags, row

    def plan(self, pair: Pair) -> list[Plan]:
        """Return what copying one pair would do, per measurement."""
        # The new series' first point in any measurement: a changed unit moves
        # an entity's points to another measurement as well as another id.
        new_measurements = self.measurements(pair, pair.new)
        firsts = [
            ns
            for measurement in new_measurements
            if (ns := self.edge(measurement, pair, pair.new, first=True)) is not None
        ]
        new_first = min(firsts) if firsts else None
        lasts = [
            ns
            for measurement in new_measurements
            if (ns := self.edge(measurement, pair, pair.new, first=False)) is not None
        ]
        new_last = max(lasts) if lasts else None
        plans = []
        for measurement in self.measurements(pair, pair.old):
            old_last = self.edge(measurement, pair, pair.old, first=False)
            if new_first is not None:
                cutoff = new_first
            elif pair.at:
                cutoff = to_ns(pair.at)
            else:
                cutoff = (old_last or 0) + 1
            # Written where the new series lives, when it lives in one other
            # measurement; with none, or several, it stays where it was.
            target = (
                new_measurements[0]
                if len(new_measurements) == 1 and new_measurements[0] != measurement
                else ""
            )
            gaps: tuple[tuple[int, int], ...] = ()
            if (
                new_first is not None
                and new_last is not None
                and old_last is not None
                and old_last >= new_first
            ):
                # Between the new series' first and last points: after its
                # last, it has not taken a turn, it has stopped.
                gaps = tuple(
                    self.gaps(
                        measurement,
                        pair,
                        new_measurements,
                        new_first,
                        min(old_last, new_last) + 1,
                    )
                )
            plans.append(
                Plan(
                    pair,
                    measurement,
                    cutoff,
                    self.count(measurement, pair, pair.old, cutoff)
                    + sum(
                        self.count(measurement, pair, pair.old, stop, start)
                        for start, stop in gaps
                    ),
                    new_first,
                    old_last,
                    target,
                    gaps,
                )
            )
        return plans

    def copied(self, plans: list[Plan], into: str) -> int:
        """Return the points under the new id, in `into`, inside the plans' windows.

        Before the cut-off, and in each gap, where the new series held none
        before the copy: every point there is a copied one.
        """
        pair = plans[0].pair
        found = self.count(into, pair, pair.new, plans[0].cutoff_ns)
        for start, stop in sorted({gap for plan in plans for gap in plan.gaps}):
            found += self.count(into, pair, pair.new, stop, start)
        return found

    def prepare(
        self, plan: Plan, sources: tuple[str, ...]
    ) -> tuple[dict[str, str], int | None]:
        """Return the field kinds a copy writes, and the old series' first point.

        `sources` are all the old measurements whose copies land in
        `plan.into` (a changed unit: the old points under the old unit and
        those under the new one); the first point is the earliest of theirs,
        so every source is counted over the same windows.
        """
        # A field keeps the type the target measurement already holds for it.
        kinds = {**self.field_kinds(plan.measurement), **self.field_kinds(plan.into)}
        firsts = [
            ns
            for source in sources
            if (ns := self.edge(source, plan.pair, plan.pair.old, first=True))
            is not None
        ]
        return kinds, min(firsts) if firsts else None

    def copy_window(
        self,
        plan: Plan,
        start: int,
        stop: int,
        kinds: dict[str, str],
        sources: tuple[str, ...],
    ) -> tuple[bool, int, int]:
        """Copy one window; return whether it copied, what it wrote, what is there.

        A window the new series already holds as many points of as all the
        sources together (an earlier, interrupted run) is skipped.
        """
        old = sum(
            self.count(source, plan.pair, plan.pair.old, stop, start)
            for source in sources
        )
        if not old:
            return False, 0, 0
        have = self.count(plan.into, plan.pair, plan.pair.new, stop, start)
        if have >= old:
            return False, 0, have
        written = 0
        batch: list[str] = []
        for ns, tags, row in self.points(plan.measurement, plan.pair, start, stop):
            tags = {**tags, "entity_id": plan.pair.new}
            fields = {
                name: text
                for name, value in row.items()
                if (text := lp_field(value, kinds.get(name, "float"))) is not None
            }
            if not fields:
                continue
            batch.append(line(plan.into, tags, fields, ns))
            if len(batch) >= BATCH:
                self.write(batch)
                written += len(batch)
                batch = []
        if batch:
            self.write(batch)
            written += len(batch)
        return (
            True,
            written,
            self.count(plan.into, plan.pair, plan.pair.new, stop, start),
        )

    def copy(
        self,
        plan: Plan,
        chunk: timedelta,
        report: Callable[[str], None],
        pause: float = 0,
        sources: tuple[str, ...] = (),
    ) -> int:
        """Copy one plan's points in its windows under the new id.

        Window by window (`copy_window`). Return the points the new series
        holds in its windows afterwards, counted per window, so no query
        spans the whole history.
        """
        return self.copy_all([plan], chunk, report, pause, [sources])[0]

    def copy_all(
        self,
        plans: list[Plan],
        chunk: timedelta,
        report: Callable[[str], None],
        pause: float = 0,
        sources: list[tuple[str, ...]] | None = None,
        since: int | None = None,
        max_heap_mb: float = 0,
    ) -> list[int]:
        """Copy every plan, one window for all of them before the next window.

        A write into an old shard keeps that shard's write cache in memory
        until it has been idle for 10 minutes. Plan after plan, a copy over
        years walks every old shard once per plan and keeps dozens hot at
        once: a 4 GB host's InfluxDB was killed for memory after eight minutes
        of 189 plans so (gerd, 2026-12-26). Window by window, aligned to the
        epoch like the 7-day shard groups of a retention policy without an
        end, one old shard is hot at a time. `pause` follows each window that
        wrote. `since` (ns) starts every plan there instead of asking each
        old series for its first point: that query reads a series' whole
        history, and 189 of them in a row got a 4 GB host's InfluxDB killed
        before the first window. `max_heap_mb` waits before a window while
        the server's heap and write caches (`heap_mb`) are above it.
        `sources`, per plan, the old measurements landing where its
        copies do (by default those of the plans given). Each plan fills the
        window before its cut-off, then the gaps of every plan of its pair
        landing where it does: an old measurement without a gap of its own (the
        old unit's, all before the new series) still counts the other's copies
        there, so the last plan's count is the whole of theirs. Return the
        points found under the new id in those windows, per plan in the order
        given.
        """
        given = sources or [()] * len(plans)
        gaps: dict[tuple[Pair, str], set[tuple[int, int]]] = {}
        for plan in plans:
            gaps.setdefault((plan.pair, plan.into), set()).update(plan.gaps)
        prepared = []
        for plan, own in zip(plans, given, strict=True):
            alike = own or tuple(
                p.measurement
                for p in plans
                if p.pair == plan.pair and p.into == plan.into
            )
            if since is None:
                kinds, first = self.prepare(plan, alike)
            else:
                kinds = {
                    **self.field_kinds(plan.measurement),
                    **self.field_kinds(plan.into),
                }
                first = since
            windows: list[tuple[int | None, int]] = [
                (None, plan.cutoff_ns),
                *sorted(gaps[(plan.pair, plan.into)]),
            ]
            prepared.append((plan, alike, kinds, first, windows))
        found = [0] * len(plans)
        firsts = [first for _, _, _, first, _ in prepared if first is not None]
        if not firsts:
            return found
        step = int(chunk.total_seconds()) * 1_000_000_000
        start = min(firsts) // step * step
        end = max(stop for *_, windows in prepared for _, stop in windows)
        while start < end:
            stop = start + step
            while max_heap_mb and (heap := self.heap_mb()) > max_heap_mb:
                report(f"  waiting: the server holds {heap:.0f} MB")
                time.sleep(max(pause, 30))
            written = copied = 0
            for index, (plan, alike, kinds, first, windows) in enumerate(prepared):
                if first is None or first >= stop:
                    continue
                for window_start, window_stop in windows:
                    low = start if window_start is None else max(start, window_start)
                    high = min(stop, window_stop)
                    if low >= high:
                        continue
                    did, wrote, have = self.copy_window(plan, low, high, kinds, alike)
                    found[index] += have
                    written += wrote
                    copied += did
            if copied:
                report(f"  {iso(start)[:10]} .. {iso(stop)[:10]}: {written} points")
                if pause:
                    time.sleep(pause)
            start = stop
        return found


def split_series_key(key: str) -> tuple[str, dict[str, str]]:
    """Split `measurement,tag=value,...` (line-protocol escaping) into its parts."""
    parts, current, escaped = [], "", False
    for char in key:
        if escaped:
            current += char
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ",":
            parts.append(current)
            current = ""
        else:
            current += char
    parts.append(current)
    tags = {}
    for part in parts[1:]:
        name, _, value = part.partition("=")
        tags[name] = value
    return parts[0], tags


class V2:
    """InfluxDB 2.x through its HTTP API: Flux reads, counts and copies.

    **Never run on a 2.x server**: written from the API's documentation and
    held by `tests/test_influx_copy.py`'s fake alone.

    The copy keeps each point's `_measurement`: an entity whose unit changed
    keeps its old points in the old unit's measurement (not tried on a 2.x
    server; 1.x moves them, `V1.plan`).
    """

    def __init__(
        self,
        url: str,
        org: str,
        bucket: str,
        opener: Callable[[urllib.request.Request], Any] = urllib.request.urlopen,
    ) -> None:
        """Connect to a 2.x server; the token from the environment."""
        self.url = url.rstrip("/")
        self.org = org
        self.bucket = bucket
        self.opener = opener
        self.headers = {
            "Content-Type": "application/vnd.flux",
            "Accept": "application/csv",
        }
        if token := os.environ.get("INFLUX_TOKEN"):
            self.headers["Authorization"] = "Token " + token

    def flux(self, script: str) -> list[dict[str, str]]:
        """Run a Flux script; return its annotated-CSV rows as dicts."""
        request = urllib.request.Request(
            f"{self.url}/api/v2/query?{urllib.parse.urlencode({'org': self.org})}",
            data=script.encode(),
            headers=self.headers,
            method="POST",
        )
        with self.opener(request) as response:
            text = response.read().decode()
        rows = []
        for block in text.strip().split("\r\n\r\n"):
            lines = [
                row for row in csv.reader(io.StringIO(block)) if row and row[0] != "#"
            ]
            lines = [row for row in lines if not row[0].startswith("#")]
            if len(lines) < 2:
                continue
            header = lines[0]
            rows += [dict(zip(header, row, strict=False)) for row in lines[1:]]
        return rows

    def select(self, object_id: str, domain: str, stop: str = "now()") -> str:
        """Return the Flux selecting one entity's points before `stop`."""
        return (
            f"from(bucket: {json.dumps(self.bucket)})\n"
            f"  |> range(start: 0, stop: {stop})\n"
            f"  |> filter(fn: (r) => r.domain == {json.dumps(domain)} "
            f"and r.entity_id == {json.dumps(object_id)})\n"
        )

    def edge(self, object_id: str, domain: str, first: bool) -> int | None:
        """Return the first or last point's time of an entity, any measurement."""
        pick = "first" if first else "last"
        rows = self.flux(
            self.select(object_id, domain)
            + f'  |> group()\n  |> {pick}(column: "_time")\n'
            + '  |> keep(columns: ["_time"])'
        )
        return to_ns(rows[0]["_time"].replace("Z", "+00:00")) if rows else None

    def plan(self, pair: Pair) -> list[Plan]:
        """Return what copying one pair would do (all measurements together)."""
        new_first = self.edge(pair.new, pair.domain, first=True)
        old_last = self.edge(pair.old, pair.domain, first=False)
        if old_last is None:
            return []
        cutoff = (
            new_first
            if new_first is not None
            else (to_ns(pair.at) if pair.at else old_last + 1)
        )
        rows = self.flux(
            self.select(pair.old, pair.domain, iso(cutoff))
            + '  |> group()\n  |> count(column: "_value")'
        )
        count = int(rows[0]["_value"]) if rows else 0
        return [Plan(pair, "*", cutoff, count, new_first, old_last)]

    def copy_script(self, plan: Plan) -> str:
        """Return the Flux that copies one pair's points before the cut-off."""
        return (
            self.select(plan.pair.old, plan.pair.domain, iso(plan.cutoff_ns))
            + f'  |> set(key: "entity_id", value: {json.dumps(plan.pair.new)})\n'
            + f"  |> to(bucket: {json.dumps(self.bucket)})"
        )

    def copy(self, plan: Plan, report: Callable[[str], None]) -> int:
        """Copy server-side with one Flux `to()`; return the points there afterwards.

        The server copies the whole range in one query: no windows, no pause.
        """
        self.flux(self.copy_script(plan))
        report(f"  copied up to {iso(plan.cutoff_ns)}")
        return self.count_new(plan)

    def count_new(self, plan: Plan) -> int:
        """Return the points under the new id before the cut-off."""
        rows = self.flux(
            self.select(plan.pair.new, plan.pair.domain, iso(plan.cutoff_ns))
            + '  |> group()\n  |> count(column: "_value")'
        )
        return int(rows[0]["_value"]) if rows else 0


def save_plans(path: Path, plans: list[Plan]) -> None:
    """Write the plans, cut-offs included, for `--write` to copy by."""
    rows = [
        {
            "pair": plan.pair._asdict(),
            "measurement": plan.measurement,
            "cutoff_ns": plan.cutoff_ns,
            "to_copy": plan.to_copy,
            "new_first_ns": plan.new_first_ns,
            "old_last_ns": plan.old_last_ns,
            "target": plan.target,
            "gaps": [list(gap) for gap in plan.gaps],
        }
        for plan in plans
    ]
    path.write_text(json.dumps(rows, indent=1), encoding="utf-8")


def load_plans(path: Path) -> list[Plan]:
    """Read plans `save_plans` wrote."""
    return [
        Plan(
            Pair(**row["pair"]),
            row["measurement"],
            row["cutoff_ns"],
            row["to_copy"],
            row["new_first_ns"],
            row["old_last_ns"],
            row["target"],
            # A plan file from before the gaps were kept copies as it was planned.
            tuple((start, stop) for start, stop in row.get("gaps", [])),
        )
        for row in json.loads(path.read_text(encoding="utf-8"))
    ]


def delete_statements(client: V1, plans: list[Plan]) -> list[str]:
    """Return the 1.x DELETE of each old series up to its cut-off, once copied.

    The bound is the plan's cut-off: after a copy, the new series' first
    point is the oldest copied one, and `time <` it matches nothing. The old
    points copied into gaps stay in the old series. No
    `FROM`, so an id whose unit changed is deleted in every measurement it
    lives in; the `domain` tag keeps another domain's id of the same name. A
    pair whose copy does not check out is left out, with a comment saying so.
    """
    lines = []
    for pair in sorted({plan.pair for plan in plans}):
        own = [plan for plan in plans if plan.pair == pair]
        complete = all(
            client.copied([p for p in own if p.into == into], into)
            >= sum(p.to_copy for p in own if p.into == into)
            for into in {p.into for p in own}
        )
        if not complete:
            lines.append(
                f"# {pair.domain}.{pair.old}: the copy is not complete; "
                "run --write first"
            )
            continue
        lines.append(
            f"DELETE WHERE {client.where(pair, pair.old)} "
            f"AND time < '{iso(own[0].cutoff_ns)}'"
        )
    return lines


def table(plans: list[Plan]) -> str:
    """Return the dry-run table."""
    lines = [
        f"{'old -> new':<70} {'measurement':<12} {'cut-off (UTC)':<20} "
        f"{'copy':>9}  note"
    ]
    for plan in plans:
        pair = plan.pair
        note = (
            f"overlap: old until {iso(plan.old_last_ns)[:16]}, "
            f"new from {iso(plan.new_first_ns)[:16]}"
            if plan.overlap
            else (
                "new series empty: cut-off = the id change"
                if plan.new_first_ns is None
                else ""
            )
        )
        if plan.gaps:
            note += f"{'; ' if note else ''}{len(plan.gaps)} gap(s) in the new series"
        lines.append(
            f"{pair.domain + '.' + pair.old + ' -> ' + pair.new:<70} "
            f"{plan.measurement + ('>' + plan.target if plan.target else ''):<12} "
            f"{iso(plan.cutoff_ns)[:19]:<20} {plan.to_copy:>9}  {note}"
        )
    return "\n".join(lines)


def main() -> int:
    """Plan, and with --write, copy."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--pairs",
        type=Path,
        action="append",
        required=True,
        help="the entry's diagnostics download, or a file of `old -> new` lines "
        "for ids changed before the integration recorded them; repeat it, older first",
    )
    parser.add_argument("--url", required=True, help="e.g. http://localhost:8086")
    parser.add_argument(
        "--database",
        help="InfluxDB 1.x database; Home Assistant's default is home_assistant",
    )
    parser.add_argument("--org", help="InfluxDB 2.x organization")
    parser.add_argument(
        "--bucket",
        help="InfluxDB 2.x bucket; Home Assistant's default is 'Home Assistant'. "
        "The 2.x path was never run on a 2.x server: check the dry run's table "
        "and one pair before the rest",
    )
    parser.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="OBJECT_ID",
        help="only this pair (its old or new object id); repeatable",
    )
    parser.add_argument(
        "--write", action="store_true", help="copy; without it nothing is written"
    )
    parser.add_argument(
        "--plan",
        type=Path,
        default=Path("influx_copy_plan.json"),
        help="the cut-offs, decided once per pair and kept here "
        "(default influx_copy_plan.json; delete it only before any copy)",
    )
    parser.add_argument(
        "--pause",
        type=float,
        default=0,
        help="1.x: seconds to wait after each step, to spare a small server",
    )
    parser.add_argument(
        "--chunk-days",
        type=float,
        default=7,
        help="1.x: days per window, all pairs in a window before the next; 7 matches "
        "the shard groups of a retention policy without an end (default 7)",
    )
    parser.add_argument(
        "--since",
        help="1.x: start every pair at this date (YYYY-MM-DD, before the oldest "
        "point) instead of asking each old series for its first point, a query "
        "over its whole history that a small server may not survive",
    )
    parser.add_argument(
        "--max-heap-mb",
        type=float,
        default=0,
        help="1.x: before each window, wait while the server's heap and write "
        "caches (/debug/vars) are above this many MB",
    )
    parser.add_argument(
        "--delete-statements",
        action="store_true",
        help="1.x, after the copy: print (never run) the DELETE that removes each "
        "copied old series up to its cut-off from the plan file",
    )
    args = parser.parse_args()
    if args.chunk_days <= 0:
        parser.error("--chunk-days is a number of days above 0")
    if args.delete_statements and (args.write or not args.database):
        parser.error("--delete-statements goes with --database (1.x), without --write")
    if args.delete_statements and not args.plan.exists():
        parser.error(
            f"--delete-statements needs {args.plan} from the copy: the cut-offs "
            "cannot be read back from the data once the copy is made"
        )

    if args.database and not (args.org or args.bucket):
        client: V1 | V2 = V1(args.url, args.database)
    elif args.org and args.bucket and not args.database:
        if args.pause or args.since or args.max_heap_mb:
            parser.error(
                "--pause, --since and --max-heap-mb pace the 1.x copy only: on "
                "2.x the server copies each pair's whole range in one query"
            )
        client = V2(args.url, args.org, args.bucket)
    else:
        parser.error("give --database (1.x) or --org and --bucket (2.x)")

    rows = pairs_from_download(*args.pairs)
    if args.only:
        # The object id, as the tag holds it; `sensor.` in front is forgiven.
        only = {name.rpartition(".")[2] for name in args.only}
        if unknown := sorted(
            name for name in only if not any(name in (p.old, p.new) for p in rows)
        ):
            parser.error(f"--only {', '.join(unknown)}: no pair has this id")
        rows = [p for p in rows if p.old in only or p.new in only]
    # A pair planned once keeps its cut-off: copying moves the new series'
    # first point, so planning it again would find nothing left to copy.
    saved = load_plans(args.plan) if args.plan.exists() else []
    if args.delete_statements:
        wanted = set(rows)
        assert isinstance(client, V1)
        print(
            "\n".join(
                delete_statements(
                    client, [p for p in saved if p.pair in wanted and p.to_copy]
                )
            )
        )
        return 0
    known = {plan.pair for plan in saved}
    fresh = [plan for pair in rows if pair not in known for plan in client.plan(pair)]
    if fresh or not args.plan.exists():
        save_plans(args.plan, saved + fresh)
    if saved:
        print(f"Cut-offs from {args.plan}; new pairs added.", file=sys.stderr)
    wanted = set(rows)
    plans = [plan for plan in saved + fresh if plan.pair in wanted and plan.to_copy]
    print(table(plans))
    print(
        f"\n{len(plans)} series, {sum(p.to_copy for p in plans)} points to copy.",
        file=sys.stderr,
    )
    if not args.write:
        print("Dry run: nothing written (--write copies).", file=sys.stderr)
        return 0

    try:
        if isinstance(client, V1):
            chunk = timedelta(days=args.chunk_days)
            since = to_ns(args.since) if args.since else None
            founds = client.copy_all(
                plans,
                chunk,
                print,
                args.pause,
                since=since,
                max_heap_mb=args.max_heap_mb,
            )
        else:
            founds = []
            for plan in plans:
                print(f"{plan.pair.domain}.{plan.pair.old} -> {plan.pair.new}")
                founds.append(client.copy(plan, print))
    except KeyboardInterrupt:
        print(
            f"\nStopped. The same command, from this folder, resumes: the "
            f"cut-offs are in {args.plan}; keep that file.",
            file=sys.stderr,
        )
        return 130
    failed = 0
    for plan, found in zip(plans, founds, strict=True):
        # Every old measurement whose copies land where this one's do.
        alike = [p for p in plans if p.pair == plan.pair and p.into == plan.into]
        if plan is not alike[-1]:
            continue
        planned = sum(p.to_copy for p in alike)
        ok = found >= planned
        failed += not ok
        print(
            f"{plan.pair.domain}.{plan.pair.old} -> {plan.pair.new} [{plan.into}] "
            f"{'ok' if ok else 'MISMATCH'}: planned {planned}, under the new id "
            f"in its windows now {found}"
        )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
