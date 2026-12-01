---
id: T-138
title: Export scale key
status: Done
assignee: []
created_date: '2026-12-01T06:24:00Z'
updated_date: '2026-12-01T11:04:00Z'
labels:
  - integration
  - agent
milestone: m-0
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

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: store the factor with both firmware strings (2582 and 13250); a change in either probes again, so every existing entry probes once more after the update. While either string is unread, a write to the export limit is refused with a translated 'the firmware has not been read yet, try again in a moment': never written at a guessed factor, never stored against None. The 'stored before the firmware was recorded' adoption goes with it.

2026-12-01: built. The factor is stored with [2582, 13250] (CONF_EXPORT_WRITE_SCALE_FIRMWARE, now a list); a change in either, or no stored strings, measures again; while either string is unread the export limit refuses with exceptions.firmware_not_read_yet and writes nothing. The diagnosis document carries the export_scale block only when both strings match. Tests: tests/test_export_limit_entity.py (13250 alone re-probes, unread refuses, stored-without-firmware re-probes, probe stores both).
<!-- SECTION:NOTES:END -->
