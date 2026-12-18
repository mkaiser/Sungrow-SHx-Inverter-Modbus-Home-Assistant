---
id: T-168
title: Battery discharge ceiling
status: Verify
assignee: []
created_date: '2026-12-10T07:51:28Z'
updated_date: '2026-12-18T22:16:55Z'
labels:
  - battery
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 53000
requires:
  - "event: an SBH owner's maximum of Battery max. charging power on 0.1.69 or later, at the datasheet's figure"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Bound a battery's discharge by what the BMS allows for discharge, not by its charge current.

Evidence: Mike Grant's SH15T (#786), pack at 6 C: BMS 7 A charge, 39 A discharge at 289 V. The ceiling came out at 2023 W for both directions, and the battery discharged 10687 W; .wiki/wiki/sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-5-summary.md.

Effect on an owner: on every pack whose datasheet power is not used (third-party, and every SBH: with_sungrow_battery grants only an SBR), the maximum of Battery max discharge power in Home Assistant is capped at the cold charge limit, so the house's own 15000 W cannot be set. The other way round near empty: peter-sm's BMS allowed 30 A charge and 24 A discharge at 5 %. The capability test also skips 33048 and sizes a manufactured export by it.

Where: ceiling and power_from_bms in src/sungrow_modbus/battery/power.py; callers number.py (_battery_maximum) and capability_test/preflight.py (_battery_ceiling). Read bms_max_discharging_current (5636) for the discharge direction. Open: 13052 is one number for both directions, so it needs the charge or the discharge bound by the command; P041 refuses a value over its live ceiling.

Also to decide: granting SUNGROW_BATTERY to an SBH. This SBH200 matches the datasheet table by capacity (11880 W), a pack answered at unit 2, and its battery firmware string starts SBHBCU-S; the code waits for one measured on a direct link.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-10: built. battery.ceiling takes the direction; 33048 and the manufactured export use the BMS discharge current, 33047 the charge current, and 13052 follows the command in Home Assistant and stays under the charge ceiling in the capability test. A BMS that states no discharge current falls back to the charge current. Still the maintainer's: granting SUNGROW_BATTERY to an SBH, which the code holds back until one is measured on a direct link. Live verification: the maximum of Battery max. discharging power at a cold SBH.

2026-12-10: the maintainer decided for the datasheet. An SBH is granted SUNGROW_BATTERY where the battery firmware string (13280) says SBH, the pack answers on its own unit and 5639 names a model; the family also settles 25.34 kWh (SBH250, not SBR256). Home Assistant's numbers then take the datasheet power; the capability test keeps an SBH's live limit, because P041 refuses a limit above it. Live verification: an SBH owner's Battery max. charging power shows the datasheet's figure after the next release.

2026-12-13 21:39 CET: Mike Grant's sixth reading (45 runs, 0.1.69+) bounds a discharge by the BMS's discharge current: 12272-13472 W against a charge bound of about 2000-4000 W, and sungrow_battery is granted to his SBH200 (.wiki/wiki/sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-6-summary.md). Still to see: Battery max. charging power's maximum in Home Assistant at the datasheet's figure, which a diagnosis does not show.
<!-- SECTION:NOTES:END -->
