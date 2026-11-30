---
name: port-method
description: Finish moving a project onto copier-agent-workflow after `copier copy`: AGENTS.md with the maintainer, tools, gate wiring, wiki, migrating the existing todo list into tasks, recurring tasks. Use once per project.
---

# Port a project onto the method

`copier copy` has written the generic files and `backlog/config.yml` from the answers; a file
it overwrote shows in `git diff`. What copier cannot do, with the maintainer, one commit per
step:

1. **AGENTS.md**: fill it from `.agents/AGENTS.skeleton.md` together (project, gate, tracker,
   git rules, code rules, where docs live, where knowledge goes). Move rules from an older
   CLAUDE.md/AGENTS.md in; delete what AGENTS.workflow.md already says; merge back the
   project specifics of any skill copier overwrote. Keep it short and itemized.
2. **Tools**, in the project's install script: Node.js, Backlog.md (npm `backlog.md`) and
   copier pinned (the newest release at least two weeks old); llmwiki not pinned, its newest
   release (the skill tool-updates moves the wiki along); the VS Code extension
   `ysamlan.vscode-backlog-md`. llmwiki is not on npm: clone github.com/microsoft/llmwiki at
   its newest `v*` tag (v1.1.0 or later for `wiki_fix`), `npm ci`,
   `npm run build --workspace=packages/core`, link `packages/core/dist/mcp/bin.js` as
   `llmwiki-mcp` on PATH. Registering its MCP server is the maintainer's call (Claude Code:
   `.mcp.json`, `{"mcpServers": {"llmwiki": {"command": "llmwiki-mcp", "args": [".wiki"]}}}`;
   in `.claude/settings.json`, `permissions.allow` the read-only tools
   `mcp__llmwiki__wiki_{status,query,lint,list_pages,list_sources,read_page,read_index}`,
   each written out; the writing ones keep asking).
   Project skills that live only in `.claude/skills/` move to `.agents/skills/` (`git mv`);
   then `python3 backlog/tools/stubs.py` writes every stub.
3. **Gate and precommit**: the gate runs `python3 backlog/tools/check.py` (without the
   Backlog.md CLI, as in CI, it skips `backlog doctor`); the pre-commit hook runs
   `python3 backlog/tools/summary.py --staged`, `python3 backlog/tools/check.py --staged`,
   `python3 .wiki/tools/check.py --staged`. Exclude `backlog/tools/` and `.wiki/tools/` from
   the project's linters and formatters: they are fixed upstream, and a local reformat
   conflicts on every update.
4. **Existing backlog**: every item of the old todo list/issue list becomes a task with its
   number kept where it has one (write the files directly; `backlog task create` mints new
   ids): title = 1–4 word brief, first description line = one sentence, the rest and any plan
   in the body, nothing dropped; milestone, topic and actor labels, `dependencies`,
   `requires:`.
   - A plan for one item: the task's plan section; its status log the task's notes, newest
     last (reverse a log kept newest first).
   - A plan for several items: a doc in `backlog/docs/`, linked from each task.
   - What the old list's section heads said: the matching milestone's description. A
     section of dated runs: milestone Next, each with its `due_date`.
   - Then `python3 backlog/tools/derive.py`, `summary.py`, `check.py`, and prove nothing was
     dropped: every word of the old list and plans appears in the tasks and docs, bar the
     headings and number prefixes. Old task references in docs and code become
     `T-### (brief)`; history (logs, raw sources) keeps the old form.
5. **Wiki**: `wiki_init` (llmwiki) where there is none, then adapt `.wiki/AGENTS.md` from the
   seed to this project, with a `Seed: llmwiki template <v>` line. It is injected at session
   start: keep it under ~2 KB, and move detail to files it names (e.g. `.wiki/schema/`)
   rather than dropping it. Agent findings scattered in docs or memory become wiki pages.
6. **Recurring tasks** (milestone Recurrent, `due_date` or a `requires:` trigger, the skill
   name in the description): review-code and doc-round (write their project docs:
   `backlog/docs/review-code.md`, `review-docs.md` with units and *Last executed*),
   memory-sweep, tool-updates, wiki-cleanup, a backlog audit.
7. Gate green; commit per step; report what is left for the maintainer, and every place the
   template did not fit, for its maintainer.
