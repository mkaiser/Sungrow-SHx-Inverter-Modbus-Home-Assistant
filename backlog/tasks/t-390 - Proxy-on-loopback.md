---
id: T-390
title: Proxy on loopback
status: Verify
assignee: []
created_date: '2027-01-02T13:28:09Z'
updated_date: '2027-01-02T13:31:37Z'
field_updated_at:
  status: '2027-01-02T13:28:23.503Z'
  content: '2027-01-02T13:31:37.449Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 226000
workflow_history:
  - at: '2027-01-02T13:28:10Z'
    status: Ready
  - at: '2027-01-02T13:28:17Z'
    from: Ready
    status: Done
  - at: '2027-01-02T13:28:23Z'
    from: Done
    status: Verify
requires:
  - "event: an extended run from Home Assistant through a proxy on 127.0.0.1 on 1.2.0, not stamped simulated (#845)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Stop taking a real inverter behind a Modbus proxy on 127.0.0.1 for the development simulator.

Found in #845: Stefan's two SH6.0RT, reached through a proxy on the Home Assistant machine at 127.0.0.1, had both extended runs (1.1.0) stamped simulated by simulated.why's loopback sign, T-295 (Simulator runs from HA)'s accepted safe side: no behavioural checks, nothing unlocked. Every simulator seed answers a placeholder serial, and only simulator.py --serial could answer another.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-02 14:28 CET: decided by the maintainer (go of 2027-01-02 14:2x CET, into 1.2.0) and built. simulated.why(serial) tells the simulator by its placeholder serial alone, on any host; scripts/dev/simulator.py takes --serial only from the placeholders (its own copy, tests/test_simulated.py holds it to the library's); diagnosis_settings.on_a_simulator and the conftest stub follow. Docs: doc/architecture.md, doc/development.md; wiki: capability-test, installation-stefan, log. The #845 draft asks Stefan to rerun on 1.2.0.

2027-01-02 14:31 CET (save): gate running (make check, log /tmp/gate-t295.log, exit code on its last line). Next: green, commit T-390 (Proxy on loopback) through commit.py, then make version stays 1.2.0 (the version files are modified, uncommitted), release commit 'Release 1.2.0' (Fixes #839 only), tag v1.2.0 -F /tmp/tag-1.2.0.txt, git push --follow-tags origin main (the maintainer's go given 'Yes and release'), the run's link. Uncommitted: simulated.py, simulator.py, diagnosis_settings.py, conftest.py, test_simulated.py, doc/architecture.md, doc/development.md, wiki capability-test, installation-stefan, log.md, t-390, the six version files.
<!-- SECTION:NOTES:END -->
