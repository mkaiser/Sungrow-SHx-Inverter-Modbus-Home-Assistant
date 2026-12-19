---
id: T-044
title: Restore through WiNet-S
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-19T15:28:15Z'
field_updated_at:
  content: '2026-12-19T15:28:14.840Z'
  status: '2026-12-19T15:28:15.713Z'
labels:
  - capability-test
  - agent-live
milestone: m-4
dependencies: []
priority: high
ordinal: 31000
workflow_history:
  - at: '2026-12-19T15:28:15Z'
    from: Hands
    status: Done
requires:
  - "hands: a dongle-only run at gerd's with the battery above 30 %, and a cable read after it"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Confirm the capability test's restore through a WiNet-S on hardware.

*Unblocked by*: a dongle-only run at gerd's with the battery above 30 % and a cable read after it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**The capability test's restore through a WiNet-S, on hardware**

Two dongle-only runs reported all 46 settings written back, but the battery was at 2-3 % (SoC checks skipped) and
no cable read followed. At ra1k_0's SH20T the restore of 33209 was refused five times with 0x04, and that model has
no LAN port.

Wanted: a dongle-only run at gerd's with the battery above 30 % and no car charging, then a cable read of every
snapshot register; and ra1k_0 checking the forced-charging schedule's days in iSolarCloud.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.

2026-12-19 15:27 CET (save): the maintainer is at bar12 and wants the run there instead of at gerd's: SH10RT-20, P023, LAN port 192.168.22.33, WiNet-S 192.168.22.34 (the network changed), the same serial on both. Read only so far: battery 0.5 %, PV 0 W, house 2.8 kW. All 487 holding words read over the cable and the dongle (.testdata/t044/holding.py HOST OUT; cable-before.json, dongle-before.json), equal but for the clock; a dry run through the dongle wrote nothing. Asked the maintainer, no answer yet: charge from the grid to about 35 % over the cable (External EMS with a heartbeat, 4.1 kW), then the capability test through the dongle only, no restart, no PV cut, then holding.py over the cable and compare. Nothing runs, nothing is changed at the house.

2026-12-19 (save, after the 15:27 note): on the maintainer's go bar12's pack charges from the grid over the cable since 15:31 at 4100 W to 35 % (.testdata/t044/charge.py, log charge.log; External EMS, heartbeat 120 s rewritten every 30 s, so the inverter ends it by itself when the script dies; before: 13050 0, 13051 0xCC, 13052 0). 13.7 % at 15:47, done about 16:15. Then holding.py writes cable-start.json by itself. Next: check both, then sungrow_capability_test.py 192.168.22.34 --unit 1 --allow-dark --enable-export-limit --charge-window --discharge-window --import-limit --ems-heartbeat --no-restart --yes (leave given; no restart, no PV cut), then holding.py 192.168.22.33 and compare with cable-start.json; raw note and wiki pages after it.

2026-12-19 16:20 CET (save): the pack reached 35 % at 16:14, the charge's settings are back, 487 words against before: only the clock and 5038 moved (cable-start.json). The capability test runs through the dongle since 16:14 (log .testdata/t044/run.log); holding.py (cable-after.json) and cmp.py follow by themselves. If the session died: look for the run's snapshot.json in device-diagnosis/; while it is there the restore is open: sungrow_capability_test.py 192.168.22.33 --unit 1 --restore <snapshot>; then holding.py over the cable, cmp.py cable-start cable-after. Then the raw note and the wiki pages.

2026-12-19 16:40 CET: done at bar12 instead of gerd's: the capability test through the WiNet-S alone, battery 35 %, exit 3 (skipped checks, none failed); 26 settings written back, 20 left alone, all 487 holding words over the cable as before but the clock (.wiki/raw/bar12-restore-through-dongle-2026-12-19.md). ra1k_0's 33209: a refused word that was only ever sent as its own is left alone since, and what SH-T firmware does with it is on the wiki's register 33209 page. Archived.
<!-- SECTION:NOTES:END -->
