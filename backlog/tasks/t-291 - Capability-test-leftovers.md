---
id: T-291
title: Capability test leftovers
status: Decision
assignee: []
created_date: '2026-12-27T12:21:19Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: low
ordinal: 147000
workflow_history:
  - at: '2026-12-27T12:21:19Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide four small things the code review left open in the capability test.

Found in the code review of 2026-12-27, T-127 (Code review round).
1. documented.py's Control.readback == 'unproven' (with UNVERIFIED, Outcome.unverified, the code-3 branch in _settle, 'unverified' in documented_ledger) is declared only by the test's table; no device table has it and the Logger's is T-121 (Logger capability test). With effect=None such a control would record MATCH 'read back' without a read. Remove until that task needs it, or keep and fix that branch. Port.fresh/read_fresh likewise: the only production port has fresh = False.
2. ledger.markdown and _source are used by one test assertion; the wiki still describes a notification rewritten after each run. Delete with that sentence, or name the caller it waits for. verdicts.NO_WINDOW is produced by nothing (labels.py and ledger.py still map it): remove unless kept documents carry it. Options.run_budget is set by one test only.
3. restore.py drops a snapshot field that has no probe without a row or exit 5, so a leftover saved before a field was renamed reads as fully restored: emit a not-restored row, or state that leftovers do not survive a rename.
4. plausibility_relations.SocDirection accumulates energy while the level cannot move (1.2 kWh trickled in at 100 %, then a 1 % drop reads as a finding, for good): reset the integral at 100 % and at the minimum, or bound its age. No reading shows a pack doing this.
Also: the revision comments in coverage.py carry dates as a decision log; say whether they are exempt from 'no history, no dates'.
<!-- SECTION:DESCRIPTION:END -->
