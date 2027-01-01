---
id: T-376
title: Dead KeyError catch
status: Done
assignee: []
created_date: '2027-01-01T06:11:31Z'
updated_date: '2027-01-01T12:35:29Z'
field_updated_at:
  content: '2027-01-01T12:35:29.189Z'
  status: '2027-01-01T12:35:29.189Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 225000
workflow_history:
  - at: '2027-01-01T06:11:35Z'
    status: Ready
  - at: '2027-01-01T12:35:29Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Drop KeyError from the two except clauses in src/sungrow_modbus/document_sections.py (_published_fields and the battery pack section), which every library device's field() can only raise as AttributeError.

Found by the tests review (tests 2/4): the only KeyError came from a test fake in tests/test_diagnosis_api.py, now raising AttributeError like device.Device.field and SungrowInverter.field do. No FieldSource in src/ or custom_components/ raises KeyError from field(), so the catch is dead and widens what is silently skipped (a KeyError from a real bug inside a component would be swallowed as a missing field). Change: except AttributeError alone; tests/test_diagnosis_api.py's readings and battery-pack tests cover both paths.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 12:54 CET: housekeeping: moved to Next, startable now and small; low priority stays.

2027-01-01 13:35 CET: done: AttributeError alone in both clauses; tests/test_diagnosis_api.py green.
<!-- SECTION:NOTES:END -->
