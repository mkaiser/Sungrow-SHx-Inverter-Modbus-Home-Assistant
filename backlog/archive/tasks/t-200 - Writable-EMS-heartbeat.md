---
id: T-200
title: Writable EMS heartbeat
status: Done
assignee:
  - '@claude'
created_date: '2026-12-18T13:25:58Z'
updated_date: '2026-12-19T17:04:19Z'
field_updated_at:
  status: '2026-12-19T16:49:49.918Z'
  assignee: '2026-12-19T11:12:10.023Z'
  content: '2026-12-19T17:04:19.440Z'
labels:
  - integration
  - person
milestone: m-1
dependencies: []
priority: low
ordinal: 81000
workflow_history:
  - at: '2026-12-19T16:49:49Z'
    from: Verify
    status: Done
requires:
  - "event: the first release after 0.1.75; then the launchers' pin has the check, and the REMOVE-WHEN(T-200) guard in sungrow_capability_test.py goes"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Register 13080 (External EMS heartbeat) is a writable number, as fortem-advisory asks in #808 and the maintainer decided on 2026-12-18, so a charge an EMS starts through 13050-13052 ends at the inverter when Home Assistant stops writing. Where no write was watched it stays the read-only sensor (.wiki/wiki/entities/register-13080.md); a firmware joins `CONFIRMED_ON_FIRMWARE` with a watched write.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-18 22:06 CET: built on the maintainer's decision: the number External EMS heartbeat, 1-1000 s, replaces the sensor on SAPPHIRE-H_B001.V000.P020 (Capability.EMS_HEARTBEAT_CONTROL), refused outside External EMS and VPP after a fresh read of the mode; other firmware keeps the sensor. Not yet set from Home Assistant on an inverter; 0 was never written, so it is not offered. Next: with leave, a watched write on P023 (bar12 or fwitten) and P022 (gerd), a raw note named *ems-heartbeat*, then the firmware added. The asker in #808 runs P023 and gets nothing until then.

2026-12-18 22:17 CET (save): the related tests (4493) and mypy pass; the full gate runs since 22:06 (log .testdata/gate-t200.log), and the commit of T-200 (Writable EMS heartbeat) follows by itself only on exit 0 (logs .testdata/c200.log, c201.log); if git log shows no such commit, read the gate's log, fix, then commit with .agents/tools/commit.py. Open question to the maintainer: a heartbeat check in the capability test (no check writes 13080 today, NOT_PROBED says why): a small forced charge under External EMS with a 40 s heartbeat, nothing written after it, judged by the charge outliving 20 s and ending by itself, the consent texts naming it; a pass is the evidence for CONFIRMED_ON_FIRMWARE. Not started, no answer yet.

2026-12-18 22:40 CET: committed as cf9da39, not pushed. On the maintainer's go the capability test got the check that watches it: `--ems-heartbeat` (Home Assistant: on unless switched off) charges under External EMS with 13080 at 40 s, writes nothing more and times the charge's end by battery power; 13080 is neither snapshotted nor restored. A confirmed check in a diagnosis is the evidence for CONFIRMED_ON_FIRMWARE. Only run against a mock so far. Next: run it on P020, then on P023 and P022, each with leave.

2026-12-18 22:42 CET (save): the heartbeat check is built and uncommitted; 6160 related tests pass, the script dry-runs against the simulator on this tree and on the published 0.1.75 wheel (which has no such check: the script says so and goes on). The full gate runs since 22:39 (log .testdata/gate-hb.log); nothing commits by itself: on exit 0 commit with .agents/tools/commit.py the library (src/sungrow_modbus/capability_test, features.py), custom_components (const, diagnosis_settings, strings, translations), the two device-diagnosis scripts, README.md and devices-wanted.md there, doc/ (firmware_support, integration_options, text_translation_review), german_texts.json, the three tests (test_capability_test_ems_heartbeat, test_capability_test_ha, test_pv_generation_cut), the wiki pages capability-test, register-13080 and log.md, this task and SUMMARY.md; T-130 (Method and tool updates) and T-132 (Backlog audit) in the tree are another session's. Asked the maintainer, no answer yet: leave to run the check on the SH10RT (P020).

2026-12-18 23:05 CET: the check is committed as 6deccaa, not pushed. The gate run ended red (7 failed, 12307 passed), all in tests/test_one_rule_one_home.py and all from another session moving and editing backlog task files meanwhile. On the maintainer's go, the capability test with --ems-heartbeat --allow-dark --no-restart was started at mkaiser's SH10RT (P020) and bar12's SH10RT-20 (P023), both over the cable: both refused in preflight (exit 2), because both inverters were in Standby with the battery at 0 % and no PV; nothing was written. Next: the same command at both in daylight, once they run; take bar12's tunnel up only after the home run, its LAN shadows the maintainer's.

