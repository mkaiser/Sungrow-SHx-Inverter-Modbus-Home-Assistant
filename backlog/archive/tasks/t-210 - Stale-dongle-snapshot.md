---
id: T-210
title: Stale dongle snapshot
status: Done
assignee:
  - '@claude'
created_date: '2026-12-19T10:11:32Z'
updated_date: '2026-12-19T10:43:47Z'
field_updated_at:
  status: '2026-12-19T10:43:47.032Z'
  assignee: '2026-12-19T10:14:19.912Z'
  content: '2026-12-19T10:43:47.033Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 89000
workflow_history:
  - at: '2026-12-19T10:11:33Z'
    status: Ready
  - at: '2026-12-19T10:14:19Z'
    from: Ready
    status: WIP
  - at: '2026-12-19T10:43:47Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Stop the capability test from restoring words a WiNet-S invented: read its snapshot of the forced-charging schedule so that the dongle returns the real words, and stop the report claiming a readback it did not make.

At bar12 (P023, 2026-12-19, .wiki/wiki/sources/bar12-tls-516-capability-test-2026-12-19-summary.md) the snapshot read 33210-33214 as 0 while the cable held 13:25-13:50, 59 %. The restore wrote the zeros and the report said every setting was put back and read back. Through the same dongle a read starting at 33207 or below returned the real words, one starting at 33208 to 33211 the stale ones, on 502 and 516 alike. The integration polls 33208 x12, so its sensors show the stale window too.

1. Measure read only, at bar12 and gerd, cable beside dongle: which other blocks the test writes (13050-13087, 33047-33048, 33149-33158, 33180-33187, 32998) differ by the read's first register.
2. Snapshot: through a dongle read each word by both starts; where they disagree, write nothing to it and say so. Whether the poll should start lower too follows from step 1.
3. Wording: device-diagnosis/scripts/python/sungrow_capability_test.py says 'put back and read back at its original value' on every transport; through a dongle nothing is read back. Check the integration's wording of the same outcome.
4. Simulator tests: a dongle that answers stale by first register.

Until then a capability test with the charge window through a dongle can zero an owner's switched-off schedule.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-19 11:28 CET (save): measured read only at bar12 and gerd (.testdata/t210/{measure.py,bar12.json,gerd.json}): the dump's blocks through the dongle equal the cable at all 487 holding addresses, single registers are wrong at 18 and 8; the first register decides. Built in the worktree /tmp/t210-wt (detached at efb2f7a, uncommitted; copy: .testdata/t210/fix.patch): the snapshot compares the single read with the dump's block through a dongle and leaves out what differs (TWO_ANSWERS); the report claims a readback only over a cable; tests. Capability tests green there, a dry run at bar12 leaves the five window words out. Tunnels down. Running: make check over T-188 (Issue templates from diagnoses) and T-201 (Diagnosis over TLS 516) in the main tree, log /tmp/gate-t188-t201.log. Next: green, commit those two; git apply the patch, run .testdata/t210/wiki.py from the root (raw note, source page, WiNet-S, restore, index, log), make check, commit, remove the worktree. Open: a refused block leaves nothing to compare; the integration's window sensors poll from 33208 and can show the stale copy (a task to file); a WiNet-S2 is unmeasured. Uncommitted: all of it.

2026-12-19 CET: done. The full gate passed in the worktree; the integration's own window sensors are T-211 (Window sensors behind dongle). A block the dongle refuses still leaves the single read unchecked; a WiNet-S2 beside a cable is unmeasured.
<!-- SECTION:NOTES:END -->
