---
id: T-384
title: Night draw reads zero
status: Done
assignee: []
created_date: '2027-01-01T21:31:55Z'
updated_date: '2027-01-01T23:29:08Z'
field_updated_at:
  content: '2027-01-01T23:29:08.612Z'
  status: '2027-01-01T23:29:08.612Z'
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
  - at: '2027-01-01T23:29:08Z'
    from: Event
    status: Done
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

2027-01-02 00:12 CET: gone through with the maintainer, still deferred, nothing built. Recommendation (a) made precise: unknown only while PV, battery and AC output are all about 0; a night on battery keeps its value, because the balance sees the inverter's own use there. Cost: blank for most of a winter night with an empty battery, hardly ever in summer. With (a) the energy counter still leaves the standby draw out, so the help of both sensors (doc/integration_help.md) should say so. The balance from meter and load (PV + battery + import - export - load) does not see the standby draw either, so going back to it is no way out. Reply draft for #843 is in tmp/replies.md, not posted when last read (2027-01-01 23:55 CET). Next: wait for the owner's answer there. Uncommitted from this session: this note and the one in T-383 (Cut wallbox version).

2027-01-02 00:29 CET: the maintainer takes it up again; (a) built. Unknown while PV, battery and AC output are each within 10 W of 0 (derived.IDLE_W), from the idle inverters among the committed diagnoses; the 15-minute average runs out instead of holding the evening's value (TimeWeightedAverage.nothing_to_read); help in doc/integration_help.md, decision in doc/architecture.md, wiki concept inverter-self-consumption. Tests fail without either half. make quick and make test exit 0 (17156 passed). The reply draft for #843 is for after the next push; the owner's stop test is theirs to report, nothing here waits on it.
<!-- SECTION:NOTES:END -->
