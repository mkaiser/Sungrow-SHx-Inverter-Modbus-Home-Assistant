---
name: copier-agent-workflow-method-update
description: Move a project to a newer copier-agent-workflow version: read the CHANGELOG, run copier update in a temp worktree, resolve conflicts keeping local adaptations, regenerate, gate, commit. Use when a new template version is out.
---

# Update the method

The project's version: `_commit` in `.copier-answers.yml`. Shared worktrees are never clean
and copier refuses a dirty tree, so the update runs in a temporary worktree.

1. Read CHANGELOG.md of the template from the recorded version to the target tag: what
   changed, what a project must do by hand (new answers, renamed files, migrations).
2. `W=$(mktemp -d); git worktree add --detach "$W" HEAD; cd "$W"`
3. `copier update --vcs-ref <tag> --defaults` (`--data key=value` for new questions; answers
   stay in `.copier-answers.yml`).
4. Conflicts (inline markers or `.rej`): keep the project's adaptations, take the template's
   generic changes; `git grep -n '^<<<<<<<\|^>>>>>>>'` must find nothing.
5. `bash .agents/tools/setup.sh` (newest releases, skill entries, MCP files: it runs stubs.py and
   mcp.py), `python3 backlog/tools/derive.py`, the CHANGELOG's manual steps; `git diff
   .agents/AGENTS.skeleton.md` shows what changed in the AGENTS.md skeleton: carry it into
   AGENTS.md (never overwritten); then the gate (`backlog/tools/check.py` included). Answers
   kept in `backlog/config.yml` (labels, docs_dir, skill_dirs, claude_skill_links) change
   there, not with `--data`.
6. Commit there ("Method <old> -> <tag>: …"), then in the shared worktree:
   `git merge --ff-only <sha>`; `git worktree remove "$W"`. Push only when asked.
   The fast-forward fails when another session committed meanwhile: a fresh worktree at the
   new HEAD, `git cherry-pick --no-commit <sha>` (a conflict in `backlog/SUMMARY.md`: take
   either side), `python3 backlog/tools/summary.py`, the backlog check, commit with the same
   message, fast-forward that, remove both worktrees.
7. `wiki_lint` after the fast-forward: the llmwiki MCP server reads the shared tree's `.wiki/`,
   never the worktree's (in the worktree: `python3 .wiki/tools/check.py`).
8. Report: version change, manual steps done, conflicts and how they were resolved.
