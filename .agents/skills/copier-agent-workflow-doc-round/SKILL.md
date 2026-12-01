---
name: copier-agent-workflow-doc-round
description: Doc revision round: bring the docs folder (docs_dir), code comments and the .wiki/ pages in line with the code, one unit per session, then commit. Use for the recurring doc review, or when asked to revise the docs of a subject.
---

# Doc revision round

Project data (units, doc rules, traps, *Last executed* dates): the project's doc review doc,
here `backlog/recurring/review-docs.md`. The code (and the live system) is the source of truth.

1. Unit: the one named, else the oldest *Last executed*. One unit per session.
2. Each doc against the code: fix the doc; fix every code comment that contradicts the code.
   Code that looks wrong → new task (milestone Decision); the doc still describes it as it is.
3. Wiki: the doc's summary and the entity/concept pages it covers (`.wiki/AGENTS.md`).
4. A fixed comment that deploys with its file: roll it out; the review doc's *Traps* say
   which do. Push only when the maintainer says so.
5. Gate green; one commit per unit with the unit's *Last executed* date and the recurring
   task's status-log note and next `due_date`.
6. Report: docs changed, moved, tasks filed.
