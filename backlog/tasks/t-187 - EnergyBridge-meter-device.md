---
id: T-187
title: EnergyBridge meter device
status: Ready
assignee: []
created_date: '2026-12-13T07:23:40Z'
updated_date: '2026-12-13T08:56:54Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
ordinal: 69000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
#806 (KuzonCode): an EB80S EnergyBridge (whole-home backup, SH10RS + SBH300, WiNet-S2) answers at forwarding unit 3 as the standard Sungrow meter block from 4096 (device code 4212, firmware B2F100E_74013.S2.11), dead while the house islands. Requested: a read-only meter device at unit 3 (switch status 4161, two channels, its own resetting counters, identity), unavailable when it stops answering; and a sibling probe in SIBLING_PROBES that tells a meter from a wallbox at unit 3, so diagnoses capture it. The reporter offers a diagnosis and tests on hardware; the site runs the YAML package and its dongle takes one client.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Options:
1. [recommended] First the sibling probe and the diagnosis read of 4096-4300 at unit 3 (no device yet), then ask the reporter for a diagnosis; the device follows from that reading, so the map is measured rather than taken from the issue's table.
2. Build the read-only device now from the issue's measured table, and verify with the reporter on a branch.
3. Not now: leave the EnergyBridge to the YAML package.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 CET: the maintainer chose option 1: first the sibling probe that tells a meter from a wallbox at unit 3 and the diagnosis read of 4096-4300 there (no device yet), then a diagnosis from the reporter; the device follows from that reading.
<!-- SECTION:NOTES:END -->
