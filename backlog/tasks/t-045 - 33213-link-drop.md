---
id: T-045
title: 33213 link drop
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
labels:
  - capability-test
  - agent
milestone: m-4
dependencies: []
requires:
  - "hands: one run at peter_sm's with --charge-window only, then a single write of 33213's held value"
priority: medium
ordinal: 32000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out whether writing 33213 drops the link at peter_sm's because of the register or the house ([the query](../../.wiki/wiki/queries/does-writing-33213-drop-the-link-at-peter-sm.md)); no code changes before the run.

*Unblocked by*: one run there with `--charge-window` only, then a single write of 33213's held value.
<!-- SECTION:DESCRIPTION:END -->
