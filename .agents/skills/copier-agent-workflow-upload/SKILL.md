---
name: copier-agent-workflow-upload
description: Carry a change of the method from a project into copier-agent-workflow: collect the project's upstream tasks and local divergences of template files, apply them generically in a temporary clone of the template (CHANGELOG, migration, test), commit, and push or release only after the maintainer's OK; then bring it back with the update skill. Use when a method file needs a fix, after a mainline run kept a divergence, or when asked to upload or upstream a change.
---

# Upload a change into the template

The other direction of copier-agent-workflow-update: a project never edits the method's files
for good (AGENTS.workflow.md, the copied tools and skills); a change goes into the template and
comes back by an update. The project's AGENTS.md decides who may push to the template and
whether issues or pull requests are used; without a say there, never open either.

## 1. Collect
- Open tasks of the template: `backlog task list --plain --max-count 500 -l upstream`, those naming
  copier-agent-workflow (their prepared fix in the body).
- Divergences: a method file that differs from the template at the recorded `_commit`
  (render it: `T=$(mktemp -d) && copier copy --trust --defaults --vcs-ref <_commit> --data-file <answers> <_src_path> "$T"`,
  the answers without copier's `_` keys, then diff), a divergence a mainline run kept
  (skill copier-agent-workflow-mainline), or what the maintainer names.
- Show the list; the maintainer picks what goes up now.

## 2. Apply in a clone
1. `C=$(mktemp -d) && git clone <_src_path as a URL> "$C"` (`gh:o/r` is
   `https://github.com/o/r`); work on its default branch, pulled fresh.
2. Make each change generic: no project names, paths, hosts or credentials; the files under
   `_subdirectory` (`template/`), `.jinja` where an answer changes the text; a rename of
   something projects own ships a migration (`_migrations` in `copier.yml`, idempotent); a
   new question gets a default that keeps existing projects as they are.
3. `CHANGELOG.md`, section *Unreleased*: what changed and why, and `Manual:` for what a project
   must do by hand. Docs of the template (`README.md`) where the change shows.
4. The template's tests (`tests/`, e.g. `bash tests/test_template.sh`; minutes: say the
   expected wait) must pass; a new behaviour gets a test line.
5. One commit per change, the message carrying the why.

## 3. Publish (after asking)
- Show the commits (`git log --stat origin/HEAD..`) and ask before `git push`; without push
  rights: `git format-patch origin/HEAD` for the maintainer.
- A release only when the maintainer says so: *Unreleased* becomes `## vX.Y.Z` (minor for
  new features or questions, patch for fixes), commit "vX.Y.Z: <summary>",
  `git tag -a vX.Y.Z -m "vX.Y.Z: <summary>"`, push the branch and the tag.

## 4. Back in the project
- Released: run copier-agent-workflow-update to the new tag; then archive the tasks it closes
  and delete the local workaround (its `REMOVE-WHEN` names the task).
- Not released yet: each task gets `requires: "upstream-release: copier-agent-workflow > <current tag>"`
  and a status-log note with the commit; `python3 backlog/tools/derive.py`.
- Remove the clone (`rm -rf "$C"`). Report: what went up (commits, tag), what waits.
