---
id: T-289
title: Documented ledger revisions
status: Decision
assignee: []
created_date: '2026-12-27T12:21:18Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 145000
workflow_history:
  - at: '2026-12-27T12:21:18Z'
    status: Ready
parent_task_id: T-313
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
