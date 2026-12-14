---
id: T-192
title: Channel 2 house load
status: Decision
assignee: []
created_date: '2026-12-14T07:26:25Z'
labels:
  - integration
  - agent
milestone: m-1
dependencies: []
ordinal: 74000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
At KuzonCode's (#786; .wiki/wiki/sources/sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan-summary.md) a SolaX is AC-coupled on the meter's channel 2 (an EnergyBridge's second CT). The inverter's load, 13008, read -3224 W: the meter's 77 W import plus the 3241 W the inverter took into the battery, with channel 2's -4654 W left out; the house was about 1.49 kW. The integration shows 13008 as Load power, so such a house reads a negative load whenever the coupled array outruns it, and the derived consumption follows. Options: 1. where meter channel 2 answers and is nonzero, Load power adds it (load = 13008 - channel 2), the consumption from it too; 2. leave 13008 and add a separate 'House load' that includes channel 2; 3. leave it, and document it. One reading; the owner can tell what the app shows as house load at the same moment. Recommended: ask the owner, then 1.
<!-- SECTION:DESCRIPTION:END -->
