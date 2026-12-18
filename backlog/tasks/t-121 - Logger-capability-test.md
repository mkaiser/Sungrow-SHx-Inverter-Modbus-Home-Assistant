---
id: T-121
title: Logger capability test
status: Dependency
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-18T22:16:57Z'
labels:
  - logger
  - agent
milestone: m-4
dependencies:
  - T-041
priority: low
ordinal: 25000
requires:
  - "hands: a Logger recording (devices-wanted, row 4)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Test the Logger's power ratio and sub-array on/off from its protocol 1.0.2.9.

*Unblocked by*: a Logger recording first (devices-wanted, row 4).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**The Logger's capability test, from its protocol 1.0.2.9**

On T-118's engine. Unit 247; 516 over TLS on current firmware. *Logger Communication Protocol* 1.0.2.9 §4.2:
"the holding register is set to support a single function only", and broadcasts pass straight to the
inverters. Whether a Logger reads its commands back is unknown.

- **8002 sub-array inverters on/off, 0/1: every inverter behind the Logger.**
- 8003 active power, U32 0.1 kW; 8005 active power ratio, U32 0.1 %.
- 8007/8009/8011 reactive power kVar, %, power factor.
- 8013-8016 relays DO1-DO4; 8017-8019 gradient switch (0xAA/0x55), fall and rise %/min; 8020 Logger1000's WiFi
  hotspot.

## Checks (judged by the array's active power, 8058-8109)

1. Gradient switch readback (8017): no output effect; it tells whether a Logger reads a command back. If not,
   the checks below are judged by effect alone, and the restore re-writes the snapshot word and verifies by
   effect.
2. Active power ratio (8005): the array's power follows, and recovers.
3. Sub-array on/off (8002), consent off by default; **it stops every inverter behind the Logger**, so the
   options text names how many it counts (inputs 8005-8006).

**A command the Logger does not read back is judged by effect, its restore too**: if 8017 does not read back,
8005 and 8002 carry an effect check that sees them go back (the array's power returns), so the engine's
"unverified" restore (code 3) is never what a Logger run reports.

Never written: the relays, the hotspot, reactive power and power factor, the absolute power 8003.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-30: the maintainer's T-118 review settled the unproven readback: judged by effect, restore too
  (above). The engine's review is done; this waits only on a Logger.

- 2026-11-30: the maintainer's order, once a Logger has been read (devices-wanted row 4): its read-only diagnosis
  and a recording first; then the gradient switch readback (8017), which says whether a Logger reads a command
  back; then the active power ratio's effect (8005), on until switched off; then sub-array on/off (8002), off
  until switched on, its options text naming how many inverters it stops.

- 2026-11-28: planned; waits for T-118 and, first, a Logger recording (T-117): nothing from a real Logger has been
  read (T-041 (First Logger diagnosis)).
<!-- SECTION:NOTES:END -->
