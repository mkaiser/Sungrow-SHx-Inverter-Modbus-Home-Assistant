---
id: T-301
title: Site totals membership step
status: Done
assignee: []
created_date: '2026-12-27T12:57:35Z'
updated_date: '2026-12-28T07:44:20Z'
field_updated_at:
  content: '2026-12-28T07:44:20.335Z'
  status: '2026-12-28T07:44:20.334Z'
labels:
  - integration
  - agent
milestone: m-1
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 157000
workflow_history:
  - at: '2026-12-27T12:57:36Z'
    status: Ready
  - at: '2026-12-28T07:44:20Z'
    from: Decision
    status: Done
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

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-28: (c). The two Site lifetime totals carry no state class; the members' own counters carry the statistics. (a), decided on 2026-12-27, was built and measured and books the whole value (notes); (b) would make the entity show something other than the sum of its members. The release note recommends deleting the two entities' old statistics when Home Assistant's repair asks.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 03:17 CET: (a) implemented and measured against the recorder, then taken back out: it does the opposite of what the plan assumes. Home Assistant's sensor statistics (homeassistant/components/sensor/recorder.py, 'Force a new cycle for an existing sensor to start at 0') take a moved last_reset as a counter that began again at 0, so the whole new value is booked. Measured in a throwaway test on the two-inverter house of tests/test_site.py: sensor.site_total_pv_generation at 1900 kWh, another inverter's 1 MWh sensor named, state 2900 kWh with last_reset moved: the 5-minute statistics row has sum 2900, where the step without last_reset books 1000. So (a) is out. Left for the maintainer: (b) an offset per Site, kept over a restart, so the series goes on without a step (the state is then no longer the true sum of the members), or (c) no state class on the two Site totals. No code changed.

2026-12-28 08:41 CET: decided by the maintainer on 2026-12-28: (c), no state class on the Site totals; the release note recommends deleting the two entities' old statistics. Implemented, uncommitted: site_descriptions.py (_energy takes no state class), tests/test_site.py (test_no_site_energy_goes_into_the_statistics), doc/architecture.md. Running: make check, log /tmp/gate.log (wait for its exit line). Next: on exit 0 commit those three files with commit.py, write the decision into the plan, archive.

2026-12-28 08:44 CET: done. Gate exit 0, 15266 passed, 1 skipped. Wiki: concepts/a-sum-over-members-has-no-statistics. For the release note: the repair about the two entities' statistics, delete them.
<!-- SECTION:NOTES:END -->
