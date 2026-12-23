---
id: T-253
title: Idle buttons available
status: Ready
assignee: []
created_date: '2026-12-23T20:52:22Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep the diagnosis buttons available when idle: Diagnosis: stop (and Diagnosis: start, Clear capability test history during a run) use available to grey themselves out, and Home Assistant's health dialog then counts an idle stop button as an unavailable entity and says the integration has a problem (Korsberg, #786, 2026-12-23 18:19 UTC; source page sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-2-summary). Unavailable means the device cannot be reached; refuse a press with nothing to do through a translated ServiceValidationError instead, in diagnosis_entities.py (DiagnosisStartButton, DiagnosisStopButton, ClearCapabilityTestHistoryButton) and site_diagnosis.py's stop button, and update the tests that assert the unavailable state.
<!-- SECTION:DESCRIPTION:END -->
