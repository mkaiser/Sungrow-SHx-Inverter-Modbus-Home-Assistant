---
id: T-203
title: SBR064 current on SH-RT
status: Done
assignee:
  - '@claude-manuals'
created_date: '2026-12-18T22:14:29Z'
updated_date: '2026-12-19T08:39:07Z'
field_updated_at:
  content: '2026-12-19T08:38:30.237Z'
  status: '2026-12-19T08:39:07.259Z'
  assignee: '2026-12-19T08:39:07.259Z'
labels:
  - integration
  - agent
milestone: m-1
dependencies: []
priority: low
ordinal: 83000
workflow_history:
  - at: '2026-12-19T08:39:07Z'
    from: Decision
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether an SBR064 on an SH-RT gets a lower power limit than the 3240 W the integration allows it.

Sungrow's SBR user manual Ver22 allows an SBR064 20 A, not 30 A, when used with an SHRT (.wiki/wiki/sources/sbr064-256-user-manual-ver22-summary.md). src/sungrow_modbus/battery/power.py (MODELS, ceiling) holds 3240 W, 30 A at 108 V, for any inverter; 20 A at 108 V is 2160 W. The one SBR064 read (an SH6.0RT-20, two diagnoses) had its BMS allow 30 A both ways and its limits 33047 and 33048 at 2700 W, so the pack does not announce the 20 A, and whether the inverter enforces it is unknown.

Options: 1. ceiling() takes 20 A for an SBR064 on an SH-RT, 2160 W, by the same low-voltage rule as every other model; a power the owner typed still wins (recommended: it is the manufacturer's limit). At a house like the one read, the limit already set, 2700 W, would lie above the entity's new maximum. 2. leave 3240 W and note it in doc/integration_options.md, trusting the inverter and the BMS.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-19 09:38 CET: the maintainer chose option 1. ceiling() offers an SBR064 on an SH-RT 2160 W (SBR064_ON_SH_RT_W), in the number entities and the capability test; a power the owner typed wins, and a higher limit already set still shows. make check green (12429 passed). Not tried on real hardware.
<!-- SECTION:NOTES:END -->
