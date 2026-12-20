---
id: T-217
title: Silent unit in scripts
status: Ready
assignee: []
created_date: '2026-12-20T09:40:49Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make the diagnosis scripts wait for the inverter after a unit nobody answers on, as the integration's setup does.

T-216 (Silent unit at setup) put the wait into the integration (custom_components/sungrow_modbus/subdevice_probe.py). The scripts in device-diagnosis/scripts/python (probe_asking.py, sungrow_capability_test.py, sungrow_managed_wallbox_test.py) still call battery.probe_units and wallbox.probe_units on the bare connection, so behind a Modbus proxy that holds the link (.wiki/wiki/concepts/contention.md) they can miss a pack or a wallbox.

Plan:
1. Move Prober into the library, without Home Assistant imports, and use it from both.
2. The scripts run on the pinned wheel, so it needs a release first (device-diagnosis/reference.md).
<!-- SECTION:DESCRIPTION:END -->
