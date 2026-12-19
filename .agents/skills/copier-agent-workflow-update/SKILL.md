---
name: copier-agent-workflow-update
description: Bring the working method and its tooling up to date: a newer copier-agent-workflow tag through copier update in a temp worktree (CHANGELOG, conflicts, manual steps, new or changed questions asked), then the newest releases of the tools setup.sh installs, checked to run on this host and reviewed for changes that affect the project (changelogs, seeded files). Use on its recurring schedule, when a template tag is out, or when setup.sh installed a new release.
---

# Update the method and its tools

Template first (it can change `setup.sh` and this skill). The method pins none of
its tools (`.agents/tools/setup.sh` moves each to its newest release on every run); a
project's own pins move by its install script or dependency bot.

## 1. Versions
- Template: `_commit` in `.copier-answers.yml` against the newest tag of `_src_path`
  (`git ls-remote --tags <url>`). Equal: skip part 2. Back to mainline (every answer asked
  again, local divergences reviewed) is skill copier-agent-workflow-mainline, not this one.
- Tools: the versions the last run noted (status log of the Recurring task) against what
  `bash .agents/tools/setup.sh` reports in part 3.

## 2. Template (`copier update`)
Shared worktrees are never clean and copier refuses a dirty tree, so this runs in a
temporary worktree. A project in Subversion (`vcs: svn`) has no worktrees: steps 1, 4 and 5 apply
as written, steps 2, 3, 6 and 7 are replaced by *Subversion* below.

1. Read CHANGELOG.md of the template from the recorded version to the target tag: what
   changed, what a project must do by hand (new answers, renamed files, migrations).
   Then compare the template's `copier.yml` at the recorded `_commit` and at the target tag
   (`git diff <old>..<tag> -- copier.yml` in a clone of `_src_path`): every new question, every
   question whose `choices` gained or lost an entry, and every stored answer that is no longer
   a valid choice. Ask the maintainer about each before step 3 (a multi-select question: the
   current answer preselected, new choices marked new); never pick for them. Not on every
   update: unchanged questions keep their answers. Answers kept in `backlog/config.yml` are
   asked the same way and changed there (a renamed label: `.agents/tools/rename_label.py <old> <new>`).
2. `S=$PWD && W=$(mktemp -d) && git worktree add --detach "$W" HEAD && cd "$W"`, chained
   with `&&`: if a step fails, nothing runs in the shared tree. Before step 3, `git rev-parse
   --show-toplevel` must print `$W`.
3. `copier update --trust --vcs-ref <tag> --defaults` (`--trust`: the template runs a task and
   migrations, which rename what the project owns, e.g. a task status; `--data key=value` for each
   answer the maintainer gave in step 1, e.g. `--data 'agents=["claude-code","cline","kilo"]'`; answers stay in `.copier-answers.yml`). With `core.fileMode=false` copier may stage mode changes
   of its files, either way (`git diff --cached --summary`): `git reset -q`; `setup.sh` in
   step 5 stages the bits the files need.
4. Conflicts (inline markers or `.rej`): keep the project's adaptations, take the template's
   generic changes; `git grep -n '^<<<<<<<\|^>>>>>>>'` must find nothing.
