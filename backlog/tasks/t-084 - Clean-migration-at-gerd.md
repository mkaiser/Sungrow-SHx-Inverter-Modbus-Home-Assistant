---
id: T-084
title: Clean migration at gerd
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-28T11:12:53Z'
field_updated_at:
  content: '2026-12-28T11:12:53.928Z'
labels:
  - migration
  - agent-live
  - legacy-ids
milestone: m-4
dependencies: []
priority: medium
ordinal: 4000
requires:
  - "hands: a full backup at gerd's and his consent"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Say what a clean migration of gerd's installation from the YAML package's history still asks for, or close.

Done on 2026-12-26, on the wiki (sources gerd-preview-switch-2026-12-26 and gerd-influx-copy-2026-12-26): his id switch (337 of 344 ids back; the managed wallbox's repair for the phase setpoint 21204 stays open) and the InfluxDB copy (all 158 groups ok).

*Needs*: the maintainer's word on what is left; for anything further a full backup and gerd's consent.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**A clean migration at gerd's**

His installation grew through every preview, so a fresh one from the YAML package's history, the package stopped
first, shows what a first-time user gets. It touches his production history. His installation is on
device-scoped ids since 2026-11-25 (`.wiki/wiki/sources/gerd-entity-id-switch-2026-11-25-summary.md`).

Needs: a plan of the steps, a full backup and his consent.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.

2026-12-28 10:07 CET: the maintainer's word (2026-12-28): do it properly at his site over the VPN, and after the next release, not before. Started and stopped the same morning: tunnel up, host proven by its SSH key, registries copied to the scratchpad and deleted again unread, tunnel down; nothing changed at his site. Next, after the release: read-only inventory (entries, the 7 ids not back, the open wallbox repair, the stopped YAML package and what history its ids hold), then a plan of the steps for the maintainer; a full backup and his consent before any change.

2026-12-28 12:12 CET: read-only inventory after the release, over the VPN (host proven by its SSH key; registries and API lists in the scratchpad /tmp/gerd, nothing of them in the repo; tunnel down again). The installation runs 1.0.8 with two entries (inverter, wallbox) on device-scoped ids; the YAML package is switched off and no modbus- or template-platform entity is left; no entity of the integration is orphaned. Statistics: the integration's current ids carry the long history; 70 series are left under YAML ids with no entity behind them, nearly all of readings the integration shows in another form (raw states, the monthly and yearly sensors, settings that became numbers) or stale duplicates of series the current ids hold in full; one daily series has its months before the first preview under the old id only. Active repairs of the integration: the id-change notice and the wallbox test's leftover (the phase setpoint; 1.0.9 changed that repair). Proposed to the maintainer: (a) update his installation to 1.0.10 and see the wallbox repair clear; (b) offer him to delete the 70 orphaned series in Developer tools, Statistics; (c) run the first-time-user migration on a restored copy of a backup in the dev container, not on his production; then close. Each of (a) and (b) is a change at his site: asking, and for (b) a backup. Waiting on the maintainer's choice.
<!-- SECTION:NOTES:END -->
