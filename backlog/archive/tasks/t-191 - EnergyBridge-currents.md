---
id: T-191
title: EnergyBridge currents
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-14T07:26:24Z'
updated_date: '2026-12-14T08:06:16Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
requires:
  - "hands: KuzonCode's EnergyBridge on a released version: the currents and reactive power beside the inverter's readings"
priority: medium
ordinal: 73000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
KuzonCode's EB80S diagnosis (#786, #806; .wiki/wiki/sources/sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan-summary.md) reads registers the point table leaves unscaled: 4179 = 584 and 4190 = 2068, the channel 1 and 2 currents at 0.01 A (5.84 A, 20.68 A), and 4193 = 1267 (repeated at 4195), reactive power whose current, 5.26 A at 240.9 V, explains channel 1's 5.84 A beside -9 W. Map the two currents and channel 1's reactive power as read-only sensors on the EnergyBridge device (src/sungrow_modbus/energybridge/registers.py, energybridge_descriptions.py), with the reactive power's unit (var, the same integer as 0.001 kvar) stated as read from one EB80S. The per-phase powers 4173/4184 repeat the channel totals on a single-phase bridge and stay out until an EB80T is read.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Fields in EnergyBridgeLive/Counters, the scales above, docstrings citing the source page. 2. Descriptions, translations through make gen. 3. A test decoding the diagnosis's dump. 4. Wiki device-energybridge.md.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-14 CET: built: channel 1 and 2 current (4179, 4190, 0.01 A, every firing) and reactive power (4193, 4201, S32 low word first, var; with the counters every 30th firing, so diagnostic sensors). 4201 is channel 2's total by the table's layout (eight reactive registers: each channel's total, then its phases); its 1933 var makes channel 2's current add up within 0.5 %. Test: test_energybridge.py decodes KuzonCode's committed dump. Verify: the sensors on KuzonCode's bridge after a release.
<!-- SECTION:NOTES:END -->
