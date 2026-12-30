---
id: T-349
title: Dongle unit sweep
status: Verify
assignee: []
created_date: '2026-12-30T14:04:30Z'
updated_date: '2026-12-30T14:54:05Z'
field_updated_at:
  status: '2026-12-30T14:42:23.268Z'
  assignee: '2026-12-30T14:42:23.268Z'
  content: '2026-12-30T14:54:05.671Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: medium
type: feature
ordinal: 200000
workflow_history:
  - at: '2026-12-30T14:04:33Z'
    status: Ready
  - at: '2026-12-30T14:06:34Z'
    from: Ready
    status: WIP
  - at: '2026-12-30T14:42:23Z'
    from: WIP
    status: Verify
requires:
  - "event: a release carrying the sweep, and a WiNet-S house with a device past unit 3 (#839) reads it"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
One sweep of the forwarding units behind a dongle that names each answering unit by what it answers (pack, wallbox, EnergyBridge), shared by every sub-device, instead of a unit list per device type (#839).

Today each kind has its own: `route.pack_units`, `wallbox.WALLBOX_UNITS`, `energybridge.device.UNIT` = 3. At #839 the WiNet-S2 forwards inverter 1, packs 2 and 3, EB80T 4; at bigz2012 1, 2, 3. Each silent unit costs a timeout, about 20 s behind a proxy for every reader (contention), so the sweep runs upward from 2 and stops at the first silent unit; whether a dongle always forwards without gaps is two houses, not established. Over the cable the addresses are fixed by kind (200, 201, 246, 248) and asked directly. T-347 (Second battery pack) and T-348 (EnergyBridge at any unit) build on it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 15:32 CET: built, uncommitted. src/sungrow_modbus/sweep.py (async_sweep, Found, KIND_UNITS): behind a module 2-4 always, past 4 while the unit before answered, at most 10, 200 last where no pack answered; per unit pack, then wallbox (wallbox.probe, new single-unit probe), then bridge (never at 2); over the cable 200 then 201-203 while packs answer, else 2, wallbox as before, bridge at 3. Prober.has_answered. entry_subdevices.async_find logs the sweep unit by unit; async_battery/async_wallbox/async_energybridge take the found unit; subdevice_retry sweeps for the one kind; silent_units.KIND_UNITS from sweep.KIND_UNITS; route.pack_units deleted. Tests: tests/test_sweep.py (new), tests/test_prober.py. doc/architecture.md discovery section, wiki identify-by-what-answers. Gate running (/tmp/gate-839.log). Next: commit after the gate.

2026-12-30 15:54 CET: gate green for this work (15810 passed; one failure in another session's T-345 (Managed test via dongle) file, since committed); committed bb207b9, states bc1775e; not pushed. Next: a release, then #839's owner reads it.
<!-- SECTION:NOTES:END -->
