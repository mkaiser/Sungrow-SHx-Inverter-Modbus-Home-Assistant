---
id: T-024
title: Disabled-by-default entities
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-01T13:59:00Z'
labels:
  - integration
  - agent
milestone: m-1
dependencies: []
ordinal: 8000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Which entities should start disabled?

Only entities the YAML package never had can qualify
(`entity-disabled-by-default` on the quality scale).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: deferred by the maintainer. Weighed so far: disabling saves recorder writes and long-term statistics and declutters the auto dashboard and pickers, but no Modbus reads (blocks are polled by tier whatever is enabled); candidates the YAML never had: SBR per-module cell voltages (2 per fitted module), identity and firmware strings, raw words and fault bitfields.

2026-12-01: from T-021 (Entity names final): the four positive/negative load power bits and the two signed battery powers are now legacy_only (absent on fresh installs), so they are out of this question.

2026-12-01: decided by the maintainer: nothing more starts disabled. Disabling saves no Modbus reads, and the recorder and dashboard gains do not outweigh users having to find and enable an entity. Kept: SBR per-module cell voltages and the power flow bitmask (raw diagnostics). quality_scale.yaml entity-disabled-by-default is done; tests/test_migration.py now proves a migrated power flow bitmask stays enabled and a fresh one starts disabled.
<!-- SECTION:NOTES:END -->