2026-12-18 23:52 CET: on the maintainer's go both inverters were woken through 13017 and the capability test run with --ems-heartbeat over the cable: the check passed at bar12 (P023) and mkaiser (P020), the charge over by itself 40 to 42 s after 40 was written; everything put back, 13017 at 0x55, both in Standby, tunnel down (.wiki/raw/bar12-ems-heartbeat-2026-12-18.md, mkaiser-ems-heartbeat-check-2026-12-18.md). P023, the asker's firmware in #808, is in CONFIRMED_ON_FIRMWARE. mkaiser's took 664 s to leave Standby, so FORCED_STARTUP_WAKE (600 s) can read a slow wake as no effect: to fix. Full gate running (log .testdata/gate-p023.log), then commit. Next: P022 (gerd), and the number set from Home Assistant.

2026-12-18 23:53 CET (save): the affected tests (4331) pass; the full gate runs since 23:53 (log .testdata/gate-p023.log) and nothing commits by itself. On exit 0 commit with .agents/tools/commit.py: capabilities.py, writes.py, tests/test_ems_heartbeat_control.py, doc/firmware_support.md, doc/integration_help.md, devices-wanted.md, the two raw notes and two source pages named *ems-heartbeat*2026-12-18*, the wiki pages capability-test, installation-bar12, firmware P023, register-13017, register-13080 and log.md, this task and SUMMARY.md; index.md also holds another session's line (the SH-RT datasheets), so commit it with --blob. Asked the maintainer, no answer yet: raise FORCED_STARTUP_WAKE to 20 minutes and the check's revision, so older results are measured again.

2026-12-19 00:19 CET: the full gate passed (12399); P023 committed with this note, not pushed. Open: P022 (gerd), the number set from Home Assistant, and the maintainer's answer on the forced startup check's wait.

2026-12-19 08:34 CET: on the maintainer's go the forced startup check waits 1200 s (FORCED_STARTUP_WAKE) and is at revision 3, so kept runs are measured again; a test replays the 664 s wake. 1991 related tests pass, the full gate runs (log .testdata/gate-wake.log), then commit. Open: P022 (gerd), the number set from Home Assistant.

2026-12-19 08:48 CET: the full gate passed (12424); the startup wait is committed with this note, not pushed. Waiting on the maintainer: push and release of the keep-alive change to copier-agent-workflow (commit 62acd28 in a temporary clone, /tmp/caw.GN5P, its tests pass), then the update here.

2026-12-19 11:21 CET: the heartbeat added to doc/capability_tests.md, where it was missing, and to the permissions in doc/architecture.md; doc/firmware_support.md shows the number per firmware (W on P020 and P023, read elsewhere). Open as before: P022 (gerd), the number set from Home Assistant.

2026-12-19 11:58 CET: on the maintainer's go the capability test ran with --ems-heartbeat at gerd's SH8.0RT-V112 (P022) over the cable: the check passed, the 1250 W charge over by itself 38 to 40 s after 40 was written; all 487 holding words compared, back; tunnel down (.wiki/raw/gerd-ems-heartbeat-2026-12-19.md; logs .testdata/t200-gerd/). P022 joins CONFIRMED_ON_FIRMWARE. Built and staged in the worktree /tmp/t210-wt on 0a160ba; the full gate runs there (log /tmp/gate-p022.log). Next: green, commit to the branch with .agents/tools/commit.py; devices-wanted.md, integration_help.md and log.md may hold another session's edits, so HEAD's copy plus this change with --blob. Open: the number set from Home Assistant on P020.

2026-12-19 (save, after the 11:58 note): the first gate stopped at lint (a comment over 88 characters in scripts/generate/tables/writes.py), fixed; the full gate runs again in /tmp/t210-wt (log /tmp/gate-p022.log). The change is kept as .testdata/t200-gerd/p022.patch (against 0a160ba), its log.md entry beside it. Committed, not pushed: efb2f7a, c6fe8c5 T-188 (Issue templates from diagnoses), 1123294 T-201 (Diagnosis over TLS 516), 21710f0 T-210 (Stale dongle snapshot). Asked the maintainer, no answer yet: the diagnosis's transport choices as 'WiNet-S or WiNet-S2' (en, de; the module's firmware is measured, so no new question), the push, a release (the dongle snapshot fix reaches users only with one). Next: green, commit P022, remove the worktree. Uncommitted: this note.

2026-12-19 CET: P022 committed with this note after a green full gate (12503 passed), not pushed. Open: the number set from Home Assistant on P020.

2026-12-19 12:30 CET: on the maintainer's go the number was set from a development Home Assistant at mkaiser's SH10RT (P020), over the cable: refused in self-consumption, 60 held a 1500 W charge under External EMS, 40 then let the inverter end it by itself after 41 s; 487 holding words compared, back (.wiki/raw/mkaiser-ems-heartbeat-number-2026-12-19.md). Open only: the guard in device-diagnosis/scripts/python/sungrow_capability_test.py for a published wheel without the check goes with the first release after 0.1.75, and this task is archived in that commit.

