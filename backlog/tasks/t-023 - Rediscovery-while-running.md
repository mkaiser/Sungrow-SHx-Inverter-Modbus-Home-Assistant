---
id: T-023
title: Rediscovery while running
status: Ready
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-01T10:13:00Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
ordinal: 7000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Should a battery or wallbox be looked for again while an entry runs?

Looking again costs sessions on an
inverter that grants few (`dynamic-devices` on the quality scale).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: no background probing; a battery or wallbox is looked for again only on request -- a 'look for new devices' button on the inverter entry (or the existing reload). quality_scale.yaml's dynamic-devices states this as its reason.
<!-- SECTION:NOTES:END -->
