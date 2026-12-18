---
id: T-177
title: Influx guide tested
status: Hands
assignee: []
created_date: '2026-12-12T06:59:15Z'
updated_date: '2026-12-18T22:16:56Z'
labels:
  - migration
  - agent-live
  - legacy-ids
milestone: m-4
priority: medium
ordinal: 61000
requires:
  - "hands: access to the maintainer's InfluxDB and a copy to write to"
dependencies: []
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Run doc/influx_migration_llm_guide.md and scripts/helpers/influx_migration.py against the maintainer's InfluxDB, which holds the YAML package's history, and fix what they get wrong.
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
