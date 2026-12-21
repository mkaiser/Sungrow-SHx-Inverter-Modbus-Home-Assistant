---
id: T-232
title: Absent settings readable
status: Ready
assignee: []
created_date: '2026-12-21T10:28:21Z'
updated_date: '2026-12-21T10:34:40Z'
field_updated_at:
  content: '2026-12-21T10:34:40.191Z'
labels:
  - diagnosis
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 96000
workflow_history:
  - at: '2026-12-21T10:28:21Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A diagnosis must not list a setting as readable when its registers answer 0xFFFF, the inverter's word for not there.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: from oliver-graf's SH25T over RS485: battery_start_power reads 'readable' although 33149 and 33150 answer 0xFFFF. features.py _readable: the decoded value is None, then _dumped takes any word in the raw dump as an answer. Proposed: a word of all ones does not count. Mind that doc/firmware_support.md is generated from the documents, so run make gen.
<!-- SECTION:NOTES:END -->
