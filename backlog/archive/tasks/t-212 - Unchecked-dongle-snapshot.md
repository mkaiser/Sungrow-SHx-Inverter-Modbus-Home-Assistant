---
id: T-212
title: Unchecked dongle snapshot
status: Done
assignee: []
created_date: '2026-12-19T17:39:20Z'
updated_date: '2026-12-19T21:57:21Z'
field_updated_at:
  status: '2026-12-19T21:57:21.766Z'
  content: '2026-12-19T21:57:21.766Z'
labels:
  - capability-test
  - person
milestone: m-1
dependencies: []
priority: medium
ordinal: 89000
workflow_history:
  - at: '2026-12-19T17:39:20Z'
    status: Ready
  - at: '2026-12-19T21:57:21Z'
    from: Decision
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what a capability test through a dongle does with a control whose dump block never answered: snapshot it on the two reads left, or leave it out.

A dongle can answer a read of one register with a word the inverter does not hold, and the restore would then write that word into the house (bar12's charge window, .wiki/wiki/concepts/capability-test-restore.md). So three reads are compared: the register alone, the dump's block, the control's own component. The block is the one read that held the cable's word at both houses measured; where it stays refused or lost after retries, the other two stand and the control is listed in conditions.snapshot_unchecked (src/sungrow_modbus/capability_test/preflight.py, _answers_agree).

Options:
A. Keep it (today): the control is tested and restored on two agreeing reads. Risk: both can be the same invented word.
B. Leave it out: never written, named in the document. Safe, but a dongle that refuses a whole block loses those checks for good.
C. Leave it out only where the two reads are 0, the word a dongle invents. Catches the case seen, keeps most checks.

Recommendation: C. Evidence that would settle it: how often snapshot_unchecked is filled in contributors' runs after the next release.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-19 22:57 CET: the maintainer chose B: left out, never written. Done in preflight.py (_answers_agree), tests in tests/test_capability_test_snapshot.py. Not seen on hardware.
<!-- SECTION:NOTES:END -->
