---
id: T-355
title: Forced discharge settling
status: Ready
assignee: []
created_date: '2026-12-31T13:41:48Z'
updated_date: '2026-12-31T15:05:44Z'
field_updated_at:
  content: '2026-12-31T15:05:44.119Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: medium
type: enhancement
ordinal: 206000
workflow_history:
  - at: '2026-12-31T13:41:49Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Judge the forced discharge by a clear change of direction, or read longer, when the battery is still settling at the last reading. An MG6RL (#786, AndreSteynPersonal's second extended run, anon-985102) went from charging 537 W to discharging 758 W under a 1000 W forced discharge, export up about 1 kW, and the check read INCONCLUSIVE. Changes how the test judges: a minor release (1.2.0), with the revision bump in coverage.CHECK_REVISIONS. Check against the run file first (T-061 (Ingest new diagnoses) brings it in).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 16:05 CET: measured in mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3.json (run 2, 07:38 UTC): forced discharge at 1000 W, battery before -537 W (charging), during 758 W, after -245 W; verdict could not tell, 'the input drifted across the measurement'. The after value had not come back to before (still settling, PV 5518 W), so the drift test fired on a clear sign change. Next: read effects_bracket.py's drift rule and decide whether a sign change of more than the tolerance during, with after between before and during, is a confirmation.
<!-- SECTION:NOTES:END -->
