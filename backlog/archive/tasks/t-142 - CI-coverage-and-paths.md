---
id: T-142
title: CI coverage and paths
status: Done
assignee: []
created_date: '2026-12-01T07:00:00Z'
updated_date: '2026-12-01T10:29:00Z'
labels:
  - tooling
  - agent
milestone: m-0
dependencies: []
ordinal: 48000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether make check enforces the coverage floor, and what a push must touch for CI to run.

Found by T-127 (Code review round), unit Dev, release and CI.
1. validate.yml runs pytest with --cov against pyproject.toml's fail_under = 93.9, but make test / make check do not, and addopts has no --cov: a change below the floor passes the documented gate and goes red only in CI; release.yml runs make ci and never enforces it. Options: --cov in make test's parallel branch (slower gate), or say in AGENTS.md and doc/development.md that the floor is CI's alone.
2. validate.yml's push path filter leaves out doc/** and .wiki/**, although pytest runs the wiki lint and gen-check covers doc/compatibility.md, doc/firmware_support.md and doc/entity_names.md: a direct push that hand-edits a generated doc or breaks the wiki lint gets no CI run, and the preview sync's green-commits rule has nothing to judge. Option: add both (backlog/** stays out, as maintainer_setup.md says).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: (1) the coverage floor stays CI's alone: AGENTS.md (Commands) and doc/development.md say so, and release.yml runs the suite with --cov so a release enforces it too; make check stays without coverage. (2) Add doc/** and .wiki/** to validate.yml's push path filter (backlog/** stays out).

2026-12-01: done. AGENTS.md (Commands) and doc/development.md (make test) say the coverage floor is CI's and the release's alone; release.yml runs make ci with PYTEST_ADDOPTS='--cov --cov-report=term:skip-covered', so pyproject's fail_under gates a release; make check unchanged. validate.yml's push filter adds doc/** and .wiki/** (doc/** replaces the doc/preview-mirror/sync.yml entry); backlog/** stays out. Not verified by a run: the next push touching doc/ or .wiki/, and the next tag, prove them.
<!-- SECTION:NOTES:END -->
