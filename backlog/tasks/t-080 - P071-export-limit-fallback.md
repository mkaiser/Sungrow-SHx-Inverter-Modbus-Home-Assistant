---
id: T-080
title: P071 export-limit fallback
status: Dependency
assignee: []
created_date: '2026-11-30T15:30:00Z'
labels:
  - inverter
  - agent
  - firmware
milestone: m-4
dependencies:
  - T-026
priority: medium
ordinal: 4000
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
