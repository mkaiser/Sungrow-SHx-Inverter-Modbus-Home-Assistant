---
id: T-167
title: Forced discharge at reserve
status: Ready
assignee: []
created_date: '2026-12-10T07:51:27Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
ordinal: 52000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Do not judge a forced discharge while the battery is at its backup reserve with backup mode on.

Evidence: .wiki/wiki/entities/register-13100.md. At the reserve five runs at two houses read 0 W, above it the same inverters gave 1250 W. The verdict, nothing measurable happened, is kept as settled, so the check is never asked again.

Where: src/sungrow_modbus/capability_test/effects.py gates the forced discharge and the manufactured export (_force_export) on battery_min_soc + SOC_MARGIN and DISCHARGE_SOC_FLOOR. Take the higher of battery_min_soc and, with 13075 at 0xAA, battery_reserved_soc_for_backup; the note names the reserve. ledger.NEEDS judges on soc alone (Live), so auto repeat would start a run that refuses at once: give it the floor. Raise CHECK_REVISIONS for forced discharge and export power limit, so kept runs are measured again.
<!-- SECTION:DESCRIPTION:END -->
