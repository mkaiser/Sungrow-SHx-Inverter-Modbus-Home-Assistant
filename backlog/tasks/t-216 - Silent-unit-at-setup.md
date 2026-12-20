---
id: T-216
title: Silent unit at setup
status: Ready
assignee: []
created_date: '2026-12-20T08:33:46Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 92000
workflow_history:
  - at: '2026-12-20T08:33:46Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep a unit nobody answers on from costing setup the devices that do answer.

Measured at gerd's on 2026-12-20 (.wiki/wiki/sources/gerd-silent-unit-2026-12-20-summary.md): through the proxy in front of his WiNet-S, the read of unit 200 held the link for about 20 s and the reads after it were lost, the pack at unit 2 and the wallbox at unit 3 among them. Setup asks in that order (`battery.probe_units`: 200, then 2; then `wallbox.probe_units`), so it can miss both. T-214 (Missed sub-device at setup) finds only a device the entry has had before.

Plan:
1. Read the same units at a WiNet-S without a proxy, to tell the proxy from the dongle.
2. Ask the units a transport is known to use first: 2 and 3 where 6100 says dongle, 200 over a cable. A slave inverter at unit 2 must still not pass for a pack.
3. A probe lost right after a silent unit is asked once more, after the link is back.
4. Tests with a link that stays silent for 20 s after unit 200.
<!-- SECTION:DESCRIPTION:END -->
