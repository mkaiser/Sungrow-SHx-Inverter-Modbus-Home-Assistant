---
name: method-update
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
5. `python3 backlog/tools/stubs.py`, `python3 backlog/tools/derive.py`, the CHANGELOG's
   manual steps, then the gate (`backlog/tools/check.py` included).
6. Commit there ("Method <old> -> <tag>: …"), then in the shared worktree:
   `git merge --ff-only <sha>`; `git worktree remove "$W"`. Push only when asked.
7. Report: version change, manual steps done, conflicts and how they were resolved.
