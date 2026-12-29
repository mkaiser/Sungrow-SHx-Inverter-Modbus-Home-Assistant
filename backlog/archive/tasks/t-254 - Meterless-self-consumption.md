---
id: T-254
title: Meterless self consumption
status: Done
assignee:
  - '@claude'
created_date: '2026-12-24T09:48:33Z'
updated_date: '2026-12-29T08:49:48Z'
field_updated_at:
  status: '2026-12-29T08:49:48.621Z'
  assignee: '2026-12-24T12:28:24.299Z'
  content: '2026-12-29T08:49:48.621Z'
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
  - at: '2026-12-24T12:28:24Z'
    from: Ready
    status: WIP
  - at: '2026-12-24T12:39:48Z'
    from: WIP
    status: Verify
  - at: '2026-12-29T08:49:48Z'
    from: Verify
    status: Done
requires:
  - 'event: the owner of #820 runs a release with it on the SH6.0RT and reads the self consumption'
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

2026-12-24 13:39 CET. Formula changed to PV + battery - AC output (13034), and the external-EMS rule no longer hides it. No further measurement needed: 130 committed diagnoses hold all five values; with a meter on the inverter the two balances agree within 50 W in 52 of 55 producing readings, all 21 with the battery above 1 kW included; about 0 in Standby (wiki: concepts/inverter-self-consumption). make check green. Left: release, then #820's owner sees it on the SH6.0RT.

2026-12-24 13:52 CET. Committed locally as 56c9589 after a green gate. Not pushed; next: push and release on the maintainer's go.

2026-12-24 14:21 CET. Full make check green on the committed tree (6c6d782, 14265 passed). Eight commits unpushed on main; the maintainer was asked to push and release them as 1.0.6, no answer yet. Release notes must say: the energy counters moved from the slowest to the medium polling group. Not run on a real inverter yet.

2026-12-24 15:51 CET. Pushed and tagged v1.0.6 (0d87b62) on the maintainer's go; the release run 51605660738 was still building at this note (it waits 11 min before the GitHub release). Next: gh run view 51605660738, make pin-check, then confirm the release to the maintainer.

2026-12-24 15:51 CET. 1.0.6 is out: PyPI and the GitHub release, pin-check green. Reply drafts in tmp/replies.md, not posted.

2026-12-29 09:50 CET: proven: the reporter of #820 closed it with 'Solved with 1.0.6'. How it is computed is on the wiki page inverter-self-consumption. Archived.
<!-- SECTION:NOTES:END -->
