---
id: T-047
title: Merge into main
status: Dependency
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-13T11:41:12Z'
labels:
  - release
  - person
  - upstream
milestone: m-3
dependencies:
  - T-188
ordinal: 1000
requires:
  - "event: the proper-ha-integration links moved to main"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Merge into `main`, after which `main` takes pull requests only, with CI as the gate.

*Needs*: the `proper-ha-integration` links moved to `main`.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-02: dependency on T-150 (New features section) removed: it is done and archived.

2026-12-10: the brand requirement removed: home-assistant/brands asks custom integrations to ship their images themselves, and custom_components/sungrow_modbus/brand/ does.
<!-- SECTION:NOTES:END -->
