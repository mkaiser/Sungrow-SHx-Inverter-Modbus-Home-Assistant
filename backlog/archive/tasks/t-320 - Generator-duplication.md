---
id: T-320
title: Generator duplication
status: Done
assignee: []
created_date: '2026-12-28T04:31:13Z'
updated_date: '2026-12-28T07:01:47Z'
field_updated_at:
  status: '2026-12-28T07:01:47.142Z'
  content: '2026-12-28T07:01:47.142Z'
labels:
  - tooling
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 177000
workflow_history:
  - at: '2026-12-28T04:31:13Z'
    status: Ready
  - at: '2026-12-28T07:01:47Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Remove what the generators in scripts/generate/ keep twice. Left from T-306 (Measured transport first), found in the code review of 2026-12-27, T-127 (Code review round), by reading: generate_devices_wanted.REPORTED_ROUTES and VERDICT_ROUTES beside document_transport.REPORTED_TRANSPORTS and generate_compatibility.MEASURED_CELLS (the wanted list joins routes with commas, so its names carry none: one table with both forms would do); the field-to-register lookup exists four times; version 1 is extracted three ways; five generators repeat the same --check/write main; the description tuples are listed in both descriptions.py and review_names.py. No output may change: make gen-check is the test.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 08:01 CET: done. Gate exit 0, 15150 passed, 1 skipped; make gen-check clean, no generated file changed. Route names in one table (document_transport: ReportedTransport.row, MEASURED_TRANSPORTS); addresses.fields_of behind five lookups; firmware_readings.version_1 for the two dump readers; generated.py for six mains; descriptions.py reads review_names' list. Kept apart: the build column and generate_seen_firmware read 2582 from the document's reading, not its dump (37 of 147 documents have it only there; reading the dump changed doc/firmware_support.md). probe_asking.py slices the table's first three fields, so the script is the same on the pinned wheel.
<!-- SECTION:NOTES:END -->
