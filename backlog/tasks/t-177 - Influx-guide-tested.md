---
id: T-177
title: Influx guide tested
status: Dependency
assignee: []
created_date: '2026-12-12T06:59:15Z'
updated_date: '2026-12-27T21:56:01Z'
field_updated_at:
  content: '2026-12-27T21:56:01.670Z'
labels:
  - migration
  - agent-live
  - legacy-ids
milestone: m-4
dependencies:
  - T-307
priority: medium
ordinal: 61000
requires:
  - "hands: access to the maintainer's InfluxDB and a copy to write to"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Run doc/influx_migration_llm_guide.md and scripts/helpers/influx_copy.py against the maintainer's InfluxDB, which holds the YAML package's history, and fix what they get wrong.

influx_copy.py ran on gerd's InfluxDB 1.x (2026-12-26, wiki source gerd-influx-copy-2026-12-26). Left: the maintainer's database. The recipes of scripts/helpers/influx_migration.py go with T-307 (InfluxDB helper recipes), so this comes after it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided with T-058 (Renames outside HA), 2026-12-12: the guide has never run against a real InfluxDB.

- *Needs*: read access to the maintainer's InfluxDB (version, bucket or database, retention and downsampling), and a copy to
  write to, never the production database.
- Nothing read from it goes into a commit, fixture or release (AGENTS.md): compare in `.testdata/` or the scratchpad, and test
  what it shows with synthetic values.
- Run the export of old and new ids from T-058 (Renames outside HA) against it, then the script's printed commands on the copy; check series count,
  first and last point and a sum per moved series against the original.
<!-- SECTION:PLAN:END -->
