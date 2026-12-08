---
type: entity
title: Installation BiergitKraft
tags: [installation, biergitkraft]
created: '2026-11-09'
---

# Installation BiergitKraft

An [SH10T](device-sh-t.md) on [`PEARL-H_B001.V001.P038`](firmware-pearl-h-b001-v001-p038.md) with an
[SBH100](device-sbh-battery.md) and a DTSU666-20 meter, read through a
[WiNet-S](device-winet-s.md)2 on Ethernet (issue #792, then #786). Two readings.

- **The first SH10T and the first B001 firmware on the T** in the corpus.
- The dongle refused what a WiNet-S refuses (6100, the history, the meter's phase voltages and
  currents); every block of the poll answered, 33149-33150 included.
- The first reading's capability test did not run: the inverter was in Standby after dark, the
  battery at its 15 % floor.
- **The second, a download from 0.1.65, carries 40 capability test runs** (2026-11-21 to 12-03):
  the PV cut, forced startup, the site import limit, the forced charge and the discharge windows did
  as they were told, which confirms them on [P038](firmware-pearl-h-b001-v001-p038.md); every setting
  restored. Its outcome 4 on 13074 is the run's own division by ten, not the device
  ([the diagnosis](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-2-summary.md)).
- The house holds an export limit of 0 W with feed-in limitation on, and a site import limit of
  43.47 kW. The owner reports "External EMS" falling back to self-consumption after a while.

## Diagnoses

- [SH10T, B001.V001.P038, BiergitKraft, a WiNet-S2 on Ethernet, SBH100](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-summary.md)
- [SH10T, B001.V001.P038, BiergitKraft, second reading, 40 capability test runs](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-2-summary.md)
