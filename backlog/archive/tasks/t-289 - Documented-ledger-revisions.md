---
id: T-289
title: Documented ledger revisions
status: Ready
assignee: []
created_date: '2026-12-27T12:21:18Z'
updated_date: '2026-12-28T00:47:49Z'
field_updated_at:
  content: '2026-12-28T00:47:49.346Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 145000
workflow_history:
  - at: '2026-12-27T12:21:18Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how the documented ledger forgets a verdict its engine no longer gives, and settles a dispute.

documented_ledger.py has no revisions: documented.py changed its judging since (the _moved_meanwhile change), and a kept NO_EFFECT from before stays in CONTRADICTED. One NO_EFFECT followed by any number of CONFIRMED is never established, and attempts counts only non-measured verdicts, so auto repeat keeps writing the device until the old run ages out (50 runs, 30 days). And fold shows the last verdict: CONFIRMED followed by a run that skipped the check as established reads 'not run', so the results card and the passed counter drop it (reproduced inline by the reviewer; no test). MAX_ATTEMPTS and the awaited/due/given-up logic exist three times (ledger.py, documented_ledger.py, wallbox/ledger.py) with three rules for 'established'. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Per-check revisions as coverage.CHECK_REVISIONS and ledger.run_revision, plus a measured-but-open run counting toward MAX_ATTEMPTS (the reviewer's recommendation).
(b) The newest N agreeing runs settle a dispute.
The fold showing the newest verdict of a run that tried the check is a fix either way.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (a). documented_ledger.py gets per-check revisions as coverage.CHECK_REVISIONS and ledger.run_revision do it (the _moved_meanwhile change is the first bump); a measured-but-open run counts toward MAX_ATTEMPTS; the fold shows the newest verdict of a run that tried the check (CONFIRMED followed by a run that skipped it as established stays CONFIRMED), with a test. MAX_ATTEMPTS and the awaited/due/given-up logic exist three times (capability_test/ledger.py, documented_ledger.py, wallbox/ledger.py): one shared module the three use.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 01:41 CET: implemented (a). src/sungrow_modbus/attempts.py: MAX_ATTEMPTS, spent, waited_for, used by the three ledgers (what counts as a try stays each ledger's own: the shapes differ). documented_ledger: CHECK_REVISIONS by device and check (2 for the three effect checks _moved_meanwhile judges), block carries 'revisions', checks() settles and counts only current-revision runs, an open check counts every tried run, 'last' is the newest verdict of a run that tried, each kept verdict carries its revision (additive in the published section). Six tests. Gate running.

2026-12-28 01:47 CET: make check green (14987 passed); done.
<!-- SECTION:NOTES:END -->
