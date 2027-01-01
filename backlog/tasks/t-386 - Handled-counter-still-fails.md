---
id: T-386
title: Handled counter still fails
status: Ready
assignee: []
created_date: '2027-01-01T21:31:58Z'
labels:
  - diagnosis
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 226000
workflow_history:
  - at: '2027-01-01T21:31:59Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let the self-test say so when the integration already corrects a daily counter that stands still or runs ahead.

*Daily counters keep up with the totals* reads the inverter's own registers (DiagnosisRunner._async_observe_inverter, custom_components/sungrow_modbus/diagnosis.py; DailyKeepsUp, src/sungrow_modbus/capability_test/plausibility_checks.py), so at musialczyk's (#832) it fails for good although the entity has been right since grid_day.py counts the day from the total. The owner reported the failing test twice as the bug. To change: keep the verdict (the register is off), and add to its sentence and to the dashboard's label that Home Assistant's value is counted from the total there, where grid_day has taken that counter over.
<!-- SECTION:DESCRIPTION:END -->
