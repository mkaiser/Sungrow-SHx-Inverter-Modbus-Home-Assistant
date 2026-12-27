---
id: T-084
title: Clean migration at gerd
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-28T09:07:45Z'
field_updated_at:
  content: '2026-12-28T09:07:45.405Z'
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
<!-- SECTION:NOTES:END -->
