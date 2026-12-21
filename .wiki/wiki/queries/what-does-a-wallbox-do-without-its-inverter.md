---
type: query
title: What does a wallbox do without its inverter?
query: Uncoupled from the inverter (register 33539 Off), can an AC22E-01 be driven over its own Modbus -- current, start/stop, phases -- and what does it do by itself?
results_count: 1
tags: [wallbox, standalone, ems, open]
created: '2026-11-29'
---

# What does a wallbox do without its inverter?

**Open, narrowed** by one afternoon at [gerd](../entities/installation-gerd.md)'s
([2026-11-29](../sources/gerd-wallbox-uncoupling-2026-11-29-summary.md)).

What is known:

- Uncoupling is [register 33539](../entities/register-33539.md) Off, from the installer's account or [over Modbus](../sources/gerd-wallbox-detach-2026-12-21-summary.md); the wallbox's own
  registers don't change with it.
- A plug-in charges at the offline current (21299, 32 A there), Plug&Play on, and the house battery discharges into
  the car at its set maximum.
- Over TLS (unit 248), writes of 6-16 A to 21203 did not change what the car drew (its own 16 A) in five runs, and a
  run's last write (16 A) was what 21203 read afterwards, until it read 32 A again later with nothing written.
- 21204 written to one phase, idle, didn't change the actual mode.

Still open:

- **Does 21203 drive the car at all standalone**, or only below what the car draws? Every offer was at or below the
  car's own 16 A, and the follow saw no change, so a lower-drawing car or a longer settle would tell.
- **Why the restore doesn't hold**: does the wallbox apply a write late (as 21203 did in user-defined mode,
  4-5 minutes late), or clamp it to the available current (21322, 16.0-16.4 A)?
- **The phases standalone**: switched while charging (stop, switch, start), which no run did: 21212 reads 1
  while charging, and the test then skipped it. It no longer does: it stops and starts the car first, then offers currents
  (`_stop_charge` in `src/sungrow_modbus/wallbox/capability_test.py`). Not yet run on a wallbox.
- **What it does when its master goes quiet** (the fallback): never run, because the output current couldn't be put
  back first.
- evcc drives standalone AC22E-01s with 21203 and 21204
  ([evcc, 2026-11-26](../sources/cross-reference-evcc-2026-11-26-summary.md)); none on firmware 901.25 or over TLS.
