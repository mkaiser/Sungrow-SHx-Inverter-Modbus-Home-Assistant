---
id: T-369
title: Battery word family
status: Ready
assignee: []
created_date: '2027-01-01T03:31:59Z'
updated_date: '2027-01-01T08:59:30Z'
field_updated_at:
  content: '2027-01-01T08:59:30.378Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 218000
workflow_history:
  - at: '2027-01-01T03:32:01Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A diagnosis's battery word (`document_label.battery_word`) names a Sungrow pack from register 5639's capacity alone, while the power limit, the battery device's name and `doc/firmware_support.md` look only in the family the battery's firmware string (13280) names (`battery.power.family_of`).

So two committed documents are named `battery-sungrow` where the family would name an SBH250 (bleughb's 25.34 kWh, WS's SH25T), and a future SBR160 beside an SBR192 (35.2 kWh) would be named `battery-sbh350`. Passing the family in `battery_word` is one line, but `tests/test_document_filenames.py` holds every committed file name to its contents, and committed documents are never renamed.

Options:
1. Name by family from the next `diagnosis_document.SCHEMA`, and allow the old word for documents before it, as `RULES_OF_30` and `METER_RULE_OF_34` do in `tests/test_document_filenames.py` (devices-wanted's coverage then lists SBH250).
2. Leave the file name to the capacity alone, and say in `device-diagnosis/reference.md` (*The battery word*) that it can name an SBH for a sum of SBRs.

Found in the code review of Other devices (2027-01-01).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 09:59 CET: maintainer's decision: option 1. battery_word names the pack by the family 13280 names from the next diagnosis_document.SCHEMA; tests/test_document_filenames.py allows the capacity-only word for documents before it (like RULES_OF_30 and METER_RULE_OF_34); committed documents keep their names; reference.md (The battery word) says so; make gen for devices-wanted's coverage.
<!-- SECTION:NOTES:END -->
