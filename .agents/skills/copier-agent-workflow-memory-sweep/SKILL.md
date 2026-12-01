---
name: copier-agent-workflow-memory-sweep
description: Empty the agent's auto-memory inbox: move each saved fact to the wiki, a doc, a skill or a rule, then delete it. Use for the recurring memory sweep or when the memory index grows.
---

# Memory sweep

Where the memory lives: the project's AGENTS.md (or the agent's memory directory).

1. Read the memory index and every fact file.
2. Per fact, by kind (the project's AGENTS.md *where knowledge goes*):
   - a finding (trap, measured or system behaviour, cited external fact) → a wiki page
     (entity or concept), with its evidence;
   - design or how-to people need → the doc it concerns;
   - a procedure → a skill; a working rule → AGENTS.md (a generic one: an upstream change of
     AGENTS.workflow.md, which a project never edits);
   - already there, wrong, or only about one session → nothing to move.
3. Delete the moved or obsolete fact and its index line.
4. Gate green; one commit with the target files (memory itself is usually not tracked), plus
   the recurring task's status-log note and next `due_date`.
5. Report: each fact and where it went.
