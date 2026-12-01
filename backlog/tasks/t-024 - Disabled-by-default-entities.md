---
id: T-024
title: Disabled-by-default entities
status: Blocked
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-01T10:17:00Z'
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
<!-- SECTION:NOTES:END -->
