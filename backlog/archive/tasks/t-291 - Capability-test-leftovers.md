---
id: T-291
title: Capability test leftovers
status: Done
assignee: []
created_date: '2026-12-27T12:21:19Z'
updated_date: '2026-12-28T01:00:51Z'
field_updated_at:
  content: '2026-12-28T01:00:51.601Z'
  status: '2026-12-28T01:00:51.601Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 147000
workflow_history:
  - at: '2026-12-27T12:21:19Z'
    status: Ready
  - at: '2026-12-28T01:00:51Z'
    from: Ready
    status: Done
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
6. From T-296 (Capability test drivers): wallbox_capability_test.py and repairs.py handle wct.ENABLED in touched, which no current run produces; only a leftover saved by an older version carries it. Whether such a leftover is still served is the maintainer's to say.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. 1. Delete documented.py's Control.readback == 'unproven', UNVERIFIED, Outcome.unverified, the code-3 branch in _settle, 'unverified' in documented_ledger, and Port.fresh/read_fresh; T-121 (Logger capability test) brings back what it needs. Before deleting confirm each is reached only from the test's table (counted by name only on 2026-12-27).
2. Delete ledger.markdown and _source with their assertions (tests/test_capability_ledger.py, tests/test_plausibility.py) and the wiki's sentence about a notification rewritten after each run; verdicts.NO_WINDOW with its mappings in labels.py and ledger.py (no document in device-diagnosis/results carries its text); Options.run_budget.
3. restore.py: a snapshot field without a probe gives a not-restored row and exit 5, not silence.
4. plausibility_relations.SocDirection: reset the energy integral at 100 % and at the minimum level.
5. coverage.py's revision comments: the dates go, the reasons stay.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 02:00 CET: done as decided. Item 3 narrower than its wording: an unknown snapshot field is a not-restored row and exit 5 unless the snapshot's change log shows the run never wrote it; then it is only named in the report (an exit 5 that no restore could ever clear, for a register nobody wrote). Item 2 also removed thresholds.RUN_BUDGET, which only the option used; the budget test now moves the deadlines itself. Item 4 reads battery_min_soc where the device has it (added to plausibility.FIELDS, not to the check's fields). The description's item 6 (wct.ENABLED in touched) was not decided and is untouched. make check exit 0, 14994 passed.
<!-- SECTION:NOTES:END -->
