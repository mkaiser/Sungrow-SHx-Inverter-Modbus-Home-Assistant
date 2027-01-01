---
id: T-384
title: Night draw reads zero
status: Event
assignee: []
created_date: '2027-01-01T21:31:55Z'
updated_date: '2027-01-01T22:00:41Z'
field_updated_at:
  content: '2027-01-01T22:00:41.331Z'
labels:
  - integration
  - person
milestone: m-4
dependencies: []
priority: medium
ordinal: 224000
workflow_history:
  - at: '2027-01-01T21:31:56Z'
    status: Decision
requires:
  - "event: elektrinis (#843) reports whether stopping the inverter takes the 100 W away"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what *Inverter self consumption (estimated)* shows while the inverter produces nothing (#843).

elektrinis reads 0 W there at night while the grid delivers about 100 W more than they can explain and the inverter is 10 degrees warmer than the battery beside it, and took the 0 for a measurement. The sensor is PV + battery discharge - AC output (Derived.inverter_self_consumption, src/sungrow_modbus/hybrid_inverter/derived.py): in Standby all three read about 0 and the inverter's own draw is counted in the house load (wiki: concepts/inverter-self-consumption). Kept as a number there on the maintainer's call of 2026-11-21, before anybody misread it.
Options: (a) unknown while PV, battery and AC output are all about 0 (recommended: no reading is better than a wrong one; the 15-minute mean and the energy integral skip it, so the energy counter only stops rising); (b) keep the 0 and say in the entity's help and doc/integration_help.md that it does not see the night; (c) keep.
Also from #843: the YAML package's run/stop is the actions sungrow_modbus.stop_inverter and start_inverter now (doc/migration.md); the owner did not find them. Waits besides on the owner's answer whether stopping the inverter takes the 100 W away; the model is not known.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 23:00 CET: the maintainer defers it. Taken up again when elektrinis (#843) says whether stopping the inverter takes the 100 W away.
<!-- SECTION:NOTES:END -->
