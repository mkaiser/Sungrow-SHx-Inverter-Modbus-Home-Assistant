---
id: T-316
title: Stop during a run
status: Go
assignee: []
created_date: '2026-12-27T23:06:12Z'
labels:
  - capability-test
  - agent-live
milestone: m-4
dependencies: []
priority: low
ordinal: 171000
workflow_history:
  - at: '2026-12-27T23:06:12Z'
    status: Ready
requires:
  - "go: a time slot at the maintainer's SH10RT with the dev instance"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Watch a stop of Home Assistant during a capability test's part B on real hardware: what the restore gets done in the 20 s core gives shutdown jobs, and that the repair names the rest at the next start.

T-294 (Restore under closed link) built it from core's source (write_owner.async_test_owns_writes, the shutdown job; .wiki/wiki/concepts/capability-test-restore.md); a test covers the reload, nothing covers the stop.
<!-- SECTION:DESCRIPTION:END -->
