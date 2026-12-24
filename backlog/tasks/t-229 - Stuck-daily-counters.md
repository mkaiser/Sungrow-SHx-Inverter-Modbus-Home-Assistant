---
id: T-229
title: Stuck daily counters
status: Ready
assignee: []
created_date: '2026-12-21T09:09:49Z'
updated_date: '2026-12-24T12:07:48Z'
field_updated_at:
  labels: '2026-12-21T09:10:44.138Z'
  content: '2026-12-24T12:07:48.323Z'
labels:
  - inverter
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 94000
workflow_history:
  - at: '2026-12-21T09:09:50Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out where the daily import and export counters (13036, 13045) stand at 0 while their totals rise, and derive the daily figures from the totals or hide the sensors where they do.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: from adelin's SH6.0RS on P070 (source page of the diagnosis): 13036 stood at 0 while 13037 rose 5 kWh overnight. Every other SH-RS document reads 0 as well, except icefest's on P066 (0.6, 0.7 kWh). One reading each, so whether they stand still too needs a reading in the evening or a recording.

2026-12-24 CET: jusmop's SH15T on P069 through a WiNet-S P032 (source page sh15t-b000v000p069-3p-jusmop-...-summary, #786): the plausibility check *daily counters keep up with the totals* named five 1 kWh steps of 13046-13047 with 13045 at 0, and 13036 read 0 too; export from PV (13005) kept up. The owner reported both entities reading 0. So not the SH-RS alone: an SH-T too, both through a WiNet-S, and two P071 SH-Ts through WiNet-S P032 read 0 that day (wiki: device-sh-t, *The export counters*). daily_consumed_energy (Derived._consumed) uses both, so it is wrong there as well. The check already detects it per device; a fix can follow that check: where it fired, compute the day from the totals since local midnight, or mark the two daily sensors unavailable. Retitled from *SH-RS daily import*.

2026-12-24 11:05 CET: evidence committed in 4ab0b9e; reply draft to jusmop in tmp/replies.md.

2026-12-24 13:07 CET. Moved to Next: owners see 0 for daily import and export and a wrong daily consumption, and the plausibility check already finds the devices. The draft reply to jusmop promises the fix.
<!-- SECTION:NOTES:END -->
