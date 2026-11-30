---
name: tool-updates
description: Review the agent tooling for upstream changes that affect how this project works (LLM wiki, Backlog.md, skills, editor extensions): changelogs, template diffs against adapted copies. Use on a pin bump of one of them and on its schedule.
---

# Agent tooling updates

Version bumps themselves come from the dependency bot; this checks what a bump means.

1. Enumerate the tools from where they are pinned and adapted, never from a list here:
   - the install script's pins (AGENTS.md names it: llmwiki, Backlog.md, copier, the
     skills it fetches);
   - editor extensions in the devcontainer config;
   - files seeded from an upstream template: `git grep -n '^Seed: '`.
2. Per tool: the upstream changelog from the pinned version to the latest. Note what touches
   features the project relies on (Backlog.md: id locking, config keys, frontmatter fields,
   drafts; llmwiki: schema template, MCP instructions, ingest; extensions: what they display).
3. Per seeded file: diff the upstream template at the new version against the version in
   its `Seed:` line; carry over what applies, then bump the `Seed:` line.
4. Breaking or useful change → fix it now or file a task.
5. Gate green; one commit; the recurring task's status-log note and next `due_date`.
6. Report: per tool, pinned → latest, what matters, what was done.
