---
name: copier-agent-workflow-port-method
description: Finish moving a project onto copier-agent-workflow after `copier copy`: AGENTS.md with the maintainer, tools, gate wiring, wiki, migrating the existing todo list into tasks, recurring tasks. Use once per project.
---

# Port a project onto the method

`copier copy` has written the generic files and `backlog/config.yml` from the answers; a file
it overwrote shows in `git diff`. What copier cannot do, with the maintainer, one commit per
step:

0. **Vendored layers first**: update every layer vendored into the project (submodule,
   subtree) to its newest version and read its changelog for project follow-ups before step 1:
   a layer already on the method may ship what the later steps would otherwise hand-build
   (includes, skills, wiki, gate). Temporary worktree: `git worktree add --detach` under `~/`
   when `../` is not writable; init only the submodules the port needs; fast-forward with
   `git -c submodule.recurse=false merge --ff-only` when submodule.recurse is set;
   `git worktree remove --force` for one holding submodules, after checking it and them clean.
1. **AGENTS.md**: fill it from `.agents/AGENTS.skeleton.md` together (project, gate, tracker,
   git rules, code rules, where docs live, where knowledge goes). Move rules from an older
   CLAUDE.md/AGENTS.md in; delete what AGENTS.workflow.md already says; merge back the
   project specifics of any skill copier overwrote. Keep it short and itemized.
2. **Tools**: `.agents/tools/setup.sh` (upstream-owned) installs uv, gh, copier, Backlog.md,
   llmwiki (built, `llmwiki-mcp` on PATH) and the CLIs of the chosen `agents`, each at its
   newest release on every run; it sets `core.hooksPath .githooks`, writes the skill entries
   (`stubs.py`), the agents' MCP files (`mcp.py`) and their pre-tool hook (`guard.py --write`). Call it from the project's install
   script, or from the devcontainer (`devcontainer` answer: its base layer calls it post-create
   and post-start); never copy its functions. Needs Linux or WSL, bash, Node.js 22+, Python 3, git, curl; a global
   npm install falls back to sudo. The VS Code extension `ysamlan.vscode-backlog-md` shows
   the board (recommended by `.vscode/extensions.json`, or the devcontainer's extensions).
   MCP servers: one list, `.agents/mcp.json` (project-owned; `readOnlyTools` per server are
   allowed without asking, `agents` limits a server); `python3 .agents/tools/mcp.py` renders
   the MCP file of each chosen agent (`.mcp.json` and Claude's `permissions.allow`,
   `.cursor/mcp.json`, the marked block of `.codex/config.toml`, `opencode.json`,
   `.opencode/opencode.json`, `.kilo/kilo.json`). Move servers from an existing
   `.mcp.json` into the source first. Commit the rendered files and the guard's
   (`.claude/settings.json`, the hook files and plugins `guard.py --write` names): the
   pre-commit hook compares them with the source. Then restart the agent session (approve the project's MCP
   servers, trust the project in Codex): step 5 needs the llmwiki tools.
   Project skills that live only in `.claude/skills/` move to `.agents/skills/` (`git mv`);
   skills of a vendored layer (subtree, submodule) stay there: list their folder in
   `skill_dirs` (`backlog/config.yml`). MCP tools read files outside the agent's file tools:
   a project's own guard (secrets, NDA paths) is a module in `.agents/guards/` (`check(call)`,
   `CASES`; `.agents/tools/guard.py` runs it for every agent and every tool, MCP tools included),
   not a hook of one agent; an existing pre-tool hook moves there.
   With Claude Code: ask the maintainer which Artifacts, claude.ai connectors and skills the
   project never uses, and hide them in `.claude/settings.json` (`sessionCost.py`'s docstring
   names the settings; skill copier-agent-workflow-update, part 4, looks again on each update).
   **Nested copies**: a part with work and knowledge of its own (a board revision, a vendored
   layer on the method) can carry a second copy: `copier copy … <dir>`, then list `<dir>` in
   `nested_copies` of the root `backlog/config.yml`. The root precommit and check.py run its
   checks, the root mcp.py gives its wiki the server `llmwiki-<folder name>`; the nested copy
   renders no agent files of its own and sets no hooksPath.
