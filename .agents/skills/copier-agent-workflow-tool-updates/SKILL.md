---
name: copier-agent-workflow-tool-updates
description: Review the agent tooling for upstream changes that affect how this project works (copier, Backlog.md, llmwiki, agent CLIs, skills, editor extensions, seeded files): changelogs, template diffs against adapted copies. Use on its recurring schedule, when setup.sh installs a new release, or when a tool's release changes its config or MCP tools.
---

# Agent tooling updates

The method pins none of its tools (`.agents/tools/setup.sh`); a project's own pins move by
its install script or dependency bot. This checks what a new release means.

1. Enumerate the tools from where they are installed and adapted, never from a list here:
   - what `.agents/tools/setup.sh` installs (its `ensure_*` functions): each moves to its
     newest release on every run; read what changed since the last review (the version the
     last run of this skill noted);
   - anthropics/claude-code#31005: once Claude Code reads `.agents/skills/`, the
     `.claude/skills/` entries go (ONE-SHOT in `backlog/tools/stubs.py`, upstream);
   - editor extensions in the devcontainer config;
   - files seeded from an upstream template: `git grep -n '^Seed: '`.
2. Per tool: the upstream changelog from the last reviewed version to the installed one. Note
   what touches features the project relies on (Backlog.md: id locking, config keys, frontmatter fields,
   drafts; llmwiki: schema template, MCP instructions, ingest; extensions: what they display).
3. Per seeded file: diff the upstream template at the new version against the version in
   its `Seed:` line; carry over what applies, then bump the `Seed:` line.
4. Breaking or useful change → fix it now or file a task.
5. Gate green; one commit; the recurring task's status-log note and next `due_date`.
6. Report: per tool, last reviewed → installed, what matters, what was done.
