---
id: T-200
title: Writable EMS heartbeat
status: Verify
assignee: []
created_date: '2026-12-18T13:25:58Z'
updated_date: '2026-12-18T21:42:05Z'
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

2026-12-18 22:40 CET: committed as 577678c, not pushed. On the maintainer's go the capability test got the check that watches it: `--ems-heartbeat` (Home Assistant: on unless switched off) charges under External EMS with 13080 at 40 s, writes nothing more and times the charge's end by battery power; 13080 is neither snapshotted nor restored. A confirmed check in a diagnosis is the evidence for CONFIRMED_ON_FIRMWARE. Only run against a mock so far. Next: run it on P020, then on P023 and P022, each with leave.

2026-12-18 22:42 CET (save): the heartbeat check is built and uncommitted; 6160 related tests pass, the script dry-runs against the simulator on this tree and on the published 0.1.75 wheel (which has no such check: the script says so and goes on). The full gate runs since 22:39 (log .testdata/gate-hb.log); nothing commits by itself: on exit 0 commit with .agents/tools/commit.py the library (src/sungrow_modbus/capability_test, features.py), custom_components (const, diagnosis_settings, strings, translations), the two device-diagnosis scripts, README.md and devices-wanted.md there, doc/ (firmware_support, integration_options, text_translation_review), german_texts.json, the three tests (test_capability_test_ems_heartbeat, test_capability_test_ha, test_pv_generation_cut), the wiki pages capability-test, register-13080 and log.md, this task and SUMMARY.md; T-130 (Method and tool updates) and T-132 (Backlog audit) in the tree are another session's. Asked the maintainer, no answer yet: leave to run the check on the SH10RT (P020).
<!-- SECTION:NOTES:END -->
