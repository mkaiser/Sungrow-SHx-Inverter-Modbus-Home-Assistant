---
id: T-167
title: Forced discharge at reserve
status: Verify
assignee: []
created_date: '2026-12-10T07:51:27Z'
updated_date: '2026-12-10T08:34:10Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 52000
requires:
  - "event: a forced discharge check with the battery at its reserve on the next release (Mike Grant or firetribe)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Do not judge a forced discharge while the battery is at its backup reserve with backup mode on.

Evidence: .wiki/wiki/entities/register-13100.md. At the reserve five runs at two houses read 0 W, above it the same inverters gave 1250 W. The verdict, nothing measurable happened, is kept as settled, so the check is never asked again.

Where: src/sungrow_modbus/capability_test/effects.py gates the forced discharge and the manufactured export (_force_export) on battery_min_soc + SOC_MARGIN and DISCHARGE_SOC_FLOOR. Take the higher of battery_min_soc and, with 13075 at 0xAA, battery_reserved_soc_for_backup; the note names the reserve. ledger.NEEDS judges on soc alone (Live), so auto repeat would start a run that refuses at once: give it the floor. Raise CHECK_REVISIONS for forced discharge and export power limit, so kept runs are measured again.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-10: built. discharge_floor (procedure.py) is the higher of 13059 and, with 13075 at 0xAA, 13100; the forced discharge, the manufactured export and auto repeat's needs (Live.floor) use it. Only the forced discharge goes to revision 3: at the reserve the export check never judged, it skipped for want of export. ledger.fold now lets only the newest outdated revision speak, or the raise would have brought back BiergitKraft's retired revision 1 verdict. Live verification: a run at Mike Grant's or firetribe's with the battery at its reserve notes it and settles nothing.
<!-- SECTION:NOTES:END -->