2026-12-19 12:34 CET (save): committed as 79a4ce5 with T-211 (Window sensors behind dongle), the full gate green (12545 passed), not pushed. Nothing runs: tunnel down, development instances and the worktree gone; the log is .testdata/t200-ha/heartbeat.log. Asked the maintainer, no answer yet: the push of the nine local commits efb2f7a to 79a4ce5 (0a160ba, 2e0eede and f55a68b are another session's), a release (both changes reach users only with one), and the diagnosis's transport choices as 'WiNet-S or WiNet-S2'. Next: on a go, push; after the release remove the REMOVE-WHEN guard and archive. Uncommitted: this note.

2026-12-19 (save, after the 12:34 note): on the maintainer's go the diagnosis's transport answers name 'WiNet-S or WiNet-S2' (127f231, full gate 12567 passed) and Most wanted has entry 17, a WiNet-S2 beside the inverter's own LAN port (f87918a, doc, wiki and privacy tests passed). Neither is pushed; nothing runs, no worktree or tunnel of this session is left. Asked the maintainer, no answer yet: the push of the twelve local commits efb2f7a to f87918a (0a160ba, 2e0eede, f55a68b and 1d98a1a are another session's; it also updates the text of #786), and a release. Next as in the 12:34 note. Uncommitted: these two notes.

2026-12-19 15:14 CET (close): the session is closed. Open: the maintainer's go for the push and for a release; after the release the REMOVE-WHEN guard in sungrow_capability_test.py goes and this task is archived.

2026-12-19 15:27 CET (save): waits only on the maintainer's go, asked again: push the local commits (up to d350da5, the splits of T-127 (Code review round)) and release 0.1.76 by the release skill. Gate green at 15:21 (12567 passed), hassfest exit 0. The release also carries the library modules the split diagnosis scripts import. After it: remove the REMOVE-WHEN guard in sungrow_capability_test.py and archive.

2026-12-19 (save, after the 15:27 note): the maintainer decided the push and release 0.1.76 wait for T-044 (Restore through WiNet-S) at bar12; then ask again for the go. Release notes drafted in .testdata/release-0.1.76.txt.

2026-12-19 16:40 CET: T-044 (Restore through WiNet-S) passed at bar12, so only the maintainer's go for the push and release 0.1.76 is missing; notes drafted in .testdata/release-0.1.76.txt.

2026-12-19 (save, after the 16:40 note): the maintainer gave the go for the push and release 0.1.76, then a test at bar12. Dependencies updated, version set to 0.1.76 (uncommitted: pyproject.toml, manifest.json, the four script headers); make ci and hassfest run since 16:46 (logs .testdata/gate76.log, hassfest76.log). On green: commit those files as Release 0.1.76, git tag -a v0.1.76 -F .testdata/release-0.1.76.txt, git push --follow-tags origin proper-ha-integration, watch release.yml, make pin-check, gh workflow run sync.yml for the preview. Then at bar12, read only: a diagnosis on the published 0.1.76, and .testdata/t044/links.py 192.168.22.34 (how many connections the WiNet-S serves on 502, 516 and both), its result to the wiki. Last: remove the guard in sungrow_capability_test.py and archive this task, in a commit whose push needs a go of its own.

2026-12-19 17:22 CET: 0.1.76 tagged and pushed (59e95f0) on the maintainer's go after a green make ci (12623 passed); release.yml runs, then make pin-check and the preview sync. The guard in sungrow_capability_test.py is removed in the worktree. The connections test at bar12 is done: the WiNet-S served three at once, 502 and 516 together (.wiki/raw/bar12-winet-connections-2026-12-19.md). Next: a read-only diagnosis at bar12 on the published 0.1.76, the full gate, the commit with this task archived; its push needs a go of its own.

2026-12-19 17:55 CET: 0.1.76 is on PyPI, GitHub and the preview repository; pin-check green. At bar12 the published diagnosis read all 25 register groups over the LAN port and 20 of 25 through the WiNet-S, both cut off by a 280 s limit of mine before the report. The REMOVE-WHEN guard is gone. Done and archived.

2026-12-19 17:55 CET (save): not archived yet: the full gate runs since 17:50 (log .testdata/gate77.log) on the guard's removal and two fixes the maintainer asked for at bar12: the network search waits 2.5 s with 128 sockets (discovery.py, probe.py), and the device list calls a foreign prefix a relay only where register 6100 answered (config_flow_schemas.py). On green: backlog task archive 200 and commit it with those files, config_flow_search.py, sungrow_capability_test.py and the three tests (flow_helpers, test_config_flow_proxy, test_discovery). The wiki pages are committed as ce005a1, not pushed. Then ask the maintainer for the push and release 0.1.77.

2026-12-19 18:06 CET: the full gate passed (12642); archived with the fixes, and the maintainer gave the go for the push and release 0.1.77.
<!-- SECTION:NOTES:END -->
