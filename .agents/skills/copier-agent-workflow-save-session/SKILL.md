---
name: copier-agent-workflow-save-session
description: Save a session's state without closing it: status logs of the tasks it worked on, its findings into the wiki; no gate, no commit. Use when the maintainer says to save or checkpoint the session, and when the keep-alive job asks for it.
---

# Save a session

What a crash, a compaction or a long break would lose: the state that lives only in the
conversation. A save writes files and nothing else; housekeeping, archiving, the gate and the
commit stay with copier-agent-workflow-close-session. Rules: backlog/AGENTS.md and the root
AGENTS.md.

1. **What is new**: the work since this session's last save. Nothing new: stop, write nothing.
2. **Status logs**: every task worked on since then, one note each
   (`backlog task edit <id> --append-notes`): done, running (command + log path), next step,
   resume command, uncommitted files. The state as it is now, so that a new session can go on
   from the note alone. Unfinished work that belongs to no task becomes one
   (`backlog task create`, then `python3 backlog/tools/derive.py`).
3. **Findings**: a trap, measured behaviour or a cited external fact the session found and no
   page holds yet goes to the wiki AGENTS.md names for it: the page, its index line, a log
   entry, then `wiki_lint` (without the server: `python3 .wiki/tools/check.py`). What belongs
   in a doc, a rule or a skill is not written by a save: name it in the task's note as owed.
4. **Never in a save**: drafts, archiving, the gate, a commit, a push, a question to the
   maintainer; a file with another session's uncommitted edits waits for the next save.

Reply:
- Quiet (the keep-alive job calls it): no text before or between the tool calls; the reply
  is the one line the job names: the tasks noted as `T-### (brief)`, the wiki pages by slug,
  a failed step's reason after them; "nothing to save" when step 1 found nothing.
- Asked for by the maintainer: at most three lines: the tasks noted, the pages written, what
  is owed (docs, rules, uncommitted files).
