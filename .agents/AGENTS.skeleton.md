@AGENTS.workflow.md

# Agent instructions (Sungrow Modbus)

Read AGENTS.workflow.md first. This file is project-specific and outranks it. Written by the
port-method skill with the maintainer; keep it short and itemized.

## Project
- What it is, stack, where it runs. Overview: README.md.
- Gate: `make check` (runs `backlog/tools/check.py`); precommit runs
  `backlog/tools/summary.py --staged`, `backlog/tools/check.py --staged`,
  `.wiki/tools/check.py --staged`.
- Issues: <tracker>.
- Git: <branching and push rules beyond AGENTS.workflow.md>.
- Install script (pins of the agent tooling): <path>.

## Code
- <project rules: generated files, conventions, ONE-SHOT forms, what deploys>.

## Docs
- `doc/` is for people: design, how-to, operations.
- Where knowledge goes: design, how-to, a code decision → `doc/`; what agents find
  out (traps, measured behaviour, cited external facts) → a `.wiki/` page; a procedure → a
  skill; history → git.

## Backlog
- Work tracking: backlog/AGENTS.md (Backlog.md). Its host contract: the gate and tracker
  above, commits per AGENTS.workflow.md, knowledge per *Docs*.

Procedures: `.agents/skills/<name>/SKILL.md` and `backlog/skills/<name>/SKILL.md` (stubs for
Claude Code in `.claude/skills/`); read the matching one before acting.
