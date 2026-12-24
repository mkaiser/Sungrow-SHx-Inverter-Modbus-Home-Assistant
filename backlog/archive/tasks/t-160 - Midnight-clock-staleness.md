---
id: T-160
title: Midnight clock staleness
status: Done
assignee:
  - '@claude'
created_date: '2026-12-05T20:59:25Z'
updated_date: '2026-12-24T12:07:47Z'
field_updated_at:
  status: '2026-12-24T12:07:47.985Z'
  content: '2026-12-24T12:07:47.985Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 46000
workflow_history:
  - at: '2026-12-24T12:07:47Z'
    from: Verify
    status: Done
requires:
  - "event: a midnight on hardware on the next release, with no clock offset reported"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make the readings check's midnight sentence allow for the age of the inverter clock it prints, so a clock read up to 600 s before the reset is not reported as an offset between the clocks.

Evidence: Omar's SH10T (#786, second reading, `.wiki/wiki/sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-summary.md`): "reset at 23:56 by the inverter's clock, where Home Assistant read 00:07", an eleven-minute difference that is the clock block's 600 s poll, not the clock.

Where: `_clock_said` and `CLOCK_DIFFERS_S` (120 s) in `src/sungrow_modbus/capability_test/plausibility.py`; `_inverter_time` already documents the staleness. Either carry the clock's read time and advance it to the poll, or name both clocks only past the clock tier's interval, or say how old the clock reading is.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-06: built. DailyResets (plausibility.py) notes each new clock reading with the time first seen and advances it to the poll judged; _daily_resets takes that clock. Test: test_a_clock_read_every_ten_minutes_is_not_an_offset (fails before, passes after). Awaiting a midnight on hardware.

2026-12-24 13:07 CET. Seen on hardware: at the house that showed the eleven minutes (sh10t-...-omar-...-winet-lan-2, read 2026-12-21), 10 midnights, the three printed resets at 00:04, 00:06 and 00:06 with no offset between the clocks; adelin's two midnights (read 2026-12-22) the same. Archived.
<!-- SECTION:NOTES:END -->
