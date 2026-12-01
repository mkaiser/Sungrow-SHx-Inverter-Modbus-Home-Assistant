---
id: T-147
title: Generator lost reads
status: Ready
assignee: []
created_date: '2026-12-01T07:00:00Z'
updated_date: '2026-12-01T09:46:00Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
ordinal: 53000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how the generated compatibility and firmware pages treat a lost read.

Found by T-127 (Code review round), unit Generators and helpers.
1. generate_compatibility._attribution compares only the first reading per firmware, with 'no answer' as a state like any other: the 27 SH10RT-V112 P023 direct readings disagree among themselves on MPPT2 voltage, 5001 and 6100 by lost reads, so a reading with one sorted first publishes 'present | no answer' as a firmware difference. Fix: merge every reading of a firmware, compare only probes answered on both sides.
2. generate_compatibility._comparable pools direct and dongle readings when the transport claim is unstated or unsure; fall back to diagnosis_document.claim_of(verdict).
3. The verdict is parsed three times (generate_compatibility._connection_cell, generate_firmware_support._dongle, generate_devices_wanted.VERDICT_ROUTES) and they drifted: _dongle knows winet but not logger. Route all three through claim_of.
4. (the decision) generate_firmware_support's ✗ is 'unavailable, refused or did not answer', yet _firmware_differences and _capability_answer read it as an answer; async_dump records a timeout in its single-address fallback as None, as it does a refusal (src/sungrow_modbus/dump.py:319-324). Options: record timed-out addresses separately in the dump (a document format change), or treat ✗ as no evidence in _firmware_differences; _sg_mark in generate_compatibility has the same conflation.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: both. The register dump records timed-out addresses separately from refused ones (a schema bump in the diagnosis document, generators show 'no answer' as its own mark); for documents already committed, a ✗ never counts as evidence of a firmware difference (_firmware_differences, _capability_answer, _sg_mark). Parts 1-3 go in too: merge every reading of a firmware and compare only probes answered on both sides; no pooling of direct and dongle readings (claim_of fallback); one verdict parser (claim_of) for the three generators.
<!-- SECTION:NOTES:END -->
