---
id: T-296
title: Capability test drivers
status: Done
assignee: []
created_date: '2026-12-27T12:46:16Z'
updated_date: '2026-12-28T05:36:50Z'
field_updated_at:
  status: '2026-12-28T05:36:50.687Z'
  content: '2026-12-28T05:36:50.687Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 155000
workflow_history:
  - at: '2026-12-27T12:46:17Z'
    status: Ready
  - at: '2026-12-28T05:36:50Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Bring the three Home Assistant capability-test drivers (inverter, documented, wallbox) to one behaviour and one copy of what they share.

Found in the code review of 2026-12-27, T-127 (Code review round).
- Leftover narrowing: the inverter's driver narrows the stored snapshot after each restore; documented_capability_test.py keeps the whole leftover on code 5, and wallbox_capability_test.py never narrows, so its repair lists settings that are already back.
- diagnosis._async_warn_wallbox_leftover: on an inverter entry no leftover can exist, and on a wallbox entry it repeats entry_kinds.py's repair with a contradicting sentence ('next run puts them back first' against 'See Repairs'); the module docstrings of wallbox_capability_test.py and wallbox_diagnosis.py omit the repair. Verify, then delete it and its two calls.
- wallbox_capability_test.py and repairs.py handle wct.ENABLED in touched, which no current run produces (the library only reads 21211); only a leftover saved by an older version carries it. Whether such a leftover is still served is decided in T-291 (Capability test leftovers).
- The ledger loaders (same cutoffs three times), the offer and lapse of a download (diagnosis.py, wallbox_diagnosis.py, device_diagnosis.py), DevicePort against EntryWallboxPort.
- English text inside translated repairs and notifications: repairs.py's 'start_stop: the inverter may still be stopped' (also said of an iHomeManager), device_diagnosis.py's summaries, two state messages in capability_test.py.
- The frontend files the reviewer did not read beyond grep: energy-setup.js, flow.js, history.js, site.js, tabs.js and most of lock.js, modes.js, update.js, sungrow-modbus.js.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 06:36 CET: done but for two bullets. Done: (1) the documented driver keeps what a leftover's restore could not put back; the wallbox driver records which touched registers a restore put back and its repair lists the rest (the touched list stays whole: the restore's order depends on it). (2) verified that only a wallbox entry may write (consented), then deleted the warning and its two calls; the two module docstrings name the repair. (4) kept_firmware.kept_runs and download.async_offer_text / lapsed_text replace three copies each; DevicePort and EntryWallboxPort stay apart, they share a three-line read and serve two library interfaces. (5) the device summaries and the repair's stop line are texts, EN and DE; the two state messages in capability_test.py stay English: they are exception messages shown behind the exception's class name, like every other error there. Not done: (3) wct.ENABLED in touched waits on the maintainer's word (item 6 of T-291 (Capability test leftovers)). (6) the frontend files are now a unit of their own in backlog/recurring/review-code.md, never executed, so the next code review round takes them first. Gate: exit 0, 15120 passed.
<!-- SECTION:NOTES:END -->
