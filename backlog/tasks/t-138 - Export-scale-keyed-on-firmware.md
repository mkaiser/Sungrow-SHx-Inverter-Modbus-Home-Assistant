---
id: T-138
title: Export scale key
status: Blocked
assignee: []
created_date: '2026-12-01T06:24:00Z'
updated_date: '2026-12-01T06:28:00Z'
labels:
  - integration
  - agent
milestone: m-1
dependencies: []
ordinal: 44000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what the stored 13074 write scale is keyed on, and what happens while the firmware is unread.

Found by T-127 (Code review round), unit Integration: entities. custom_components/sungrow_modbus/number.py _stored_write_scale keys the stored factor (CONF_EXPORT_WRITE_SCALE) on device.firmware, register 2582 only; the x10 behaviour follows the B001 strings in 13250 (wiki: register-13074, firmware-gating: the two strings move independently), so an update that changes only 13250 keeps the old factor and nothing probes again. While 2582 is unread (None) the stored factor is used without comparison, and a probe taken then stores firmware None, which is adopted for whatever firmware is read next. Either path writes a real house's export limit a decade off.

Options:
1. Key on both strings; neither use nor store a factor while either is unread (refuse the write with a translated message, or probe without storing). Every existing entry probes once more after the update.
2. Key on both strings, keep using a stored factor while unread.
3. As now.
<!-- SECTION:DESCRIPTION:END -->
