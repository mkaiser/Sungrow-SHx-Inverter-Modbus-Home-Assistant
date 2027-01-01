---
id: T-229
title: Stuck daily counters
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-21T09:09:49Z'
updated_date: '2027-01-01T19:15:51Z'
field_updated_at:
  status: '2026-12-24T12:46:52.947Z'
  assignee: '2026-12-24T12:28:20.936Z'
  labels: '2026-12-21T09:10:44.138Z'
  content: '2027-01-01T19:15:51.337Z'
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

2026-12-28 13:38 CET: a third machine, an SH15T on P073 through a WiNet-S2 and a proxy (#832, wiki source sh15t-b000v000p073-3p-tobi-...-summary): 13036 stood at 0, 1.8 and 1.9 kWh while the total rose 1 kWh each time. The stand-in of 1.0.6 covered only a register at 0 and let go as soon as it moved, which fits the drop from 4.8 to 0.9 kWh its owner reported. grid_day.py now compares what both rose over a kWh and believes the register again only after a day it kept up; a file kept by an earlier version still loads. Next: the full gate, commit, a release; then the owner sees a figure that does not fall during the day.

2026-12-28 13:38 CET: built, uncommitted, the full gate running (/tmp/gate.log, last line 'exit N'). On green commit: src/sungrow_modbus/hybrid_inverter/{grid_day,device}.py, custom_components/sungrow_modbus/grid_day.py, tests/test_grid_day.py, doc/architecture.md, and separately the ingest (the diagnosis json, .wiki, README.md, doc/compatibility.md, doc/firmware_support.md, devices-wanted.md, backlog). Release note draft: /tmp/release-1.0.11.txt; reply drafts for #832 and #786 in tmp/replies.md.

2026-12-28 15:08 CET: released in 1.0.11. Left: musialczyk's answer in #832 whether the daily value still drops.

2026-12-29 15:27 CET (save): musialczyk (#832) on 1.0.12: the daily import follows the total now. The daily export does not: 0 to 1.7 kWh overnight with the total standing, then still while the total rose 1.4 kWh. grid_day.py judges only a register that falls behind; replayed with synthetic values it takes over at 2.0 kWh of export. Goes on in T-335 (Daily register runs ahead).

2027-01-01 17:25 CET (T-061 (Ingest new diagnoses)): the first SH-RT: an SH8.0RT-20 on 01011.95.14 through a WiNet-S that forwards little (anon-733159). 13036 stood at 8.0 kWh over two midnights while its total rose 1 kWh four times in a night, which grid_day.py covers; daily_direct_energy_consumption stood at 2.5 kWh as well, which nothing covers.

2027-01-01 20:15 CET (T-061 (Ingest new diagnoses)): the SH8.0RT-20 (anon-733159) again, still on 1.1.0: 13036 at 8.0 kWh after a third midnight, its total 6.1 kWh up in 21 hours. The standing direct consumption is T-380 (Stuck direct consumption).
<!-- SECTION:NOTES:END -->
