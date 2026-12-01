---
name: copier-agent-workflow-close-session
description: Close a working session: status logs of touched tasks, findings where they are read, backlog housekeeping, archive what is spent, gate, commit, report. Use when the maintainer says to close, wrap up or pause.
---

# Close a session

Rules: backlog/AGENTS.md and the root AGENTS.md. In order, finished or paused:

1. **Status logs**: every task you touched, `--append-notes`: done, changed, next,
   uncommitted.
2. **Knowledge where it is read**: each finding to the place AGENTS.md sends its kind
   (a trap or measured behaviour → a wiki page; design or how-to → its doc; a procedure →
   a skill), so nothing lives only in the conversation.
3. **Backlog housekeeping** (skill copier-agent-workflow-backlog-housekeeping), drafts left
   standing unless asked; where AGENTS.md says so, ask the maintainer whether to take them in.
4. **Delete what is spent**: archive done tasks; delete working files and stale handovers.
5. **Gate**: the full gate, timeout well above its run time; read the exit code.
6. **Commit** your own paths by the commit procedure in AGENTS.md. Never push unasked.
7. **Report**: the time (`date '+%Y-%m-%d %H:%M %Z'`), what changed, what is uncommitted
   and why, others' work left standing, the drafts standing (one line each), the one thing
   to start next.
