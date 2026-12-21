---
id: T-229
title: SH-RS daily import
status: Ready
assignee: []
created_date: '2026-12-21T09:09:49Z'
updated_date: '2026-12-21T09:10:44Z'
field_updated_at:
  labels: '2026-12-21T09:10:44.138Z'
  content: '2026-12-21T09:10:44.844Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 94000
workflow_history:
  - at: '2026-12-21T09:09:50Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out whether the daily import counter (13036) counts on an SH-RS at all, and hide or replace the sensor where it does not.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: from adelin's SH6.0RS on P070 (source page of the diagnosis): 13036 stood at 0 while 13037 rose 5 kWh overnight. Every other SH-RS document reads 0 as well, except icefest's on P066 (0.6, 0.7 kWh). One reading each, so whether they stand still too needs a reading in the evening or a recording.
<!-- SECTION:NOTES:END -->
