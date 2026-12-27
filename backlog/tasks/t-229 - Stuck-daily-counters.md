---
id: T-229
title: Stuck daily counters
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-21T09:09:49Z'
updated_date: '2026-12-27T22:14:44Z'
field_updated_at:
  status: '2026-12-24T12:46:52.947Z'
  assignee: '2026-12-24T12:28:20.936Z'
  labels: '2026-12-21T09:10:44.138Z'
  content: '2026-12-27T22:14:44.283Z'
labels:
  - inverter
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 94000
workflow_history:
  - at: '2026-12-21T09:09:50Z'
    status: Ready
  - at: '2026-12-24T12:28:20Z'
    from: Ready
    status: WIP
  - at: '2026-12-24T12:46:52Z'
    from: WIP
    status: Verify
requires:
  - "event: an owner whose 13036 or 13045 stands still (jusmop, #786) runs a release with it and sees the day's energy"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out where the daily import and export counters (13036, 13045) stand at 0 while their totals rise, and derive the daily figures from the totals or hide the sensors where they do.

Takes in T-072 (Daily import at night), the same registers: on an SH6.0RS the daily import (13036) stayed at 0 at night ([#797](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/797), closed until it happens again). A morning diagnosis download from an RS house that ran the integration overnight shows whether the day counted from the totals covers it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: from adelin's SH6.0RS on P070 (source page of the diagnosis): 13036 stood at 0 while 13037 rose 5 kWh overnight. Every other SH-RS document reads 0 as well, except icefest's on P066 (0.6, 0.7 kWh). One reading each, so whether they stand still too needs a reading in the evening or a recording.

2026-12-24 CET: jusmop's SH15T on P069 through a WiNet-S P032 (source page sh15t-b000v000p069-3p-jusmop-...-summary, #786): the plausibility check *daily counters keep up with the totals* named five 1 kWh steps of 13046-13047 with 13045 at 0, and 13036 read 0 too; export from PV (13005) kept up. The owner reported both entities reading 0. So not the SH-RS alone: an SH-T too, both through a WiNet-S, and two P071 SH-Ts through WiNet-S P032 read 0 that day (wiki: device-sh-t, *The export counters*). daily_consumed_energy (Derived._consumed) uses both, so it is wrong there as well. The check already detects it per device; a fix can follow that check: where it fired, compute the day from the totals since local midnight, or mark the two daily sensors unavailable. Retitled from *SH-RS daily import*.

2026-12-24 11:05 CET: evidence committed in 4ab0b9e; reply draft to jusmop in tmp/replies.md.

2026-12-24 13:07 CET. Moved to Next: owners see 0 for daily import and export and a wrong daily consumption, and the plausibility check already finds the devices. The draft reply to jusmop promises the fix.

2026-12-24 13:46 CET. Built: hybrid_inverter/grid_day.py watches 13036 and 13045; at 0 while the total rises 1 kWh, three polls in a row, the day is the total less the total at the inverter's midnight. The two sensors, daily consumption and the Site use it (SungrowInverter.counted); the diagnosis and its plausibility checks keep the raw registers. Kept over a restart in .storage, only where a register stands still. Left: a release, then an affected owner (jusmop, #786) sees a figure in both sensors.

2026-12-24 13:52 CET. Committed locally as 2a5347e. Not pushed. The first full gate had 2 failures (tests/test_energy_ceiling.py naming the old component), fixed; the full make check on the committed tree is running (/tmp/check-4.log, last line 'exit N'). Next: read it, then ask the maintainer about pushing and a release.

2026-12-24 14:21 CET. Full make check green on the committed tree (6c6d782, 14265 passed). Eight commits unpushed on main; the maintainer was asked to push and release them as 1.0.6, no answer yet. Release notes must say: the energy counters moved from the slowest to the medium polling group. Not run on a real inverter yet.

2026-12-24 14:53 CET. Run on a scratch Home Assistant against the simulator, 13036 and 13045 held at 0 and both totals rising: the daily sensors followed the totals within minutes (6.0 and 3.0 kWh), polled every 60 s, went on after a restart (6.8 and 3.4), no error in the log; the diagnostics download answered in 2 s.

2026-12-24 15:51 CET. Pushed and tagged v1.0.6 (0d87b62) on the maintainer's go; the release run 51605660738 was still building at this note (it waits 11 min before the GitHub release). Next: gh run view 51605660738, make pin-check, then confirm the release to the maintainer.

2026-12-24 15:51 CET. 1.0.6 is out: PyPI and the GitHub release, pin-check green. Reply drafts in tmp/replies.md, not posted.

2026-12-27 23:15 CET (T-061 (Ingest new diagnoses) run): a second SH15T on P069 behind a WiNet-S P032 (the #831 download, wiki source `sh15t-b000v000p069-3p-anonymous-anon-820508-battery-sbh150-winet-lan-summary`) reads 13036 = 38.6 kWh and 13045 = 0.1 kWh at 18:22 UTC: the daily counters count there, on the firmware and dongle version where jusmop's stood at 0. So neither P069 nor WiNet-S P032 alone is the cause. Uncommitted: this note.
<!-- SECTION:NOTES:END -->
