---
id: T-244
title: iHomeManager connections per port
status: Verify
assignee: []
created_date: '2026-12-22T07:41:12Z'
updated_date: '2026-12-26T17:51:15Z'
field_updated_at:
  status: '2026-12-26T12:16:02.506Z'
  content: '2026-12-26T17:51:15.638Z'
labels:
  - ihomemanager
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 107000
workflow_history:
  - at: '2026-12-22T07:41:12Z'
    status: Ready
  - at: '2026-12-26T12:16:02Z'
    from: Ready
    status: Verify
requires:
  - "hands: an iHomeManager owner's diagnosis with all three ports opened in the app and other clients stopped, ingested"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Measure how many Modbus TCP connections an iHomeManager port takes, so the one-connection-a-port rule rests on a reading, not only on Sungrow's document.

Takes in T-005 (iHomeManager in real HA), the same question: an entry in a real Home Assistant is seen (kev-wegn's recorded for six hours on 0.1.7x); how many clients a port takes is what this task measures.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Evidence so far: Sungrow's V1.0.2, table 2 (one connection a port, as src/sungrow_modbus/ihomemanager/registers.py records it); Daniel J has 502-504 open at once for several pollers (owner, #786, 2026-12-11); Maximo101 reports one connection at a time (owner, #786, 2026-12-21 22:53 UTC), not measured.
Build: in the iHomeManager diagnosis, while its first connection holds the port, open a second one to the same port and read 8000: answered, refused (reset or closed) or no answer, kept three-valued (a timeout is not a refusal). Then the same against each other port opened in the app. Read only. Record it in the document and on .wiki/wiki/entities/device-ihomemanager.md.
Verify: one owner's run, with the integration's own entry for that unit held off.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-26 13:20 CET: built. The iHomeManager diagnosis, before it closes its own connection, opens a second one to each of 502-504, reads input 8000 once, then reads again on its own; recorded as connection.second_connection (held, ports: answered / refused / no answer, held_after), read only, skipped for a Logger, over TLS and where the unit answered nothing (device-diagnosis/scripts/python/ihomemanager_direct.py, tests/test_ihomemanager.py). Caveat on the wiki page: the backend reconnects by itself, so held_after answered does not rule out a drop; a port not opened in the app reads refused. Asked for in devices-wanted row 2. Closes with one owner's run, ingested.

2026-12-26 13:30 CET: running: make check (/tmp/check260.log, background); on green commit with python3 .agents/tools/commit.py -F /tmp/msg260.txt -- <the T-119 (SG capability test), T-244 (iHomeManager connections per port), T-260 (Charger mode through iHomeManager), T-261 (Inverter limits under iHomeManager) files> plus --append .wiki/wiki/log.md. Uncommitted: ihomemanager_direct.py, ihomemanager/capability_test.py, const.py, documented_capability_test.py, strings.json, translations, german_texts.json, doc/integration_help.md, doc/integration_options.md, doc/text_translation_review.md, device-diagnosis/reference.md, devices-wanted.md, device-ihomemanager.md, the tests. Local main is 1 ahead (2037b1d), 1 behind (#823 merge 7610f61): rebase before any push.

2026-12-26 13:50 CET: committed and pushed in main (a523cfc); main is at version 1.0.9 (8190722), but 1.0.9 is not released: the release run was cancelled before publishing and the v1.0.9 tag deleted at the maintainer's word, so another session's updates join it (release note draft: tmp/release-1.0.9-note.md). Next: an owner's run once 1.0.9 is out.

2026-12-26 18:20 CET: session closed. Committed, not pushed (awaiting the maintainer's OK): c72e1b4, c687933, b08e279 on top of the other session's c71d662. 1.0.9 is not tagged; its note draft is tmp/release-1.0.9-note.md.

2026-12-26 18:35 CET: pushed (main 4472d12) and tagged v1.0.9; the release run 51982398315 failed once on a 503 while downloading in its build step, re-run (failed jobs) watching; then make pin-check. Next: an owner's run on 1.0.9.

2026-12-26 18:52 CET: released in 1.0.9 (GitHub release and PyPI; pin-check green). Next: an owner's run, ingested.
<!-- SECTION:NOTES:END -->
