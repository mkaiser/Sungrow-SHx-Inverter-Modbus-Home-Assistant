---
id: T-242
title: Results kept across firmware
status: Decision
assignee: []
created_date: '2026-12-21T20:21:37Z'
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
<!-- SECTION:NOTES:END -->
