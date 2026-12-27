---
id: T-300
title: Options flow double work
status: Done
assignee: []
created_date: '2026-12-27T12:56:31Z'
updated_date: '2026-12-28T05:50:32Z'
field_updated_at:
  status: '2026-12-28T05:50:32.533Z'
  content: '2026-12-28T05:50:32.533Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 156000
workflow_history:
  - at: '2026-12-27T12:56:32Z'
    status: Ready
  - at: '2026-12-28T05:50:32Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Small things in the options flow. Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.
- options_flow_ids.py (about 293-314 and 168-186): async_update_entry changes the data (listener, reload), then async_create_entry changes the options (listener again): two setups back to back, two rounds of probes on a device with few sessions. Write data and options in one async_update_entry.
- options_flow_ids.py (about 158-181): the legacy slot is measured again at confirm and stored, while the plan in self._switch was made with the earlier measurement; a second measurement of None stores CONF_LEGACY_SLOT None beside ENTITY_IDS_MIGRATE after the renames ran. Keep the slot the plan was made with.
- options_flow_page.py (about 540): the page reads 6100 over Modbus at every opening, also while a diagnosis or capability test holds the link, though the coordinator holds the route measured at setup. Use it, or correct entry_setup.async_route's 'once, at setup'.
- __init__.py (about 371-375) asks for an EnergyBridge at unit 3 whenever wallbox is None, also where a wallbox answered at unit 3 and was left to its own entry; doc/architecture.md says it is asked only where no wallbox answered there. One wasted read. doc/architecture.md states what the code does now; left: fix the condition.
- entry_kinds.async_setup_site connects the same dispatcher signal twice.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 06:50 CET: done, all five. Data and options are written in one update (measured before: two setups for one promotion with a changed poll interval; the new test fails on the old code). A confirmed id switch stores the slot its plan was made for. The options page words the route setup measured and reads 6100 only where setup got none; a route that changes while the entry runs shows after the next setup. No EnergyBridge is asked for where a wallbox answered at unit 3 (async_wallbox returns that unit). A Site connects the signal once. Full gate: 15123 passed, 1 failed, a test that set 6100's answer after setup; rewritten to set it before, it passes with its file; make quick exit 0. The next full gate covers it again.
<!-- SECTION:NOTES:END -->
