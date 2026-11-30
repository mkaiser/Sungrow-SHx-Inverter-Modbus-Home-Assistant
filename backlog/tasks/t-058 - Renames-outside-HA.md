---
id: T-058
title: Renames outside HA
status: Ready
assignee: []
created_date: '2026-11-30T15:30:00Z'
labels:
  - migration
  - agent
  - legacy-ids
milestone: m-4
dependencies: []
ordinal: 3000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what the integration does for the databases outside Home Assistant when an entity id changes.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**Renames and the databases outside Home Assistant**

The stores that do not follow the recorder -- InfluxDB and with it Grafana,
Prometheus, MQTT statestream, Node-RED -- get the print-only script
(`scripts/helpers/influx_migration.py`) and a guide a user follows or hands
to an AI assistant (`doc/influx_migration_llm_guide.md`, linked from
`doc/integration_migration.md`). There is no built-in path: the integration
cannot reach the user's InfluxDB, and versions, measurement settings and
downsampling differ per installation. The legacy-id adoption keeps ids, so
most users need neither.

Open: what the integration should do when an id does change (a repair naming
the affected entities and linking the guide; an export of old and new ids),
how a rename after release is announced, and whether a real InfluxDB with
migrated data is worth testing once the production copy exists (Release item
4). The guide has never run against a real InfluxDB.
<!-- SECTION:PLAN:END -->
