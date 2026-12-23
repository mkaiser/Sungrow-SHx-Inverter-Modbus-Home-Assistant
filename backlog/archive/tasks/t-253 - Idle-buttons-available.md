---
id: T-253
title: Idle buttons available
status: Done
assignee:
  - '@claude'
created_date: '2026-12-23T20:52:22Z'
updated_date: '2026-12-23T22:10:39Z'
field_updated_at:
  status: '2026-12-23T22:10:39.737Z'
  assignee: '2026-12-23T21:55:17.336Z'
  content: '2026-12-23T22:10:39.737Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 115000
workflow_history:
  - at: '2026-12-23T20:52:22Z'
    status: Ready
  - at: '2026-12-23T21:55:17Z'
    from: Ready
    status: WIP
  - at: '2026-12-23T22:10:39Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep the diagnosis buttons available when idle: Diagnosis: stop (and Diagnosis: start, Clear capability test history during a run) use available to grey themselves out, and Home Assistant's health dialog then counts an idle stop button as an unavailable entity and says the integration has a problem (Korsberg, #786, 2026-12-23 18:19 UTC; source page sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-2-summary). Unavailable means the device cannot be reached; refuse a press with nothing to do through a translated ServiceValidationError instead, in diagnosis_entities.py (DiagnosisStartButton, DiagnosisStopButton, ClearCapabilityTestHistoryButton) and site_diagnosis.py's stop button, and update the tests that assert the unavailable state.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-23 22:10 UTC: done. The six diagnosis buttons (inverter start/stop/clear x2, site start/stop) stay available; a press with nothing to do is refused with diagnosis_already_running, nothing_to_stop, site_nothing_to_stop or clear_while_running. The dashboard's run card greys Start and Clear from sensor.diagnosis_step (layout revision 20). Gate green.
<!-- SECTION:NOTES:END -->
