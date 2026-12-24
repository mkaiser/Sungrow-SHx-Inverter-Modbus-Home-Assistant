---
id: T-254
title: Meterless self consumption
status: Ready
assignee: []
created_date: '2026-12-24T09:48:33Z'
updated_date: '2026-12-24T12:07:49Z'
field_updated_at:
  content: '2026-12-24T12:07:49.308Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 114000
workflow_history:
  - at: '2026-12-24T09:48:34Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Compute the inverter's self consumption as PV + battery minus its own AC output (13034), so it holds on an inverter without a meter (#820).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-24 CET: #820, an SH6.0RT-V112 beside an SH10RT, no battery and no meter of its own: inverter_self_consumption (Derived.inverter_self_consumption) showed its whole PV power, because export and load are the meter's. Test b on the maintainer's SH10RT (wiki: mkaiser-self-consumption-balance-2026-12-24): PV + battery - AC output matched the current balance, medians 200 W and 198 W, the battery idle. Still to measure: a moving battery and Standby at night, then change the formula and its docstring, and the energy integral with it. Asked the owner for the SH6.0RT entry's diagnostics (draft in tmp/replies.md).

2026-12-24 10:50 CET: measurement in the worktree, uncommitted (.wiki/raw/mkaiser-self-consumption-balance-2026-12-24.md, its source page). Next: a moving battery and Standby, then change Derived.inverter_self_consumption.

2026-12-24 11:05 CET: measurement committed in 4ab0b9e (not pushed). Next: sample with the battery charging or discharging and at night in Standby (.testdata/selfcons_b.py-style read every 5 s), then change the formula; reply draft to #820 in tmp/replies.md asks for the SH6.0RT's diagnostics.

2026-12-24 13:07 CET. #820 has a diagnostics file attached in its first post; look there for the SH6.0RT's own readings before asking the owner for another.
<!-- SECTION:NOTES:END -->
