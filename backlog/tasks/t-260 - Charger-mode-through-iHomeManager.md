---
id: T-260
title: Charger mode through iHomeManager
status: Verify
assignee: []
created_date: '2026-12-24T12:07:31Z'
updated_date: '2027-01-01T15:59:44Z'
field_updated_at:
  status: '2026-12-26T12:16:02.838Z'
  content: '2027-01-01T15:59:44.290Z'
labels:
  - ihomemanager
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 120000
workflow_history:
  - at: '2026-12-24T12:07:32Z'
    status: Ready
  - at: '2026-12-26T12:16:02Z'
    from: Ready
    status: Verify
requires:
  - "hands: an iHomeManager owner with a Sungrow charger runs the extended test with the charger's leave and no car plugged in (#816 offered)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out whether writing the iHomeManager's charger mode (8048) changes what the wallbox does, and offer it as a control if so.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-24 13:07 CET. From #816 (s-wolfgang: SH25T, SBH250, iHomeManager, AC22E-01 on the LAN): the owner changed the charging mode through 8048 with their own YAML, and offers to test. Not measured by us. The capability test leaves 8048-8050 alone on purpose (T-120 (iHomeManager capability test): it interrupts a car), so a check needs its own permission, off by default. Next: draft the question to the owner (what was written, what the car did), then plan the check: write another mode, watch 8048 and the wallbox's 21203, put it back.

2026-12-26 13:20 CET: maintainer's call: a separate opt-in check. Built: charger_mode_readback in the iHomeManager table, its own consent capability_test_ihm_charger, off by default: 8048 set to the other documented mode (0xA0/0xA1), read back, put back; only while 8552 = 1 (no car plugged in) and 8048 documented (0xA7 seen beside a finished session writes nothing). Readback only; what a car does with the mode is not judged. Files: src/sungrow_modbus/ihomemanager/capability_test.py, const.py, documented_capability_test.py, strings.json, german_texts.json, doc/integration_options.md, tests/test_ihomemanager_capability_test.py. Reply draft to the owner in tmp/replies.md. Not offered as a control until a watched write confirms it.

2026-12-26 13:30 CET: running: make check (/tmp/check260.log, background); on green commit with python3 .agents/tools/commit.py -F /tmp/msg260.txt -- <the T-119 (SG capability test), T-244 (iHomeManager connections per port), T-260 (Charger mode through iHomeManager), T-261 (Inverter limits under iHomeManager) files> plus --append .wiki/wiki/log.md. Uncommitted: ihomemanager_direct.py, ihomemanager/capability_test.py, const.py, documented_capability_test.py, strings.json, translations, german_texts.json, doc/integration_help.md, doc/integration_options.md, doc/text_translation_review.md, device-diagnosis/reference.md, devices-wanted.md, device-ihomemanager.md, the tests. Local main is 1 ahead (2037b1d), 1 behind (#823 merge 7610f61): rebase before any push.

2026-12-26 13:50 CET: committed and pushed in main (a523cfc); main is at version 1.0.9 (8190722), but 1.0.9 is not released: the release run was cancelled before publishing and the v1.0.9 tag deleted at the maintainer's word, so another session's updates join it (release note draft: tmp/release-1.0.9-note.md). Next: an owner's run once 1.0.9 is out.

2026-12-26 18:20 CET: session closed. Committed, not pushed (awaiting the maintainer's OK): c72e1b4, c687933, b08e279 on top of the other session's c71d662. 1.0.9 is not tagged; its note draft is tmp/release-1.0.9-note.md.

2026-12-26 18:35 CET: pushed (main 4472d12) and tagged v1.0.9; the release run 51982398315 failed once on a 503 while downloading in its build step, re-run (failed jobs) watching; then make pin-check. Next: an owner's run on 1.0.9.

2026-12-26 18:52 CET: released in 1.0.9 (GitHub release and PyPI; pin-check green). Next: an owner's run, ingested.

2026-12-28 23:55 CET: the owner answered in #816 (now closed). By their account: 8049 only allows charging and does not start a session; they start and stop through iSolarCloud, or directly on the wallbox over Modbus TLS from outside Home Assistant, which shows at once in iSolarCloud; Home Assistant's own Modbus integration has no TLS. They offer to test. Reply draft in tmp/replies.md: the extended test on 1.0.11 with the charger's leave, the wallbox as an entry of its own (it only reads), and the question which registers they write to start and stop it.

2026-12-31 22:48 CET (issue review): s-wolfgang's three numbers in #816 are most likely protocol addresses, one below ours: 21211 = our 21212 Start/Stop, 21202 = our 21203 current, 21262 = our 21263 working mode (0 network, 2 plug and play, 6 EMS; raw cross-reference-wallbox-control-2026-11-13). All three then match what we know, where 21211 as a register number would be the enable, which ends a charge without resuming it. Asked in the draft. If so: Start/Stop holds under an iHomeManager, the current does not.

2027-01-01 16:59 CET: #816's owner had Eco Charging fail beside the wallbox entry: T-378 (Wallbox entry disturbs iHomeManager).
<!-- SECTION:NOTES:END -->
