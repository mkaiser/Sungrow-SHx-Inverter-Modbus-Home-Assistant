---
id: T-144
title: Busy block outcome
status: Done
assignee:
  - '@claude'
created_date: '2026-12-01T07:00:00Z'
updated_date: '2026-12-01T07:43:00Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
ordinal: 50000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give the block read test a busy outcome that is never layout evidence, and make blocks.py advise from findings().

Found by T-127 (Code review round), units Library core and Diagnosis scripts. src/sungrow_modbus/block_test.py _describe returns REFUSED for ServerDeviceBusyError (0x06) and ServerDeviceFailureError (0x04), and raw_client.Refused counts any code as REFUSED, so findings() advises ISOLATE ('put it in layout.py') for '2/2, exception 0x06' on a direct link. blocks.py imports the same words (block_test's comment 'the same words as blocks.py' has it backwards) and its report() never calls findings(): it prints the layout.py line for every culprit but UNNARROWED, TIMED_OUT and a WiNet-S forwarding refusal included, contradicting sungrow_diagnosis._advice in the same transcript.

Plan: BUSY = 'busy -- settles nothing' in block_test, for SETTLES_NOTHING in _describe and for Refused with code 0x06 (and 0x04 only through a module, where a busy WiNet-S answers it; on a cable 0x04 can be a real refusal the layout relies on), kept out of EVIDENCE; _advice's NOT_EVIDENCE wording covers busy; blocks.report builds its advice from findings(outcome, through_module=...) with a --through-module flag and prints the layout.py line only for Advice.ISOLATE; tests with the real exception types in tests/test_block_read_test.py and tests/test_block_test.py. The scripts see the library change only after a release and pin bump.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01 08:43 CET: done. block_test.BUSY for ServerDeviceBusyError and the raw client's 0x06, kept out of EVIDENCE (findings: NOT_EVIDENCE); 0x04 stays REFUSED (on a cable it can be a real refusal; through a module findings already says FORWARDING_LIMIT). blocks.report advises layout.py only for Advice.ISOLATE, with --through-module; the diagnosis passes advise=False and words it in _advice, whose NOT_EVIDENCE text names busy. Tests in test_block_test.py and test_block_read_test.py. The scripts see BUSY after the next release and pin bump.
<!-- SECTION:NOTES:END -->
