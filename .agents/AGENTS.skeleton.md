@AGENTS.workflow.md

# Agent instructions (Sungrow Modbus)

Read AGENTS.workflow.md first. This file is project-specific and outranks it. Written by the
copier-agent-workflow-port-method skill with the maintainer; keep it short and itemized.

## Project
- What it is, stack, where it runs. Overview: README.md.
- Gate: `make check` (runs `bash .agents/tools/precommit.sh --all`); precommit `.githooks/pre-commit`
  (the project's; enabled by `setup.sh`) calls `.agents/tools/precommit.sh` (upstream:
  `summary.py --staged`, `check.py --staged`, the wiki check, `mcp.py --check`).
- Issues: <tracker>.
- Git: <branching and push rules beyond AGENTS.workflow.md>.
- Install script: <path>; it calls `.agents/tools/setup.sh` (the agent tooling at its newest
  releases, upstream). MCP servers: `.agents/mcp.json`, rendered by `.agents/tools/mcp.py`.

## Code
- <project rules: generated files, conventions, the project's own REMOVE-WHEN forms (the others: AGENTS.workflow.md), what deploys>.

## Docs
- `doc/` is for people: design, how-to, operations.
- Where knowledge goes: design, how-to, a code decision → `doc/`; what agents find
  out (traps, measured behaviour, cited external facts) → a `.wiki/` page; a procedure → a
  skill; history → git.
- Agent memory: <where it lives>. Wikis of vendored layers: <MCP server name → its repo>.

## Backlog
- Work tracking: backlog/AGENTS.md (Backlog.md). Its host contract: the gate and tracker
  above, commits per AGENTS.workflow.md, knowledge per *Docs*.

Procedures: `.agents/skills/<name>/SKILL.md` (Claude Code: entries in `.claude/skills/`); read
the matching one before acting.
