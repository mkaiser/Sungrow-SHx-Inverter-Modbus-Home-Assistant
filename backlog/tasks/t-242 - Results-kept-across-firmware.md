---
id: T-242
title: Results kept across firmware
status: Done
assignee: []
created_date: '2026-12-21T20:21:37Z'
updated_date: '2026-12-21T20:32:27Z'
field_updated_at:
  content: '2026-12-21T20:32:26.068Z'
  status: '2026-12-21T20:32:27.481Z'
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
<!-- SECTION:NOTES:END -->
