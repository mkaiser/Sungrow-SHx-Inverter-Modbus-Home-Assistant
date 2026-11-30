---
name: port-method
description: Finish moving a project onto copier-agent-workflow after `copier copy`: AGENTS.md with the maintainer, tools, gate wiring, wiki, migrating the existing todo list into tasks, recurring tasks. Use once per project.
---

# Port a project onto the method

`copier copy gh:mkaiser/copier-agent-workflow .` has written the generic files and
`backlog/config.yml` from the answers. What copier cannot do, with the maintainer:

1. **AGENTS.md**: fill the skeleton together (project, gate, tracker, git rules, code rules,
   where docs live). Move rules from an older CLAUDE.md/AGENTS.md in; delete what
   AGENTS.general.md already says. Keep it short and itemized.
2. **Tools**, pinned in the project's install script: Backlog.md (npm `backlog.md`), llmwiki
   (from source, MCP server `llmwiki-mcp`), copier; the VS Code extension
   `ysamlan.vscode-backlog-md`. `python3 backlog/tools/stubs.py`.
3. **Gate and precommit**: the gate runs `python3 backlog/tools/check.py`; the pre-commit
   hook runs `python3 backlog/tools/summary.py --staged`, `python3 backlog/tools/check.py
   --staged`, `python3 .wiki/tools/check.py --staged`.
4. **Existing backlog**: every item of the old todo list/issue list becomes a task with its
   number kept where it has one (write the files directly; `backlog task create` mints new
   ids): title = 1–4 word brief, first description line = one sentence, the rest and any plan
   in the body, nothing dropped; milestone, topic and actor labels, `dependencies`,
   `requires:`. Then `python3 backlog/tools/derive.py`, `summary.py`, `check.py`. Old task
   references in docs and code become `T-### (brief)`.
5. **Wiki**: `wiki_init` (llmwiki), then adapt `.wiki/AGENTS.md` from the seed to this project
   (keep it under ~2 KB: it is injected at session start); a `Seed: llmwiki template <v>` line.
   Agent findings scattered in docs or memory become wiki pages.
6. **Recurring tasks** (milestone Recurrent, `due_date` or a `requires:` trigger, the skill
   name in the description): review-code and doc-round (write their project docs:
   `backlog/docs/review-code.md`, `review-docs.md` with units and *Last executed*),
   memory-sweep, tool-updates, wiki-cleanup, a backlog audit.
7. Gate green; commit per step; report what is left for the maintainer.
