---
id: T-159
title: Busy-dongle availability
status: Ready
assignee: []
created_date: '2026-12-05T20:59:24Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
ordinal: 45000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep an entity available on its last value when its block got an answer that settles nothing (0x04/0x06 through a busy dongle), for a bounded time, instead of taking it unavailable on one refusal.

Evidence: Omar's SH10T on P041 through a WiNet-S2 shared with iHomeManager and evcc (#786, second reading, `.wiki/wiki/sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-summary.md`). Every control on the control dashboard but the forced-charging window reads `fast_holding`; the log has that block refused with 0x04 at 12:22:04 and 12:23:42 local, the screenshot of every control unavailable at 12:24:46. With the entry's polling held off no block came and went.

Where: `_async_update_components` (`src/sungrow_modbus/hybrid_inverter/device.py`) puts the component in `UpdateReport.failed`; `available` (`custom_components/sungrow_modbus/entity.py`) is False while it is there, though the value is kept and the log says so. `model.SETTLES_NOTHING` already says such an answer settles nothing. A short retry is not a retry (wiki: contention), so the fix is availability, not a re-read.

To decide: the bound (a number of polls of the tier, or an age, e.g. twice the tier interval), whether the transition warning should wait for the same bound, and whether a real refusal (0x02) or a lost connection still takes the entity away at once (it should). Tests: a fixture raising the real `ServerDeviceFailureError`.
<!-- SECTION:DESCRIPTION:END -->
