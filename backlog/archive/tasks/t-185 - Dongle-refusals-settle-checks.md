---
id: T-185
title: Dongle refusals settle checks
status: Done
assignee: []
created_date: '2026-12-13T05:41:50Z'
updated_date: '2026-12-13T11:53:37Z'
labels:
  - capability-test
  - agent
milestone: m-4
dependencies: []
ordinal: 67000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Through a WiNet-S a 0x04 settles nothing (wiki: does-a-busy-winet-s-refuse-with-0x04; effects.py already reads it INCONCLUSIVE there). The readback walk and the write-path checks still treat it as an answer: _probe_once returns REFUSED (ledger: ESTABLISHED) whatever the transport; writepath._upper_bound reports a refused value as the bound enforced (CONFIRMED); _ems_options reports a refused mode as one this firmware does not have; _no_op reports the register as not taking writes. Each is established, so never asked again, and published as a finding about the firmware.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Options:
1. [recommended] Read a refusal through a transport not known to be a cable as INCONCLUSIVE in readback.py and writepath.py (as effects.py does, UNCURABLE when known a dongle so ledger.futile ends the retries), and fold kept dongle runs' REFUSED rows the same way in the ledger (as _through_dongle does for UNCHANGED). No revision bump, so cable houses measure nothing again.
2. Same code change, but raise CHECK_REVISIONS for READBACK, the write paths, the bounds and the EMS options: every house re-measures them after the update, cable houses included.
3. Keep: a dongle refusal stays a finding.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 08:10 CET: the maintainer chose option 2: re-measuring is fine ("we want to do everything properly; time spent while diagnosis is negligible"). So the code change of option 1, plus CHECK_REVISIONS raised for the readback, the write paths, the bounds and the EMS options.

2026-12-13 CET: done as option 2. DONGLE_REFUSAL (procedure.py); readback._probe_once, writepath._no_op, _upper_bound and _ems_options read a refusal through a link not known to be a cable as INCONCLUSIVE; CHECK_REVISIONS: READBACK 2, the write paths 2, the bounds 4 (window 2 runs only over a cable and stays). tests/test_capability_test_writepath.py.
<!-- SECTION:NOTES:END -->
