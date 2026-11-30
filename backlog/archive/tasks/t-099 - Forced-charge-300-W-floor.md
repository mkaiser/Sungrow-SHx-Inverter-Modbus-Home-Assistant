---
id: T-099
title: Forced-charge 300 W floor
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-11-30T19:14:00Z'
labels:
  - capability-test
  - agent
milestone: m-4
dependencies: []
ordinal: 8000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the forced-charge window's 300 W floor should follow the battery's headroom (`src/sungrow_modbus/capability_test/effects.py`).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-11-30 20:15 CET: decided and built. The floor stays a fixed WINDOW_START_W, not the headroom under battery_ceiling: that is an estimate (2835 W at mkaiser, where a window charged at 4499 W), and set too high it would turn a battery at its real limit into a NO_EFFECT that is never asked again. Instead _verdict now checks the rise over before first, so a clear rise confirms even over a battery already charging; only a non-rise meets the floor and stays not measured. Test: test_a_clear_rise_confirms_a_battery_already_charging (red before, green after). Wiki: capability-test, Timed windows.
<!-- SECTION:NOTES:END -->
