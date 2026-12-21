---
id: T-242
title: Results kept across firmware
status: Done
assignee: []
created_date: '2026-12-21T20:21:37Z'
updated_date: '2026-12-21T21:32:26Z'
field_updated_at:
  status: '2026-12-21T20:32:27.481Z'
  content: '2026-12-21T21:32:26.900Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: high
ordinal: 105000
workflow_history:
  - at: '2026-12-21T20:21:37Z'
    status: Decision
  - at: '2026-12-21T20:32:27Z'
    from: Decision
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Start the kept test results of an inverter again when its firmware changes, as documented; today an update keeps them.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 21:20 CET: found in peter-sm's twenty-eighth reading: the document folds runs from `.95.14` with one on `.95.15`. `firmware_of` (custom_components/sungrow_modbus/capability_test.py) builds the key from the ARM and DSP strings (4954, 4969), which are one pair per family over every committed diagnosis, so no update of an SH starts the ledger or the plausibility checks again. doc/capability_tests.md and the wiki say that new firmware does.

Proposed: the key is version 1 and 2 (2582, 2597) and 13250, as `export_scale` already does with 2582 and 13250. A string that is unread for a moment (it was during the update) must not start the ledger again: no comparison and no save under a partial key. Test: an update of 2582 alone starts both stores again; an unread string does not.

Consequence for the maintainer to decide: every inverter's kept results start again once with the release that carries this, since the old key does not say which build they came from; houses on auto repeat measure everything once more. Keeping them instead means trusting results of an unknown build for up to 30 days.

2026-12-21 21:26 CET: the maintainer has been asked whether to build this with the one-time reset for every SH inverter (recommended), no answer so far. Kept as it is on a schema change: each check has its own revision.

2026-12-21 21:32 CET: decided by the maintainer: build it, with the one-time reset. Built: `firmware_of` gives 2582 and 13250, `_kept_for` compares them; an unread string drops nothing and never replaces the kept one. Tests in tests/test_kept_evidence_firmware.py. Not released. For the release text: every SH inverter's test results and reading checks start again once with this version, and after each firmware update.

2026-12-21 21:45 CET: widened by the maintainer to every device. The rule is one for all (`kept_for`, custom_components/sungrow_modbus/kept_firmware.py) and is applied at load and every minute while running: SH (2582, 13250, battery 13280, module 13265), wallbox (21226), iHomeManager (8318). An SG reports nothing known to change with an update; its diagnosis now asks for 2582 and 13250, and the follow-up is a task of its own. Loggers, microinverters and the EnergyBridge keep no test results.

2026-12-21 21:56 CET: committed as b9ec784, the full suite, make quick and make backlog-check passed. Not pushed, not released: 745dabe, 3d3c97e, f0255b7 and b9ec784 wait for the maintainer, who has been asked whether to push them and release 0.1.87; no answer so far. Next: on a yes, the release skill; the release text names the one-time reset on every SH and that auto repeat ends when an SH reloads on new firmware, so its owner presses Diagnosis: start. Uncommitted: this note.

2026-12-21 22:01 CET: widened by the maintainer again: kept results start again whenever the diagnosis document's schema changes too, and one such change now, so that results from before a firmware update can not stay anywhere. Built: every store carries `schema` (`to_keep`, `kept_under` in kept_firmware.py), SCHEMA is 34. For the release text: every device's test results and reading checks start again once with this version, not only an SH's.

2026-12-21 22:24 CET: released in 0.1.87 (schema 34), PyPI, GitHub release and the preview mirror carry it. The first Validate run failed on test_the_button_runs_the_block_read_test_first, whose listener ran in worker threads and so out of order; green on the rerun, and the listeners are callbacks since. The maintainer answered Korsberg in #786 (comment 7927008107); the request for a daylight run was not part of it.

2026-12-21 22:26 CET: nothing running. Two commits after v0.1.87 are not pushed (the test listeners, a task note) and go out with the next push, which needs the maintainer's yes. Open: no valid forced charge on 95.15 yet; a follow-up asking Korsberg for a daylight run on 0.1.87 was proposed to the maintainer in chat, not posted. Owed to doc/development.md, Pitfalls: a test's bus listener without @callback runs in worker threads and records events out of order. Uncommitted: this note.

2026-12-21 22:32 CET: closed; the listener trap is in doc/development.md, Pitfalls.
<!-- SECTION:NOTES:END -->
