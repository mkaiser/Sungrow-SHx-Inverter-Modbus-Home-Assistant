---
id: T-298
title: Lost reads at setup
status: Decision
assignee: []
created_date: '2026-12-27T12:56:28Z'
labels:
  - integration
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 154000
workflow_history:
  - at: '2026-12-27T12:56:29Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how three setup decisions that one lost read makes for good are rechecked.

Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.
- entry_subdevices.py (about 108-112): battery_has_cells, battery_modules and energybridge_channel_2 are decided from the first refresh. SungrowBattery.has_cell_data is False when the cell block's read was lost, and the pack coordinator never rechecks (the inverter's capabilities are re-probed each poll and reload on growth). One lost read at a restart leaves the cell and module entities out until the next reload.
- silent_units.py (about 88-105): one lost read at a pack, wallbox or EnergyBridge unit while the inverter answers is stored in entry data as silence until 'Look for new devices', where the registry has no device there yet. battery.probe_units has no retry.
- __init__._async_drop_unused_corrections deletes the correction sensors' registry rows when runtime.corrects is false; for a generator on channel 2 that depends on Capability.METER_CHANNEL_2, which _with_owned_channel_2 leaves out when the channel's reading is None, a lost read. So a lost read removes entities the owner asked for, against the function's docstring; _async_remove_replaced_twins carries the guard, this does not. Likely fix: gate the drop on the owner's options alone.

Options for the first two: (a) recheck after each poll and reload on growth, as the inverter path does; (b) retry once after a pause before deciding or recording; (c) record silence only when two setups agree; (d) keep and say so in doc/architecture.md.
<!-- SECTION:DESCRIPTION:END -->
