---
id: T-282
title: One-shot serial word mask
status: Done
assignee: []
created_date: '2026-12-27T11:52:38Z'
updated_date: '2026-12-28T04:46:41Z'
field_updated_at:
  status: '2026-12-28T04:46:41.901Z'
  content: '2026-12-28T04:46:41.901Z'
labels:
  - diagnosis
  - agent
  - privacy
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 140000
workflow_history:
  - at: '2026-12-27T11:52:39Z'
    status: Ready
  - at: '2026-12-28T04:46:41Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make the one-shot diagnosis document mask a serial wherever its words appear in the dump, as the recording does.

The recording blanks any run of words spelling a known serial, in either byte order, and drops a reading whose text contains one (recording.mask_serial_words, masked_readings). diagnosis_document.assemble_document has the serial in hand but masks only the fixed block 4990-4999 and filters readings by field name; meter_from_dump and wallbox_from_dump likewise. No leak is known: nothing shows an inverter repeating its serial elsewhere in the dump bands. Run mask_serial_words over the dump in assemble_document and move both helpers to document_privacy.py; check that the committed documents assemble unchanged. Found in the code review of 2026-12-27, T-127 (Code review round).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 05:46 CET: done. The word mask moved to document_privacy and runs over the one-shot document's register dump, readings, meter and wallbox sections; tests/test_serial_words_everywhere.py. Gate: 15092 passed, the one failure a missing row in doc/development.md, fixed in its own commit. Committed documents cannot be re-assembled to check them.
<!-- SECTION:NOTES:END -->
