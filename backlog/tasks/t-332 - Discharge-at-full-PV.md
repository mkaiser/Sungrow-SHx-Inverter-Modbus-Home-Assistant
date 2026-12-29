---
id: T-332
title: Discharge at full PV
status: Ready
assignee: []
created_date: '2026-12-29T07:43:18Z'
updated_date: '2026-12-29T07:43:38Z'
field_updated_at:
  content: '2026-12-29T07:43:38.259Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 183000
workflow_history:
  - at: '2026-12-29T07:43:18Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Stop the capability test calling a scale fault on a forced charge or discharge that something else held back.

From bigz2012's SH10RS on P073 (wiki source page sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary, #786): 1250 W of discharge asked, 174.5 W measured, with 10 kW of PV on a 10 kW inverter. Judged 'off by a decade', outcome 4, and the document's features list calls forced charge and discharge 'wrong scale', which the owner reads on the dashboard. The same machine gave 1256 W on P067 with 3.5 kW of PV.
- _decade (capability_test/effects_bracket.py) rounds to the nearest power of ten, so 0.14 of the command counts as a tenth. Weigh a tolerance around the decade, as the readback's judge has it (verdicts.py).
- Before a forced discharge, compare PV with the inverter's rating (register 5001): without room for the command, skip it with a note, as the EMS heartbeat check is skipped on a charging battery.
- A true decade (125 W for 1250 W) with room on the AC side must stay a finding; tests/test_capability_test_judging.py holds that today. Look at the other committed off-by-a-decade effects with the new rule (doc/firmware_support.md, Behaviour: forced discharge).
<!-- SECTION:DESCRIPTION:END -->
