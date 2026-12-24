---
id: T-080
title: P071 export-limit fallback
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-23T13:28:48Z'
field_updated_at:
  status: '2026-12-23T13:28:48.660Z'
  content: '2026-12-23T13:28:48.660Z'
labels:
  - inverter
  - agent
  - firmware
milestone: m-4
dependencies:
  - T-026
priority: medium
ordinal: 4000
workflow_history:
  - at: '2026-12-23T13:28:48Z'
    from: Dependency
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give P071 the 1:1 export-limit fallback ([register 13074](../../.wiki/wiki/entities/register-13074.md)).

*Unblocked by*: T-026 (13074 scale on P071)'s run confirming that P071 stores the word as handed.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
The plan is shared: [SH-T through its dongle](../docs/doc-003%20-%20SH-T-through-its-dongle.md).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-23 14:28 CET: superseded by the maintainer's decision of 2026-12-23 (#817): no family-wide fallback; export_scale.fallback uses the factor measured on the exact firmware, P071 at 1 on oliver-graf's readback and GalKar's watched cap, without waiting on T-026 (13074 scale on P071).
<!-- SECTION:NOTES:END -->
