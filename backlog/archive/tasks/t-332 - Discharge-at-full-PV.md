---
id: T-332
title: Discharge at full PV
status: Done
assignee: []
created_date: '2026-12-29T07:43:18Z'
updated_date: '2026-12-30T18:48:46Z'
field_updated_at:
  status: '2026-12-30T18:48:46.736Z'
  content: '2026-12-30T18:42:11.167Z'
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
  - at: '2026-12-30T18:37:54Z'
    from: Ready
    status: WIP
  - at: '2026-12-30T18:48:46Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Stop the capability test calling a scale fault on a forced charge or discharge that something else held back.

From bigz2012's SH10RS on P073 (wiki source page sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary, #786): 1250 W of discharge asked, 174.5 W measured, with 10 kW of PV on a 10 kW inverter. Judged 'off by a decade', outcome 4, and the document's features list calls forced charge and discharge 'wrong scale', which the owner reads on the dashboard. The same machine gave 1256 W on P067 with 3.5 kW of PV.
- _decade (capability_test/effects_bracket.py) rounds to the nearest power of ten, so 0.14 of the command counts as a tenth. Weigh a tolerance around the decade, as the readback's judge has it (verdicts.py).
- Before a forced discharge, compare PV with the inverter's rating (register 5001): without room for the command, skip it with a note, as the EMS heartbeat check is skipped on a charging battery.
- A true decade (125 W for 1250 W) with room on the AC side must stay a finding; tests/test_capability_test_judging.py holds that today. Look at the other committed off-by-a-decade effects with the new rule (doc/firmware_support.md, Behaviour: forced discharge).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 19:42 CET: DECADE_TOLERANCE = EFFECT_TOLERANCE (0.25, was 0.35), so 174.5 W of 1250 W is no tenth while 125 W stays one; _no_room_for (effects.py) skips a forced discharge with a note where pv_w + the command exceeds inverter_rated_output (5001). Committed decade verdicts re-judged: only bigz2012's changes; jusmop's 10 W and GalKar's export 106.5 W stay. Tests in test_capability_test_judging.py and test_capability_test_run.py.
<!-- SECTION:NOTES:END -->
