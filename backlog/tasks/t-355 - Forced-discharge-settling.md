---
id: T-355
title: Forced discharge settling
status: Ready
assignee: []
created_date: '2026-12-31T13:41:48Z'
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
