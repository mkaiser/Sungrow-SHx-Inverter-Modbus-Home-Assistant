---
id: T-192
title: Channel 2 house load
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-14T07:26:25Z'
updated_date: '2026-12-19T22:16:20Z'
field_updated_at:
  content: '2026-12-19T22:16:20.200Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 74000
requires:
  - "hands: KuzonCode on a released version: channel 2 set to another inverter, Load power (corrected) against the house's real load"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Check Load power (corrected) against the real load at a house with another inverter on the meter's channel 2.

At KuzonCode's (#786; .wiki/wiki/sources/sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan-summary.md) a SolaX is AC-coupled on the meter's channel 2 (an EnergyBridge's second CT). The inverter's load, 13008, read -3224 W: the meter's 77 W import plus the 3241 W the inverter took into the battery, with channel 2's -4654 W left out; the house was about 1.49 kW. The integration shows 13008 as Load power, so such a house reads a negative load whenever the coupled array outruns it, and the derived consumption follows. Options: 1. where meter channel 2 answers and is nonzero, Load power adds it (load = 13008 - channel 2), the consumption from it too; 2. leave 13008 and add a separate 'House load' that includes channel 2; 3. leave it, and document it. One reading; the owner can tell what the app shows as house load at the same moment. Recommended: ask the owner, then 1.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-14 CET: the maintainer chose: a Configure question 'What is on the meter's channel 2?' shown only where channel 2 answered with power: another inverter (production = -channel 2, feeding Corrected load power and Total site PV power), a load in the house (no correction), not set (default). Load power (13008) untouched. One question, on the inverter; the EnergyBridge's channel 2 follows it.

2026-12-14 CET: built: CONF_METER_CHANNEL_2 (not_set / generator / load), asked in Configure's 'Another inverter on the same supply' where channel 2 reads 20 W or more or was answered; generator adds -channel 2 to Corrected load power and Total site PV power (sensor.py SungrowExternalSensor._external, source named 'meter_channel_2'); an answer keeps Capability.METER_CHANNEL_2 at 0 W (_with_owned_channel_2), so a restart at night drops nothing. Not on cluster members (the Site asks there): a limit. The EnergyBridge's channel 2 entities are unchanged by the answer. Tests: test_external_generation.py. Verify: KuzonCode sets it after a release; asking what the app shows as house load is still worth it.

2026-12-19 CET: discussion #809 read (Firetribe; no code or docs changed): an SH5.0RT without battery retrofitted beside the SH6.0RT, its output on channel 2 of a DTSU666-20 that only the SH6.0RT reads, channel 2 set to another inverter. With inverter 2 also picked as a power sensor, Load power and Load power (corrected) read the same and wrong. Hypothesis, unproven: the clamp is reversed, so channel 2 reads positive while producing and cancels the picked sensor (sensor.py _external subtracts it); or both read 0 in the dark. Check: the sign of Meter channel 2 total active power in daylight. Firetribe's house could verify this task too. Gaps found: a reversed clamp is neither detected nor corrected; no corrected consumption in kWh outside a Site; integration_options.md says 'non-Sungrow' and no guide covers a Sungrow hybrid retrofitted without its own meter (docs owed). The gaps are planned in T-213 (Site beyond clusters). Next: the maintainer decides on a reply draft for #809, which is offered and not written.
<!-- SECTION:NOTES:END -->
