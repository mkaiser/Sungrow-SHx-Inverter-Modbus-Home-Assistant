---
name: copier-agent-workflow-mainline
description: Rebase the project's copy of the method onto copier-agent-workflow (newest tag): every copier question asked again, the template rendered as on a first copy (copier recopy in a temp worktree), every local divergence of a template file reviewed with the maintainer (drop, move into a project file, keep and upload), write-once files compared with a fresh render, stale files removed. Use when asked to bring the project back to mainline or start over, or once when a release's CHANGELOG says so.
---

# Back to mainline

The template rendered as on a first copy, every answer asked again, every place the project's
copy of a template file differs from it reviewed with the maintainer. The project ends with as
few divergences as possible, each one known. A plain version bump is skill
copier-agent-workflow-update; this skill replaces its part 2 (the template) for one run, and
that skill's parts 3–5 (tools, session cost, finish) still apply on their schedule.

1. Target: the newest tag of `_src_path` (`git ls-remote --tags <url>`), also when it is the
   recorded `_commit`. Read the template's CHANGELOG.md from `_commit` to the tag (manual steps
   for step 6). When this skill came in by an update just done, re-read it: the copy loaded
   before the update is the old one.
2. Ask the maintainer every question of the template's `copier.yml` at the tag, in one round
   where the agent's question tool allows (the current answer preselected, new questions and
   new choices marked new; a multi-select question as a multi-select): skip those a `when:`
   turns off and computed ones (`when: false`). Answers kept in `backlog/config.yml` (labels,
   docs_dir, skill_dirs, claude_skill_links) are asked the same way and change there; a renamed
   label moves with `python3 .agents/tools/rename_label.py <old> <new>` (config.yml and every task).
3. (Subversion: `python3 .agents/tools/svn_update.py start --recopy <tag> --data key=value …`
   runs the recopy in a temporary git repository; review there, then `finish <path>`, as in
   copier-agent-workflow-update, *Subversion*.) Temporary worktree as in copier-agent-workflow-update, part 2, step 2
   (`S=$PWD && W=$(mktemp -d) && git worktree add --detach "$W" HEAD && cd "$W"`); then
   `copier recopy --trust --force --vcs-ref <tag> --data key=value …` with every answer of
   step 2 (`--force`: overwrite without asking, which copier needs without a terminal; it keeps
   the `_skip_if_exists` files of `copier.yml`; it runs `_tasks`, not `_migrations`: a
   migration the CHANGELOG names between `_commit` and the tag runs by hand). `git reset -q`
   when copier staged mode changes.
4. `git status` / `git diff HEAD` now lists every divergence of a template file. Group them
   (by file or purpose) and ask the maintainer per group:
   - drop: the template's version stays;
   - move: into a file the project owns: `.devcontainer/project.jsonc` (devcontainer),
     `.agents/mcp.json` (MCP servers), AGENTS.md (rules), a project skill in
     `.agents/skills/<name>/`, a guard module in `.agents/guards/`; then restore the template file;
   - keep: `git checkout HEAD -- <file>` (or `git restore -p -s HEAD`); a generic fix goes
     upstream (skill copier-agent-workflow-upload), so the divergence ends with a release.
   The changes the new answers and the tag bring are no divergences: name them, no question.
5. The `_skip_if_exists` files were not touched: render the template fresh
   (`T=$(mktemp -d) && copier copy --trust --defaults --vcs-ref <tag> --data-file <answers> <_src_path> "$T"`,
   the answers of step 2 as YAML without copier's `_` keys) and diff each against the
   project's copy: report what the template has and the project lacks (a `mkdir` in the
   Dockerfile, a rule in the AGENTS.md skeleton) and carry over what the maintainer accepts;
   the project's own rules there stay. The same render names stale files: a tracked file in
   the method's folders (`.agents/tools/`, `backlog/tools/`, `.wiki/tools/`, `.githooks/`,
   `.agents/skills/copier-agent-workflow-*` and their `.claude/skills/` entries) that the
   render lacks was dropped by an older release: delete it after asking. `.agents/guards/`
   and `.agents/skills/` also hold the project's own modules and skills: not stale.
6. copier-agent-workflow-update, part 2, steps 5–7: `setup.sh`, `derive.py`, the CHANGELOG's
   manual steps, the devcontainer, the gate, commit there ("Mainline <old> -> <tag>: …", the
   answers changed and the kept divergences named), fast-forward, remove the worktree,
   `wiki_lint`. A `setup.sh` run in the worktree points per-user MCP files (Cline's) at it:
   run `python3 .agents/tools/mcp.py` in the shared tree after the fast-forward.
7. Report: answers changed, divergences dropped / moved / kept, write-once files carried over,
   stale files deleted, rebuild needed or not. Note the run in the status log of the
   update skill's Recurring task.
