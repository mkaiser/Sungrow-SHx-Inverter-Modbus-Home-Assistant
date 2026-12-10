@AGENTS.workflow.md

# Agent instructions (Sungrow Modbus)

Project-specific; outranks AGENTS.workflow.md, says nothing it says. Written by the
copier-agent-workflow-port-method skill with the maintainer; keep it short and itemized.

## Project
- What it is, stack, where it runs. Overview: README.md.
- Gate: `make check` (runs `bash .agents/tools/precommit.sh --all`: the pre-commit
  hook's checks on every file).
- Issues: <tracker>.
- Git: <branching and push rules beyond AGENTS.workflow.md>.
- Install script: <path>; it calls `.agents/tools/setup.sh`. MCP servers: `.agents/mcp.json`,
  rendered by `.agents/tools/mcp.py`.

## Code
- <project rules: generated files, conventions, the project's own REMOVE-WHEN forms (the others: AGENTS.workflow.md), what deploys>.

## Docs
- `doc/` is for people: design, how-to, operations.
- Where knowledge goes, beyond AGENTS.workflow.md: <the project's own kinds, e.g. tests>.
- Agent memory: <where it lives>. Wikis of vendored layers: <path, MCP server or files → its repo>.
