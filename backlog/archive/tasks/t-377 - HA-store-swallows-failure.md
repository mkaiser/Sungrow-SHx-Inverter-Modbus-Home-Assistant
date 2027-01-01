---
id: T-377
title: HA store swallows failure
status: Done
assignee: []
created_date: '2027-01-01T11:37:17Z'
updated_date: '2027-01-01T12:35:29Z'
field_updated_at:
  status: '2027-01-01T12:35:29.647Z'
  content: '2027-01-01T12:35:29.647Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 226000
workflow_history:
  - at: '2027-01-01T11:37:20Z'
    status: Ready
  - at: '2027-01-01T12:35:29Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make a failed snapshot save in Home Assistant stop the capability test's writes, as the library expects, instead of being logged and ignored by core's Store.

Found while building T-374 (Store failure label): the inverter's, documented and wallbox drivers save their snapshot with homeassistant.helpers.storage.Store.async_save, whose _async_handle_write_data catches WriteError (what write_utf8_file raises for an OSError such as a full disk) and SerializationError, logs 'Error writing config for ...' and returns. So keep() returns normally, the engine believes the snapshot is on disk and writes on: the snapshot rule (.wiki/wiki/concepts/capability-test-restore.md) does not hold in Home Assistant for a disk error (only an OSError from os.makedirs before the write reaches the engine). Also async_save only schedules the write while core is stopping. Options to weigh: write the snapshot through our own executor job with write_utf8_file_atomic (raises), or load it back and compare after the save. Read from core's source (helpers/storage.py, util/file.py, helpers/json.py); not seen on hardware.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 13:35 CET: built as a read-back after the save, not a write of our own: it also catches the save core only schedules while stopping, and a file system that lies less than an exception would show (custom_components/sungrow_modbus/snapshot_save.py), in the inverter's, the documented and both wallbox runs. Tests fail without the read-back (tests/test_snapshot_save.py).
<!-- SECTION:NOTES:END -->
