---
id: T-328
title: Inverter clock sensor
status: Done
assignee: []
created_date: '2026-12-28T16:00:39Z'
updated_date: '2026-12-28T21:39:31Z'
field_updated_at:
  content: '2026-12-28T21:39:31.145Z'
  status: '2026-12-28T21:39:31.145Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: low
type: feature
ordinal: 183000
workflow_history:
  - at: '2026-12-28T16:00:39Z'
    status: Ready
  - at: '2026-12-28T21:39:31Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Show each inverter's own clock and its offset to Home Assistant's as diagnostic sensors, disabled by default (#833).

The SH already polls holding 5000-5005 every 600 s (hybrid_inverter/registers.py InverterClock) and grid_day.note_clock keeps its offset to UTC, so an SH costs no extra read: a timestamp sensor (the inverter's local time, read in Home Assistant's zone) and an offset in seconds, taken outside the hour around midnight as note_clock does. The SG answers 5000-5005 (its dumps read holding 5000-5049) but its map does not poll them: add a component in the slowest tier. Why it matters: the forced-charging and discharge windows run on the inverter's clock; the reporter's SH10RT and SG10RT are 1.6 min behind. Gnarfoz notes NTP on the WiNet-S, with daylight-saving trouble on some older firmware, so the offset also tells whether NTP works.

Not in this task: a button to set the clock from Home Assistant. It writes 5000-5005, so it is a control: a capability test check and a watched write per firmware first (firmware gating); ask the maintainer before starting it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 17:54 CET: evidence from the published diagnoses, the clock against read_at with whole and half hours taken out: of 52 SH inverters 17 within 1 min, 6 at 1-2, 14 at 2-5, 15 above 5 (read_at may be later than the reading, so an upper bound for some). SG: an SG10RT and an SG15RT within 0.1 min, an SG5.0RS within 1 min of a half hour; one SG5.0RS dump lacks the month, one SG15RT answers none of the six, so there the entity is made only where all six answered. A time-zone or daylight-saving error shows as a whole hour, so the offset is against Home Assistant's local time and not folded. Decisions asked.

2026-12-28 21:44 CET: decided by the maintainer: the time and the offset, and the clock writable; asked whether it can be synchronised by NTP.

2026-12-28 22:45 CET: built: Clock and Clock offset (SH and SG, disabled by default), the capability test's inverter clock check (permission off by default) and the Set clock button. No NTP register in any Sungrow inverter document. Unproven: no clock has been written on hardware; asked for as item 22 of devices-wanted.md.

2026-12-29 14:57 CET (save): by the maintainer's decision the offset sensor is enabled by default, the time stays disabled, and the three entities are renamed: Clock, Clock offset to Home Assistant, Set clock to Home Assistant time (German in naming.py). New installations get ids from the new names, existing ones keep theirs. naming.py now takes "Home Assistant" as a product name; no other rule changed. The gate is green.
<!-- SECTION:NOTES:END -->
