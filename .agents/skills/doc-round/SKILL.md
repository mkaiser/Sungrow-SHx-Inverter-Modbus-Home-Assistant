---
name: doc-round
description: Doc revision round: bring doc/, code comments and the .wiki/ graph in line with the code for one or more subjects, then commit. Also use when updating .wiki/ after any doc change.
---

# Doc revision round

Project data (units, doc rules, traps, *Last executed* dates): the project's doc review doc,
here `backlog/docs/review-docs.md`. The code (and the live system) is the source of truth.

1. Unit: the one named, else the oldest *Last executed*. One unit per session.
2. Each doc against the code: fix the doc; fix every code comment that contradicts the code.
   Code that looks wrong → new task (milestone Decision); the doc still describes it as it is.
3. Wiki: the doc's summary and the entity/concept pages it covers (`.wiki/AGENTS.md`, incl.
   the forced-ingest trap).
4. A fixed comment that deploys (block scalars, node userData): roll it out; the project's
   traps say which ones do. Push only when the maintainer says so.
5. Gate green; one commit per unit with the unit's *Last executed* date and the recurring
   task's status-log note and next `due_date`.
6. Report: docs changed, moved, tasks filed.
