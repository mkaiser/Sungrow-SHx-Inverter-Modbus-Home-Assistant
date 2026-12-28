---
id: T-328
title: Inverter clock sensor
status: Ready
assignee: []
created_date: '2026-12-28T16:00:39Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Show each inverter's own clock and its offset to Home Assistant's as diagnostic sensors, disabled by default (#833).

The SH already polls holding 5000-5005 every 600 s (hybrid_inverter/registers.py InverterClock) and grid_day.note_clock keeps its offset to UTC, so an SH costs no extra read: a timestamp sensor (the inverter's local time, read in Home Assistant's zone) and an offset in seconds, taken outside the hour around midnight as note_clock does. The SG answers 5000-5005 (its dumps read holding 5000-5049) but its map does not poll them: add a component in the slowest tier. Why it matters: the forced-charging and discharge windows run on the inverter's clock; the reporter's SH10RT and SG10RT are 1.6 min behind. Gnarfoz notes NTP on the WiNet-S, with daylight-saving trouble on some older firmware, so the offset also tells whether NTP works.

Not in this task: a button to set the clock from Home Assistant. It writes 5000-5005, so it is a control: a capability test check and a watched write per firmware first (firmware gating); ask the maintainer before starting it.
<!-- SECTION:DESCRIPTION:END -->
