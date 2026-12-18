---
id: T-200
title: Writable EMS heartbeat
status: Verify
assignee: []
created_date: '2026-12-18T13:25:58Z'
updated_date: '2026-12-18T21:17:31Z'
labels:
  - integration
  - person
milestone: m-1
dependencies: []
priority: low
ordinal: 81000
requires:
  - "hands: the number set from Home Assistant on P020, and a watched write on P023 (the asker's firmware in #808) and others"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Register 13080 (External EMS heartbeat) is a writable number, as fortem-advisory asks in #808 and the maintainer decided on 2026-12-18, so a charge an EMS starts through 13050-13052 ends at the inverter when Home Assistant stops writing. Where no write was watched it stays the read-only sensor (.wiki/wiki/entities/register-13080.md); a firmware joins `CONFIRMED_ON_FIRMWARE` with a watched write.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-18 22:06 CET: built on the maintainer's decision: the number External EMS heartbeat, 1-1000 s, replaces the sensor on SAPPHIRE-H_B001.V000.P020 (Capability.EMS_HEARTBEAT_CONTROL), refused outside External EMS and VPP after a fresh read of the mode; other firmware keeps the sensor. Not yet set from Home Assistant on an inverter; 0 was never written, so it is not offered. Next: with leave, a watched write on P023 (bar12 or fwitten) and P022 (gerd), a raw note named *ems-heartbeat*, then the firmware added. The asker in #808 runs P023 and gets nothing until then.

2026-12-18 22:17 CET (save): the related tests (4493) and mypy pass; the full gate runs since 22:06 (log .testdata/gate-t200.log), and the commit of T-200 (Writable EMS heartbeat) follows by itself only on exit 0 (logs .testdata/c200.log, c201.log); if git log shows no such commit, read the gate's log, fix, then commit with .agents/tools/commit.py. Open question to the maintainer: a heartbeat check in the capability test (no check writes 13080 today, NOT_PROBED says why): a small forced charge under External EMS with a 40 s heartbeat, nothing written after it, judged by the charge outliving 20 s and ending by itself, the consent texts naming it; a pass is the evidence for CONFIRMED_ON_FIRMWARE. Not started, no answer yet.
<!-- SECTION:NOTES:END -->
