---
name: copier-agent-workflow-backlog-housekeeping
description: Revise the backlog (Backlog.md tasks): take in the maintainer's drafts with them, archive what is done or decided, take in new issues, reorder Next, report due recurring tasks; audit mode for the recurring backlog audit. Use when asked to revise the backlog, for the recurring backlog audit, and when closing a session.
---

# Revise the backlog

Rules: backlog/AGENTS.md. Project specifics (gate, commits, tracker, where knowledge goes):
the root AGENTS.md. This adds only the order.

1. **Drafts** (`backlog draft list --plain`), only when the maintainer asked for this skill
   by name and the session is interactive. One at a time: say what you read it to mean and
   what you would make of it (task with milestone and labels, or nothing); they settle it;
   then `backlog draft promote <id>` and edit, or archive it. Never guess. Otherwise leave
   them and list them in the report.
2. **Close what is done or decided**, by evidence, never by how the text reads:
   - done: `git log` since the last revision, the code/test/doc the task names, the issue;
   - decided: write the decision where AGENTS.md sends that kind of knowledge first, then
     archive. An archived task with its decision recorded nowhere comes back.
   - Before deleting an expensive result, check the docs hold it, cited.
   - `backlog task archive <id>`; remove it from other tasks' `dependencies`.
3. **Forward looking**: a description's first line is one sentence; detail goes into the
   body. Drop narrative and what the code already does.
4. **Order**: Next by priority (`--ordinal`); elsewhere: release needs, startable now,
   then the rest, whose status says what it waits on. Rate each task whose stakes changed
   (`--priority high|medium|low`: a security hole, data at risk, or many tasks unblocked rate
   high); SUMMARY.md's *Start now* follows it. Check each waiting status against its
   reasons (`next.py --waiting <status>`): a `go:` given, an `upstream-release:` out, an
   `event:` happened, `hands:` available, an `on-demand:` need come: drop the entry,
   derive.py.
5. **New work**: issues updated since the last revision in the tracker; work on this
   project becomes a task carrying the issue `#number`. Check status logs for finished work.
6. **Recurring**: report every Recurring task whose `due_date` has passed, and the event
   triggers (`requires:` `event:`) that happened since the last revision; run them or say why not.
7. **Audit** (the recurring backlog audit, or when asked):
   - Scope: every task not updated since the last audit; every open task when the maintainer
     asks for a full one. A Recurring task: only its trigger, `due_date` and skill name.
   - Each task gets a row: keep / rewrite / merge / close, with evidence (git, code, docs, live
     system), its priority (kept or changed) and its dependency changes, in the audit task's notes.
   - Dependencies, over all open tasks whatever the scope: a body that says it waits on, follows
     or is blocked by another task without the link; a link whose reason is gone; a cycle; two
     tasks about one subject (merge, or say why not); a `requires:` need several tasks share (an
     event task, backlog/AGENTS.md *Super tasks*) or that an open task delivers (a dependency).
   - The maintainer settles the rows; then apply them, run `derive.py` and move the audit
     task's `due_date` on.
8. **Never**: secrets, private contact data, history in descriptions.

Done means: `python3 backlog/tools/check.py` and the gate green; one commit (backlog plus
any decision recorded); a report: each draft's fate, what closed with its evidence, what
came in, what could not be decided and what would decide it, others' changes left out.
