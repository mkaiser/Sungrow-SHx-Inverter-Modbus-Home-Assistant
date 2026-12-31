---
id: T-355
title: Forced discharge settling
status: Verify
assignee: []
created_date: '2026-12-31T13:41:48Z'
updated_date: '2026-12-31T22:52:22Z'
field_updated_at:
  content: '2026-12-31T22:52:22.172Z'
  status: '2026-12-31T22:52:22.172Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
requires:
  - 'event: an extended run on the MG6RL (#786) with 1.2.0b1 or later'
priority: medium
type: enhancement
ordinal: 206000
workflow_history:
  - at: '2026-12-31T13:41:49Z'
    status: Ready
  - at: '2026-12-31T22:52:22Z'
    from: Ready
    status: Verify
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Judge the forced discharge by a clear change of direction, or read longer, when the battery is still settling at the last reading. An MG6RL (#786, AndreSteynPersonal's second extended run, anon-985102) went from charging 537 W to discharging 758 W under a 1000 W forced discharge, export up about 1 kW, and the check read INCONCLUSIVE. Changes how the test judges: a minor release (1.2.0), with the revision bump in coverage.CHECK_REVISIONS. Check against the run file first (T-061 (Ingest new diagnoses) brings it in).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 16:05 CET: measured in mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3.json (run 2, 07:38 UTC): forced discharge at 1000 W, battery before -537 W (charging), during 758 W, after -245 W; verdict could not tell, 'the input drifted across the measurement'. The after value had not come back to before (still settling, PV 5518 W), so the drift test fired on a clear sign change. Next: read effects_bracket.py's drift rule and decide whether a sign change of more than the tolerance during, with after between before and during, is a confirmation.

2026-12-31 23:52 CET: written, with tests that replay the published readings. A forced power within 25 % of its command and 300 W (LANDING_CLEAR_W) or three times the noise above both neighbours is confirmed ahead of drift; forced charge is at revision 8, discharge at 9. The MG6RL's run (-537, 758, -245 W at 1000 W) confirms. Published SH-RT, SH-RS and SH-T runs show the same loss. Left as drift on purpose: a landing below both neighbours, and one that stays after the command ended. Next: the MG6RL owner's extended run on 1.2.0b1.
<!-- SECTION:NOTES:END -->
