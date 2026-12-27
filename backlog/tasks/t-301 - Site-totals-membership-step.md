---
id: T-301
title: Site totals membership step
status: Decision
assignee: []
created_date: '2026-12-27T12:57:35Z'
labels:
  - integration
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 157000
workflow_history:
  - at: '2026-12-27T12:57:36Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how the Site's lifetime totals behave when the set of inverters they add up changes.

site_descriptions.py's site_total_pv_generation and site_total_consumed_energy are state_class total with no last_reset, and their value (site.py) is a sum over whoever the Site names now. When the owner adds a retrofitted or slave inverter in the options, names a foreign total-energy sensor or swaps a member, the state steps by that inverter's whole lifetime counter; Home Assistant's sensor statistics book every difference of a total without last_reset as energy, so the Energy dashboard shows tens of MWh in that hour, or a negative amount on a swap. No test in tests/test_site*.py covers a membership change against statistics; 'never a partial sum' covers only an unavailable member. Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.

Options:
(a) A last_reset that moves when the summed set changes, kept over a restart: a new cycle, no delta.
(b) An offset per Site so the series stays continuous.
(c) No state class on the Site totals; statistics stay with the members' own counters.
<!-- SECTION:DESCRIPTION:END -->
