---
id: T-126
title: Preview version numbers
status: Go
assignee: []
created_date: '2026-11-30T15:30:00Z'
labels:
  - tooling
  - agent
milestone: m-4
dependencies: []
requires:
  - "go: the maintainer's wish, before the integration reaches main"
ordinal: 7000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Show version numbers, not commit hashes, for the preview channel in the Marketplace.

The mirror has no
releases, so HACS runs it in commit mode (`doc/preview-mirror/sync.yml`); a full release per sync, tagged with the
manifest's version, would show the version, at the cost of following tags rather than every green commit.
*Needs*: the maintainer's wish before the integration reaches `main`, when the mirror is archived anyway.
<!-- SECTION:DESCRIPTION:END -->
