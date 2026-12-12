---
id: T-183
title: Wallbox never-run rows
status: Ready
assignee: []
created_date: '2026-12-12T23:17:47Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
ordinal: 65000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The wallbox's enable and below-minimum checks are only ever recorded as never done (wallbox/capability_test.py ENABLE_NEVER, BELOW_MINIMUM_NEVER; wallbox/ledger.py NEVER_RUN). Since e7e9ce5 auto repeat no longer waits for them, but wallbox/ledger.py summary_rows still adds both to the inverter ledger's summary, so on a standalone wallbox the page's progress (ledger.progress: established/total) can never reach its total and the counters (ledger.counts) keep two rows in not_run for ever. Labels exist for both rows (capability_test/labels.py), so showing them looks intended.

Options:
1. Keep the rows, leave them out of progress and counts (a row kind of its own, e.g. policy) [recommended: the page still says the charge point is never disabled, and the figure can reach its total].
2. Drop the two rows from summary_rows; the document's still_missing keeps the reason.
3. Keep as is.
<!-- SECTION:DESCRIPTION:END -->
