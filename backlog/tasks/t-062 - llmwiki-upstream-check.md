---
id: T-062
title: llmwiki upstream check
status: Ready
assignee: []
created_date: '2026-11-30T15:30:00Z'
due_date: '2026-12-10'
labels:
  - tooling
  - agent
  - upstream
milestone: m-5
dependencies: []
ordinal: 2000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Check llmwiki upstream for changes to the wiki's format and lint, every 6 weeks.

The wiki follows `@llmwiki/core` **0.1.2** (microsoft/llmwiki at `e09126f`).
Check upstream for changes to the index, log or frontmatter format
(`packages/core/src/init.ts`, `lint.ts`, `index-ops.ts`, `log.ts`) and to its
lint rules. If something changed, update `tests/test_wiki.py` and
`.wiki/AGENTS.md` together, and bump the version named in both and in
`.wiki/wiki/log.md`. Then move the date above six weeks on.
<!-- SECTION:DESCRIPTION:END -->
