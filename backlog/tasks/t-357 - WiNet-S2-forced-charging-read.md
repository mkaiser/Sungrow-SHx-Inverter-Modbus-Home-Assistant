---
id: T-357
title: WiNet-S2 forced-charging read
status: Ready
assignee: []
created_date: '2026-12-31T13:41:52Z'
labels:
  - diagnosis
  - agent
  - firmware
milestone: m-0
dependencies: []
priority: medium
type: task
ordinal: 208000
workflow_history:
  - at: '2026-12-31T13:41:53Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out why forced_charging_raw reads 0 alone and 85 in a block through an MG6RL's WiNet-S2 (#786, anon-985102, both extended runs), so the forced-charging schedule was never written; put the finding on the WiNet-S page and decide which read the map trusts. The test refusing to write on two answers was right.
<!-- SECTION:DESCRIPTION:END -->
