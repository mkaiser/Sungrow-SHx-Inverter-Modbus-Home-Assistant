---
id: T-217
title: Silent unit in scripts
status: Done
assignee:
  - '@claude'
created_date: '2026-12-20T09:40:49Z'
updated_date: '2026-12-20T10:14:33Z'
field_updated_at:
  status: '2026-12-20T10:14:33.012Z'
  assignee: '2026-12-20T10:14:33.012Z'
  content: '2026-12-20T10:14:33.012Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 93000
workflow_history:
  - at: '2026-12-20T09:40:50Z'
    status: Ready
  - at: '2026-12-20T10:14:33Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make the diagnosis scripts wait for the inverter after a unit nobody answers on, as the integration's setup does.

T-216 (Silent unit at setup) put the wait into the integration (custom_components/sungrow_modbus/subdevice_probe.py). The scripts in device-diagnosis/scripts/python (probe_asking.py, sungrow_capability_test.py, sungrow_managed_wallbox_test.py) still call battery.probe_units and wallbox.probe_units on the bare connection, so behind a Modbus proxy that holds the link (.wiki/wiki/concepts/contention.md) they can miss a pack or a wallbox.

Plan:
1. Move Prober into the library, without Home Assistant imports, and use it from both.
2. The scripts run on the pinned wheel, so it needs a release first (device-diagnosis/reference.md).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 CET: Prober moved into the library (src/sungrow_modbus/prober.py); the integration, probe_asking.py, sungrow_capability_test.py and sungrow_managed_wallbox_test.py probe through it. pack_units stays in the integration (route.py). Ships with 0.1.79, whose wheel the scripts pin. Tests: tests/test_prober.py, test_diagnosis_readings.py, test_wallbox_managed_test_cli.py. Not run against a real proxy from the scripts.
<!-- SECTION:NOTES:END -->
