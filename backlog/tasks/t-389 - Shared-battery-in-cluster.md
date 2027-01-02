---
id: T-389
title: Shared battery in cluster
status: Decision
assignee: []
created_date: '2027-01-02T08:38:31Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: low
ordinal: 225000
workflow_history:
  - at: '2027-01-02T08:38:32Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how the capability test judges the battery checks on a cluster master whose battery is driven through the slave.

By the owner of the two anonymous MG6RLs (#786, 2027-01-02, .wiki/raw/github-786-839-844-2027-01-02.md; wiki device-mg), no diagnosis yet: with both inverters on one battery in master/slave mode, a forced charge or discharge written to the master alone moves the battery through the slave, and the master's battery power stays at 0 W; the slave's EMS mode followed the master's within about 10 s, nine times of nine. The forced charge, forced discharge, charge ceiling and export-under-discharge checks (effects_bracket.py, effects_grid.py) watch the inverter under test alone, so such a run would judge no effect: a false finding on the master's firmware. Only the slave ever charged; the master's 33048 still limited the discharge.

Options: (a) on a cluster master, watch the members' battery power too (cluster.py knows them) and judge on the sum; (b) skip the battery checks on a master whose own battery reads 0 W while a member's moves, recorded as not judged; (c) wait for the owner's extended runs, the next with master/slave mode off, before deciding. Evidence wanted first: a run in that setup, with the slave's readings beside it.
<!-- SECTION:DESCRIPTION:END -->
