---
id: T-380
title: Stuck direct consumption
status: Ready
assignee: []
created_date: '2027-01-01T19:15:22Z'
updated_date: '2027-01-01T19:15:51Z'
field_updated_at:
  content: '2027-01-01T19:15:51.760Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 220000
workflow_history:
  - at: '2027-01-01T19:15:23Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Count the day's direct consumption (input 13017) from its total where the register stands still, as grid_day.py does for 13036 and 13045.

An SH8.0RT-20 on 01011.95.14 through a WiNet-S (#786) keeps it at 2.5 kWh over three midnights while the total (13018-13019) rises; the other daily counters but 13036 reset there. T-229 (Stuck daily counters) covers import and export only. Only the sensor Daily direct energy consumption shows it: daily consumption is computed without it.

How: add the pair to GRID_COUNTERS in src/sungrow_modbus/hybrid_inverter/grid_day.py, show it through SungrowInverter.shown, and carry it in tests/test_grid_day.py; a file kept by an earlier version has to load.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 20:15 CET: the only house of those whose plausibility checks watched a midnight where this counter did not reset; every other one zeroed it.
<!-- SECTION:NOTES:END -->
