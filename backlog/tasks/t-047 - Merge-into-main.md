---
id: T-047
title: Merge into main
status: Dependency
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-18T22:16:49Z'
labels:
  - release
  - person
  - upstream
milestone: m-3
dependencies:
  - T-188
  - T-050
priority: high
ordinal: 1000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Merge into `main`, after which `main` takes pull requests only, with CI as the gate.

Steps (the release plan, doc-002, has the detail):

1. Rename today's `main` to `archive/2026-legacy`, tag its final state, and point the two deep links in its `modbus_sungrow.yaml` header there. The comments-only `modbus_sungrow.yaml` for the new `main` is on this branch already.
2. Move the links naming `proper-ha-integration` to `main` (`git grep proper-ha-integration`: code, README, workflows, issue templates, the diagnosis issue, the preview mirror's sync, Renovate's base branch).
3. Merge.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-02: dependency on T-150 (New features section) removed: it is done and archived.

2026-12-10: the brand requirement removed: home-assistant/brands asks custom integrations to ship their images themselves, and custom_components/sungrow_modbus/brand/ does.

2026-12-18 CET (audit): T-068 (Legacy branch and pointer) merged in, as its first step comes before the merge; moving the links is a step, not an event; the migration at scale is settled first.
<!-- SECTION:NOTES:END -->
