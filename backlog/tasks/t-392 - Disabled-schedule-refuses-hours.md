---
id: T-392
title: Disabled schedule refuses hours
status: Decision
assignee: []
created_date: '2027-01-02T14:08:14Z'
updated_date: '2027-01-02T14:08:49Z'
field_updated_at:
  labels: '2027-01-02T14:08:49.925Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 228000
workflow_history:
  - at: '2027-01-02T14:08:14Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what the capability test does with a schedule's hours while that schedule is switched off.

An anonymous MG6RL on BARITE-H P021 through a WiNet-S2 (#840, 2027-01-02, mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-5.json): 33180 (weekend_discharge_start_1_hour) refused the discharge-window check's write (22) with 0x04, and its restore of 0 five times and the repair's too, so run 3 ended in outcome 5 although the sensor still reads 00:00-24:00. 33209 (forced-charging days) refused its own word by 0x06 and 0x10 in all three runs. Both schedules are off there (33179 and 33208 read 85), while the weekday discharge hours, whose schedule is on, took their writes. The owner's guess: an MG takes a schedule's days and hours only while it is switched on. Options: (a) write no hours of a schedule whose enable word reads off, and say so as not tested; (b) switch it on for the check and back, more writes and more to restore; (c) keep it, and let a refused write's restore through a dongle stay outcome 5. Evidence: one device, one firmware.
<!-- SECTION:DESCRIPTION:END -->
