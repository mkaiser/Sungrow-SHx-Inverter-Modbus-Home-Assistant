---
id: T-344
title: SG iHM allowed tests
status: Done
assignee: []
created_date: '2026-12-30T12:05:58Z'
updated_date: '2026-12-30T19:17:27Z'
field_updated_at:
  status: '2026-12-30T19:17:27.492Z'
  content: '2026-12-30T19:04:57.624Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 195000
workflow_history:
  - at: '2026-12-30T12:05:59Z'
    status: Ready
  - at: '2026-12-30T19:00:58Z'
    from: Ready
    status: WIP
  - at: '2026-12-30T19:17:27Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The dashboard's *Allowed tests* (Diagnosis tab, Settings) has no switches for a string inverter or an iHomeManager: `diagnosis_settings.parts()` gives an SG no TESTS and an iHM (DIAGNOSIS_ONLY_KINDS) nothing at all. Their tests that are off by default are reached only through *Configure*: the SG's stop and start (capability_test_sg_start_stop, SG_CAPABILITY_TEST_OPTIONS) and the iHomeManager's forced charge and discharge (IHM_CAPABILITY_TEST_OPTIONS). So the tests card's box from T-343 (Switched-off tests shown) does not name them, and the finished notice cannot either.

Give both kinds a tests part, with the same keys and defaults as their options (const.py), and let `switched_off` list theirs. Decide which are *experimental* (the iHM charger: no unit has run it yet, device-diagnosis/devices-wanted.md). Then devices-wanted.md lines on *Configure* for the iHM and the SG (the iHomeManager's and the SG's sections) name the dashboard first, as T-343 (Switched-off tests shown) did for the clock. Tests: the settings view and the results view of an SG and an iHM entry; texts in en and de through scripts/generate/descriptions.py.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 20:04 CET: diagnosis_settings.parts gives an SG its SG_CAPABILITY_TEST_OPTIONS and an iHomeManager its IHM_CAPABILITY_TEST_OPTIONS (with its Configure answers, reporter and comment); a Logger and a microinverter still nothing. step_of names the ihomemanager page; RUN_OPTIONS holds both, so saving never reloads. Experimental: only the iHM charger (no unit has run it; off by default), label prefixed in en and de. devices-wanted.md's iHM and SG sections name the dashboard first. Tests in test_websocket.py.
<!-- SECTION:NOTES:END -->
