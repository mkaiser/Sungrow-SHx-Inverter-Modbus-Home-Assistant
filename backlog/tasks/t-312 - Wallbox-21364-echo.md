---
id: T-312
title: Wallbox 21364 echo
status: Hands
assignee: []
created_date: '2026-12-27T13:57:16Z'
labels:
  - wallbox
  - agent-live
milestone: m-0
dependencies: []
priority: low
ordinal: 168000
workflow_history:
  - at: '2026-12-27T13:57:16Z'
    status: Ready
parent_task_id: T-313
requires:
  - "hands: a cleared installation's wallbox and its app, to change Plug&Play"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out which input register echoes the wallbox's Plug&Play setting (holding 21298).

Found in the doc round of 2026-12-27, T-128 (Doc review round). wallbox/registers.py names input 21362 and 21363 as the echoes of holding 21298 and 21299. In every committed wallbox document input 21364 reads the same as 21362 (1 with Plug&Play on, 0 off), so which of the two is the echo is not settled; doc/wallbox_registers.md says so now. Change Plug&Play in the app at a cleared installation's wallbox, read both before and after, and put it back.
<!-- SECTION:DESCRIPTION:END -->
