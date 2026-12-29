---
id: T-187
title: EnergyBridge meter device
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-13T07:23:40Z'
updated_date: '2026-12-18T22:16:51Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 69000
requires:
  - "hands: KuzonCode on 0.1.75 or later: the EnergyBridge device on a live EB80S, the currents and reactive power beside the inverter's readings included"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
See the EnergyBridge's own meter device on a live EB80S (#806).

#806 (KuzonCode): an EB80S EnergyBridge (whole-home backup, SH10RS + SBH300, WiNet-S2) answers at forwarding unit 3 as the standard Sungrow meter block from 4096 (device code 4212, firmware B2F100E_74013.S2.11), dead while the house islands. Requested: a read-only meter device at unit 3 (switch status 4161, two channels, its own resetting counters, identity), unavailable when it stops answering; and a sibling probe in SIBLING_PROBES that tells a meter from a wallbox at unit 3, so diagnoses capture it. The reporter offers a diagnosis and tests on hardware; the site runs the YAML package and its dongle takes one client.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Datasheet first (AGENTS.md: a map starts from the manufacturer's document): 1. done (d88ae10): the diagnosis finds a meter at unit 3 and reads 4096-4300 raw, the confirming reading. 2. now: a read-only EnergyBridge sub-device behind the inverter entry at unit 3, mapped from the Sungrow point table quoted in #806 (identity, switch status, channel 1 and 2 power, voltage, frequency, the four resetting counters, breaker trips), unavailable when it stops answering; Home Assistant's diagnosis carries its dump. 3. a release, then ask KuzonCode on #806 to run the diagnosis and test the device (draft for the maintainer); the reading confirms or corrects the map. No controls: the table has none.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 CET: the maintainer chose option 1: first the sibling probe that tells a meter from a wallbox at unit 3 and the diagnosis read of 4096-4300 there (no device yet), then a diagnosis from the reporter; the device follows from that reading.

2026-12-13 CET: option 1 built: schema 33, the probe 'unit 3 meter device code' (input 4127, clear of the serial at 4097-4106), meter_unit (a code, not 0 or the sentinel, and no wallbox at 3), METER_BANDS (4096-4300: the inverter's three blocks whole, then the gaps), METER_MASKED, meter_from_dump with a stand-in, Step.METER; probe.py reads it, Home Assistant's documents carry none. Next: a release carrying it, then ask KuzonCode on #806 for a diagnosis (draft for the maintainer); the device follows from that reading.

2026-12-13 CET: the maintainer set the order: datasheet first, diagnoses confirm, controls only once confirmed; start the device now from the #806 point table.

2026-12-13 12:40 CET: step 2 built, uncommitted: src/sungrow_modbus/energybridge/ (registers from the #806 point table, read only: identity, switch status, channel 1 voltage and power, frequency, channel 2 power, the four counters, breaker trips; serial read but never a field), SungrowEnergyBridge with async_probe (4127: refused, 0 or the sentinel = no bridge; a timeout raises), SungrowTieredCoordinator shared with the wallbox, SungrowEnergyBridgeCoordinator (backs off to one try in QUIET_FIRINGS while the bridge is dead), set up at unit 3 when no wallbox is there, channel 2 only when its counters are not 0; energybridge_descriptions.py, names in naming.py and German texts, the HA diagnosis document carries the meter section; tests/test_energybridge.py (13), test_naming_convention.py knows the device; README, doc/architecture.md, the wiki page device-energybridge; the rule in AGENTS.md. Gate-13 failed only on test_naming_convention (the EnergyBridge was missing from its device map), fixed; gate-14 running (/tmp/gate-14.log). Next: commit, then a release, then the #806 ask (drafted, for the maintainer). Open: 4171's unit (table says kW x0.001, reads as W: taken as W).

2026-12-13 21:39 CET: released in 0.1.73 (PyPI, GitHub release, preview mirror).

Next: the maintainer posts the drafted #806 reply asking KuzonCode for a diagnosis on 0.1.73, and where the point table comes from.

2026-12-14 CET: KuzonCode's diagnosis (#786) confirms every mapped field on an EB80S (maker LAZZEN at 4117). Its currents and reactive power are T-191 (EnergyBridge currents). Left for this task: the device on a live EnergyBridge, KuzonCode on 0.1.73 or later.

2026-12-14 CET, session close: nothing left for an agent; Verify until KuzonCode runs it live.

2026-12-18 CET (audit): T-191 (EnergyBridge currents) merged in: currents (4179, 4190, 0.01 A) and reactive power (4193, 4201, var) are built, released in 0.1.75; one look at the live device proves both.
<!-- SECTION:NOTES:END -->
