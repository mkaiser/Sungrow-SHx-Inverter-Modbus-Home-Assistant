---
id: T-389
title: Shared battery in cluster
status: Verify
assignee: []
created_date: '2027-01-02T08:38:31Z'
updated_date: '2027-01-02T10:01:38Z'
field_updated_at:
  status: '2027-01-02T09:47:46.857Z'
  content: '2027-01-02T10:01:38.918Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 225000
workflow_history:
  - at: '2027-01-02T08:38:32Z'
    status: Ready
  - at: '2027-01-02T09:47:46Z'
    from: Ready
    status: Verify
requires:
  - "event: an extended run on a cluster master in master/slave mode, on a release that records the members' battery power"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how the capability test judges the battery checks on a cluster master whose battery is driven through the slave.

By the owner of the two anonymous MG6RLs (#786, 2027-01-02, .wiki/raw/github-786-839-844-2027-01-02.md; wiki device-mg), no diagnosis yet: with both inverters on one battery in master/slave mode, a forced charge or discharge written to the master alone moves the battery through the slave, and the master's battery power stays at 0 W; the slave's EMS mode followed the master's within about 10 s, nine times of nine. The forced charge, forced discharge, charge ceiling and export-under-discharge checks (effects_bracket.py, effects_grid.py) watch the inverter under test alone, so such a run would judge no effect: a false finding on the master's firmware. Only the slave ever charged; the master's 33048 still limited the discharge.

Options: (a) on a cluster master, watch the members' battery power too (cluster.py knows them) and judge on the sum; (b) skip the battery checks on a master whose own battery reads 0 W while a member's moves, recorded as not judged; (c) wait for the owner's extended runs, the next with master/slave mode off, before deciding. Evidence wanted first: a run in that setup, with the slave's readings beside it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-02 10:17 CET: decided by the maintainer: wait for evidence. Nothing changes until a diagnosis shows the setup: an extended run on a master whose battery is driven through its slave, with the slave's readings beside it (the owner's next run has master/slave off first).

2027-01-02 10:23 CET: first step, by the maintainer: make the evidence possible. During the battery checks on a cluster master (forced charge, forced discharge, charge ceiling, export under a discharge), record the other members' battery power in the check's row, as readings only, no verdict drawn from them. The integration knows the members (custom_components/sungrow_modbus/cluster.py); the engine gets a reader for them. Then the first run in that setup settles the decision: (a) judge on the sum, (b) not judged, or nothing to do.

2027-01-02 10:47 CET: first step built. CapabilityTest(members_battery=...) takes a reader of the other cluster members' battery power; BracketSteps._bracket records it per window (before, during, after, medians by member) into EffectResult.members, and no verdict reads it; the published row carries members only where read (engine._effect_row), BLOCK_SCHEMA unchanged. cluster.members_battery builds the reader from the Site's answer, by role (master, slave N), from each member entry's last poll: no extra Modbus read. Tests: tests/test_capability_test_members.py. Docs: device-diagnosis/reference.md (effects' members), wiki device-mg. Verify: the MG6RL owner's first extended run in master/slave mode with this release, which then settles (a) judge on the sum, (b) not judged, or nothing to do.

2027-01-02 11:01 CET (save): gate green (17221 passed), committed 6fd4c14; not pushed, waiting on the maintainer's go. Verify as above. Uncommitted: this note.
<!-- SECTION:NOTES:END -->
