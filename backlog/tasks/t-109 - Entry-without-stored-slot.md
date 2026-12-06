---
id: T-109
title: Entry without stored slot
status: Decision
assignee: []
created_date: '2026-11-30T15:30:00Z'
labels:
  - migration
  - agent
  - legacy-ids
milestone: m-1
dependencies: []
ordinal: 3000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
How should an entry with no stored legacy slot be read?

(hard constraint).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**Legacy slot: an entry with no stored slot (hard constraint)**

`SungrowOptionsFlow._async_slot` (`config_flow.py`) measures an absent `CONF_LEGACY_SLOT` and writes the result when
the entry switches **Entity IDs**, where `migration.stored_legacy_slot` reads an absent key as the unsuffixed slot;
the result can refuse the way back to legacy ids, or take another slot.

Proposed: measure only for a diagnostics entry or a stored `None`, and read an absent key on a devices entry as
`""`. The wiki's legacy-slot page and the migration guide describe that, not the code. Open for the maintainer.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
<!-- SECTION:NOTES:END -->
