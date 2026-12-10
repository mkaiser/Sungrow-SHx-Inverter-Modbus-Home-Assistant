---
id: T-174
title: iHomeManager protocol label
status: Done
assignee: []
created_date: '2026-12-10T20:05:28Z'
updated_date: '2026-12-10T20:30:37Z'
labels:
  - ihomemanager
  - agent
milestone: m-0
dependencies: []
ordinal: 59000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Name an iHomeManager by its protocol number "AW0", not "0", when it is found.

Evidence: the download posted to #786 on 2026-12-10 (.wiki/wiki/sources/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-summary.md) is named "iHomeManager (protocol 0)" while 8001 reads "AW0". async_identify_unit_247_on (src/sungrow_modbus/discovery.py) joins 8001-8002 high word first, and words_text stops at the NUL in 0x3000. The map reads them low word first since 8bea43b.

Fix: words_text(reversed(raw), "utf-8") there, and 0x3000 0x4157 in tests/test_discovery_identity.py, whose fake sends an invented "V1.0" high word first. Decide whether the protocol number belongs in the name at all: it is "AW0" on every unit by the document. Entries already added keep the title they have.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-10: fixed; both test fakes send 0x3000 0x4157. The protocol number stays in the name.
<!-- SECTION:NOTES:END -->
