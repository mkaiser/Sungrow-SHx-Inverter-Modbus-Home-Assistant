---
name: copier-agent-workflow-review-code
description: Code review round, one unit of the project's code per session, longest unreviewed first; fix what is minor, file decisions as tasks. Use for the recurring code review or when asked to review part of the code.
---

# Code review round

Project data (units, per-file checklist, traps, *Last executed* dates): the project's code
review doc, here `backlog/recurring/review-code.md`. Rules: AGENTS.md, AGENTS.workflow.md.
"Code" is what AGENTS.md *Code* names: source, but also a CAD design, configs or scripts;
the review doc's units and checklist say what a review means there.

1. Unit: the one named, else the oldest *Last executed*. One unit per session.
2. Every file of the unit, by the doc's checklist; always also:
   - dead code (confirm with a repo-wide `git grep` before deleting), expired `REMOVE-WHEN`
     markers;
   - repetition: code that does the same thing with small variations, here or in another
     unit (`git grep` for its distinctive lines), becomes one function, or one table the
     variations are rows of; leave it when the copies are expected to diverge;
   - comments: the why, current state only; fix the ones contradicting the code;
   - a test for what changed, where the project has one, that fails with the fix reverted.
3. Minor issue → fix it now. Needs a decision → new task (milestone Decision, the options in
   its body), then move on.
4. Content that deploys with its file (the review doc's *Traps* name which): roll it out and
   verify it where it runs; push only when the maintainer says so.
5. Gate green; one commit per unit with: the docs and wiki pages the change made wrong, the
   unit's *Last executed* date, and the recurring task's status-log note and next `due_date`
   (`backlog task edit <id> --append-notes … --due-date <next>`).
6. Report: fixed, deleted, tasks filed, tests run and their results.