3. **Gate and precommit**: the gate runs `bash .agents/tools/precommit.sh --all` (renders
   `backlog/SUMMARY.md` from the worktree, then `check.py`; without the Backlog.md CLI, as in
   CI, it skips `backlog doctor`), so checks added upstream reach it; the pre-commit hook
   `.githooks/pre-commit` (written once, then the project's; enabled by `setup.sh`) runs
   `bash .agents/tools/precommit.sh` (upstream: `summary.py --staged`, `check.py --staged`,
   the wiki check, `mcp.py --check`, then each nested copy's precommit). The hook runs only
   when git records it executable: with `core.fileMode=false` (Windows checkouts) `git add`
   drops the bit and git skips the hook silently; `setup.sh` sets it again and check.py fails
   on it. Subversion (`vcs: svn`) has no hook: `bash .agents/tools/precommit.sh` is the step
   before every `svn commit` (AGENTS.workflow.md, Subversion), and it refuses a working copy
   that is behind the repository. A project with a hook of its own calls
   `.agents/tools/precommit.sh` from it, never copies its lines. Exclude
   `backlog/tools/`, `.wiki/tools/`, `.agents/tools/` and `.agents/guards/git_bypass.py` from
   the project's linters and formatters: they are fixed upstream, and a local reformat
   conflicts on every update.
4. **Existing backlog**: every item of the old todo list/issue list becomes a task with its
   number kept where it has one (write the files directly; `backlog task create` mints new
   ids): title = 1–4 word brief, first description line = one sentence, the rest and any plan
   in the body, nothing dropped; milestone, topic and actor labels, `dependencies`,
   `requires:` (each need with its kind, `backlog/AGENTS.md`).
   - A plan for one item: the task's plan section; its status log the task's notes, newest
     last (reverse a log kept newest first).
   - A plan for several items: a doc in `backlog/docs/`, linked from each task.
   - What the old list's section heads said: the matching milestone's description. A
     section of dated runs: milestone Next, each with its `due_date`.
   - Then `python3 backlog/tools/derive.py`, `summary.py`, `check.py`, and prove nothing was
     dropped: every word of the old list and plans appears in the tasks and docs, bar the
     headings and number prefixes. Old task references in docs and code become
     `T-### (brief)`; history (logs, raw sources) keeps the old form.
5. **Wiki**: an existing wiki in another format is migrated, not re-initialised: llmwiki's
   layout (`wiki/{entities,concepts,sources,queries}`, other folders map to a type plus a tag),
   relative markdown links ending in `.md` (also inside front-matter lists such as `related:`),
   index and log in llmwiki's formats, front matter as strict YAML; a vendored layer may ship a
   migration script. A script that `git rm`s old files needs the old wiki committed first.
   Splitting it for a nested copy: links across the two wikis become repo paths in backticks; a
   link-rewrite regex must not let the link text contain `[` (it would start at the YAML list
   bracket). `wiki_lint` both. Otherwise `wiki_init` (llmwiki) where there is none, then adapt `.wiki/AGENTS.md` from the
   seed to this project, with a `Seed: llmwiki template <v>` line. It is injected at session
   start: keep it under ~2 KB, and move detail to files it names (e.g. `.wiki/schema/`)
   rather than dropping it. Agent findings scattered in docs or memory become wiki pages.
6. **Recurring tasks** (milestone Recurring, `due_date` or a `requires:` `event:` trigger, the skill
   name in the description): copier-agent-workflow-review-code and
   copier-agent-workflow-doc-round (write their project docs: `backlog/recurring/review-code.md`,
   `review-docs.md` with units and *Last executed*), copier-agent-workflow-memory-sweep,
   copier-agent-workflow-update, copier-agent-workflow-wiki-cleanup, a backlog audit
   (copier-agent-workflow-backlog-housekeeping, audit mode). Then
   `python3 backlog/tools/derive.py` (it sets the label `recurring`).
7. Gate green; commit per step; report what is left for the maintainer, and every place the
   template did not fit, for its maintainer.