5. `bash .agents/tools/setup.sh` (newest releases, skill entries, MCP files: it runs stubs.py and
   mcp.py), `python3 backlog/tools/derive.py`, the CHANGELOG's manual steps; `git diff
   .agents/AGENTS.skeleton.md` shows what changed in the AGENTS.md skeleton: carry it into
   AGENTS.md (never overwritten). With the `devcontainer` answer copier's task re-rendered
   `.devcontainer/devcontainer.json` (`.agents/tools/devcontainer.py`); when it refused, or copier
   merged a devcontainer.json from before the layers into it (conflict markers), move that file's
   own entries into `.devcontainer/project.jsonc`, delete it, run `devcontainer.py`. A changed
   devcontainer.json needs a rebuild: tell the maintainer. A changed `agents` answer changes the
   devcontainer extensions, guard plugins and MCP files: name the added and removed agents in the
   report, and that their extensions appear only after the rebuild. Then stage everything (`git add -A`) and run `setup.sh`
   once more: a file copier deleted stays in the index until staged, and a test that lists
   files by `git ls-files` fails on it; and with `core.fileMode=false`, `git add` drops the
   executable bit of a new file, which the pre-commit hook refuses and the second run stages.
   A new folder of the template's code (`.agents/guards/`) fails a project linter that
   excludes only the older ones (`.agents/tools/`): exclude it the same way. Then the gate
   (`backlog/tools/check.py` included). Auto mode's classifier denies `setup.sh` (it writes the
   keep-alive rule into the user's Claude Code settings); the `permissions.ask` rule mcp.py puts
   into `.claude/settings.json` makes Claude Code ask the maintainer instead. Denied anyway (the
   rule came in during this session): make that call the last one of the turn, Claude Code then
   shows it to the maintainer; never work around the denial. The worktree lacks the gitignored folders the gate needs (`node_modules/`, a virtualenv), and
   the gate fails on them (tsc, a missing module): link each from the shared tree for the run
   (`ln -s "$S/node_modules" .`) and remove the links right after it (`rm node_modules`, no
   slash). A `dir/` ignore pattern does not match a symlink: left in place, the link is an
   untracked file a commit can take, and `git worktree remove` refuses. Answers kept in
   `backlog/config.yml` (labels, docs_dir, skill_dirs, claude_skill_links) change there, not
   with `--data`. Nested copies (`nested_copies` in backlog/config.yml) get the
   same update in their folder (`copier update` there), in the same worktree and commit.
6. Commit there ("Method <old> -> <tag>: …"), then in the shared worktree:
   `git merge --ff-only <sha>` (`git -c submodule.recurse=false …` when submodule.recurse is
   set: it would reset a moved submodule); `git worktree remove "$W"` (`--force` for a worktree
   holding submodules, after checking it and them clean). Push only when asked.
   The fast-forward fails when another session committed meanwhile: a fresh worktree at the
   new HEAD, `git cherry-pick --no-commit <sha>` (a conflict in `backlog/SUMMARY.md`: take
   either side), `python3 backlog/tools/summary.py`, the backlog check, commit with the same
   message, fast-forward that, remove both worktrees.
   It also fails on another session's uncommitted edit to a file the commit changes. A
   generated file (`backlog/SUMMARY.md`): save a copy, `git checkout -- <file>`,
   fast-forward, regenerate it (`summary.py`), which keeps their task edits in it; any other
   file: wait for that session to commit.
7. `wiki_lint` after the fast-forward: the llmwiki MCP server reads the shared tree's `.wiki/`,
   never the worktree's (in the worktree: `python3 .wiki/tools/check.py`).

### Subversion
`.agents/tools/svn_update.py` lends copier a temporary git repository seeded with the working
copy's versioned files (those over 1 MiB left out).
- `svn update` first: `start` refuses a working copy that is behind.
- Instead of steps 2 and 3: `python3 .agents/tools/svn_update.py start <tag> [--data key=value …]`
  (the answers of step 1). It runs `copier update --trust --defaults --vcs-ref <tag>` in the
  temporary repository, prints its path and lists conflicts. Uncommitted changes of the working
  copy travel with the seed and are named: they come back merged, so commit or name them.
- Step 4 there: it is an ordinary git repository (`git diff HEAD`, `git grep -n '^<<<<<<<\|^>>>>>>>'`);
  a nested copy's `copier update` runs in its folder there. Giving up: `svn_update.py abort <path>`.
- `python3 .agents/tools/svn_update.py finish <path>`: writes the changed files into the working
  copy, `svn add`s the new and `svn rm`s the removed ones. It refuses while a conflict is left, and
  when a file it would write changed in the working copy since `start` (nothing is written:
  abort, start again).
- Step 5 in the working copy (`setup.sh`, `derive.py`, the manual steps; `svn diff
  .agents/AGENTS.skeleton.md`), `svn add` what `setup.sh` wrote new (`svn status`), then
  `bash .agents/tools/precommit.sh` and the gate.
- Instead of step 6: `svn commit <the update's paths> -F "$MSG"` ("Method <old> -> <tag>: …"),
  only when asked (AGENTS.workflow.md, Subversion). Step 7: `wiki_lint` after `finish`.
- A project rendered before the svn mode has neither the script nor `backlog/tools/vcs.py`: the
  template's README (*SVN projects*, Update) says how to copy both in once.

## 3. Tools
1. `bash .agents/tools/setup.sh` in the shared tree (skip if part 2 just ran it there).
2. Enumerate the tools from where they are installed and adapted, never from a list here:
   - what `setup.sh` installs (its `ensure_*` functions);
   - anthropics/claude-code#31005: once Claude Code reads `.agents/skills/`, the
     `.claude/skills/` entries go (REMOVE-WHEN in `backlog/tools/stubs.py`, upstream);
   - editor extensions in the devcontainer config;
   - files seeded from an upstream template: `git grep -n '^Seed: '`.
3. Each installed tool runs on this host (`<tool> --version` exits 0, on the PATH the agents
   get). One that does not (a binary for another libc, a missing runtime, a tool off PATH) is
   broken here whatever its version: fix it now or file a task.
4. Per tool: the upstream changelog from the last noted version to the installed one. Note
   what touches features the project relies on (Backlog.md: id locking, config keys,
   frontmatter fields, drafts; llmwiki: schema template, MCP instructions, ingest; extensions:
   what they display).
5. Per seeded file: diff the upstream template at the new version against the version in its
   `Seed:` line; carry over what applies, then bump the `Seed:` line.
6. Breaking or useful change → fix it now or file a task.

## 4. Session cost (Claude Code)
Every turn re-reads what a session sends before its first word, and a new Claude Code release
or connector adds to it unasked. The how is `.agents/tools/sessionCost.py`'s docstring.
1. `python3 .agents/tools/sessionCost.py history`: the newest sessions against those of the
   last run (status log). Grown, or never looked at: `breakdown <newest transcript> --skills`.
2. Propose to the maintainer what the project never uses (Artifacts, claude.ai connectors,
   skills of a plugin or a source); hiding it is the maintainer's call, made in
   `.claude/settings.json`, and the report says that a project can only turn these off.
3. `python3 .agents/tools/sessionCost.py overrides` when the settings hold `skillOverrides`:
   a key naming no skill (a renamed one) is ignored without a word; fix it to the listed name.

## 5. Finish
Gate green; tool changes in their own commit (part 2 committed its own). The Recurring task's
status log notes the template version, each tool's version and the session's first-call
tokens; set its next `due_date`.

Report: template old → new (manual steps, conflicts and how they were resolved); per tool:
last noted → installed, runs here or not, what matters, what was done; the session cost and
what is proposed to hide.
