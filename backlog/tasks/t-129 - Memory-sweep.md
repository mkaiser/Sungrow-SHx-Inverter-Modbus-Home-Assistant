---
id: T-129
title: Memory sweep
status: Recurring
assignee: []
created_date: '2026-11-30T15:53:00Z'
updated_date: '2026-12-30T22:19:14Z'
field_updated_at:
  content: '2026-12-30T22:19:14.357Z'
due_date: '2027-01-30'
labels:
  - docs
  - agent
  - recurring
milestone: m-5
dependencies: []
ordinal: 35000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Move the agents' auto-memory facts to where they are read, monthly (skill copier-agent-workflow-memory-sweep).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-30: swept 28 memory facts. Moved: dev pitfalls (`core.fileMode`, the :8123 forward and `config-real/`, 30-minute login tokens) to `doc/development.md`; the preview `sync.yml` drift and uv's cache after a release to `doc/maintainer_setup.md`; production data and the session rules (CET, 30-minute status logs, findings as found, devices-wanted asks) to `AGENTS.md`; the closed-connection refusal, the wallbox's TLS reconnect refusal and history not rewritten to the wiki; owners' sites and Home Assistant access out of tree, to `~/.claude/sungrow/AGENTS.md`. The rest was already in `AGENTS.md`, the wiki or the docs. Memory emptied.

- 2026-12-30: the memory inbox held no facts (MEMORY.md empty); nothing to move.
<!-- SECTION:NOTES:END -->
