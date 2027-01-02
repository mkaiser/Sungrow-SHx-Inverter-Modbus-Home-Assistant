---
type: source
title: sh60rt-v112-3p-wr1-anon-722345-battery-sbr128-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh60rt-v112-3p-wr1-anon-722345-battery-sbr128-meter-direct-lan.json
ingested: '2027-01-02'
created: '2027-01-02'
tags:
  - diagnosis
  - sh60rt-v112
  - sapphire-h-01011-51-08
  - proxy
  - cluster
---

# SH6.0RT-V112 host on 01011.51.08, Stefan: an extended run stamped simulated

Home Assistant's diagnosis on 1.1.0 (schema 35), read 2027-01-02 at 06:25 UTC, before sunrise, with one extended run.
Posted as #845 by drsamasrd; the reporter is `WR1`, the host of [Stefan](../entities/installation-stefan.md)'s pair.
Source: `device-diagnosis/results/inverter/sh60rt-v112-3p-wr1-anon-722345-battery-sbr128-meter-direct-lan.json`. The
same inverter, `anon-722345`, as [the first reading](sh60rt-v112-3p-stefan-anon-722345-battery-sbr128-meter-direct-lan-summary.md).

- **The run is stamped simulated** (`conditions.simulated`): Home Assistant reaches the inverter at 127.0.0.1 through
  the Modbus proxy on its own machine, and 1.1.0 took a loopback host for the development simulator. So it ran no
  behavioural check, its readback legs are no evidence, and it unlocks nothing. From 1.2.0 a real serial counts as a
  device on any host (`src/sungrow_modbus/simulated.py`).
- Cluster master (33500 = 0xAA, 33501 = 160), feed-in limitation off at 15230 W, the battery at 0 % with 12.8 kWh, no PV.
- Every plausibility check matched: the power balance, the meter's phases and against export, the history and the
  battery counters.
