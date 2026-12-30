---
type: concept
title: The old InfluxDB series after a copy
created: '2026-12-29'
tags: [influxdb, legacy-ids, migration]
---

# The old InfluxDB series after a copy

What deleting the old ids' series does on InfluxDB 1.x, after `scripts/helpers/influx_copy.py` copied them to the new
ids. Measured on a local InfluxDB 1.13.2 holding a sample, T-177 (Influx guide tested); the guide is
`doc/influx_migration_llm_guide.md`, step 6.

- **The bound is the plan's cut-off, never the new series' first point read afterwards.** After a copy the new series
  begins with the oldest copied point, so `DELETE ... time < '<first new point>'` matches nothing. The cut-off is in
  `influx_copy_plan.json` (`cutoff_ns`); `influx_copy.py --delete-statements` prints the statements from it. With that file lost, the guide stops: only a comparison of old and new per window shows where each copy ended.
- **`DELETE` takes the `domain` tag, and works without `FROM`**: `DELETE WHERE "entity_id" = '<old>' AND "domain" =
  '<domain>' AND time < '<cut-off>'` removes the old id in every measurement it lives in (a unit change leaves it in
  two) and leaves other domains' ids of the same name.
- **The old id's points after the cut-off stay** (the pre-release overlap, and those copied into a gap of the new series
  where the two ids took turns, `gaps` in the plan file); the new series and unrelated series are
  untouched.
- **A series left with no points leaves the index**, which spares the in-memory index's RAM.
- **Disk is freed only when the shard is compacted again**: the delete writes `.tombstone` files beside unchanged
  `.tsm` files; the full compaction that applies them comes once the shard has been cold for
  `compact-full-write-cold-duration` (4 h by default). Observed with the setting at 1 min: freed within two minutes,
  about 20 bytes per deleted point.
- **After a copy, a Grafana regex over both ids counts every copied point twice** in a sum, count or integral (a mean
  does not show it), so the regex has to go once the copy is made.
