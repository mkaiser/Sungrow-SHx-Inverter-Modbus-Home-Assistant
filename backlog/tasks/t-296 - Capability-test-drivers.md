---
id: T-296
title: Capability test drivers
status: Ready
assignee: []
created_date: '2026-12-27T12:46:16Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 155000
workflow_history:
  - at: '2026-12-27T12:46:17Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Bring the three Home Assistant capability-test drivers (inverter, documented, wallbox) to one behaviour and one copy of what they share.

Found in the code review of 2026-12-27, T-127 (Code review round).
- Leftover narrowing: the inverter's driver narrows the stored snapshot after each restore; documented_capability_test.py keeps the whole leftover on code 5, and wallbox_capability_test.py never narrows, so its repair lists settings that are already back.
- diagnosis._async_warn_wallbox_leftover: on an inverter entry no leftover can exist, and on a wallbox entry it repeats entry_kinds.py's repair with a contradicting sentence ('next run puts them back first' against 'See Repairs'); the module docstrings of wallbox_capability_test.py and wallbox_diagnosis.py omit the repair. Verify, then delete it and its two calls.
- wallbox_capability_test.py and repairs.py handle wct.ENABLED in touched, which no current run produces (the library only reads 21211); only a leftover saved by an older version carries it. Decide with the maintainer whether such a leftover is still served.
- The ledger loaders (same cutoffs three times), the offer and lapse of a download (diagnosis.py, wallbox_diagnosis.py, device_diagnosis.py), DevicePort against EntryWallboxPort.
- English text inside translated repairs and notifications: repairs.py's 'start_stop: the inverter may still be stopped' (also said of an iHomeManager), device_diagnosis.py's summaries, two state messages in capability_test.py.
- The frontend files the reviewer did not read beyond grep: energy-setup.js, flow.js, history.js, site.js, tabs.js and most of lock.js, modes.js, update.js, sungrow-modbus.js.
<!-- SECTION:DESCRIPTION:END -->
