---
type: source
title: sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan.json
ingested: '2026-12-30'
created: '2026-12-30'
tags:
  - diagnosis
  - sh80rt-v112
  - sapphire-h-01011-95-03
  - direct-lan
  - capability-test
  - ems-heartbeat
  - import-limit
  - inverter-clock
  - restart
---

# SH8.0RT-V112 on 01011.95.03, Rittek, its own LAN port: five controls watched, and a restart that waited in Standby

Home Assistant's diagnosis, read 2026-12-30 at 15:59 UTC (schema 35), with one extended capability-test run stamped
16:24 UTC, after dark. Posted to #786 by Rittek7, reporter `Rittek` ([installation](../entities/installation-rittek.md)).
Source: `device-diagnosis/results/inverter/sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan.json`.

| | |
| --- | --- |
| Model | [SH8.0RT-V112](../entities/device-sh-rt.md), type code `0x0E0E`, three phase |
| Stand-in serial | `anon-763725` |
| Version 1 / 2 / 3 | [`SAPPHIRE-H_01011.95.03`](../entities/firmware-sapphire-h-01011-95-03.md) / `SAPPHIRE-H_03011.95.03` / `SUBCTL-S_04011.01.01`; the battery's `SBRBCU-S_22011.01.24` |
| Transport | the inverter's own LAN port, by the owner and by 6100; no proxy, iSolarCloud polling too |
| Battery | an [SBR096](../entities/device-sbr-battery.md) at unit 200, 20 % at the inverter (its 20 % floor), the pack reading 32.2 %, SoH 97 % |
| Export limit | off (13087 = 0x55), 8200 W held |
| Backup mode | on (0xAA) |

36 blocks answered; 13200 (meter channel 2) and the 13250, 13265 and 13280 firmware blocks **timed out** every round,
as `ABSENT_ON_FIRMWARE` already gates them off on 95.03.

## What the run watched

No PV and the battery at its floor, so everything needing a discharge or PV was left out (`not_established`).

- **Forced charge**: 1250 W commanded, 1249 W, the battery discharging 1063.5 W before and 1146.5 W after.
- **Forced-charging window ([33209](../entities/register-33209.md))**: 1999 W while a window was open around now,
  discharging 1140.5 W before and 2229 W after. The days word took 0x06, and window 2's six registers read back as
  written. On every SH-T and SH-RS firmware tried, these were refused.
- **Discharge windows away from now**: 1794.5 W, 0 W, 1184 W.
- **Site import limit ([32998](../entities/register-32998.md))**: a 1810 W cap took import from 2426 W to 1786.5 W,
  2444.5 W after. 32997 refused 0 and 5001 with 0x04 and took 5000.
- **EMS heartbeat ([13080](../entities/register-13080.md))**: a 1249 W charge ended 43 to 45 s after 40 s was written,
  EMS mode set to 0.
- **Inverter clock ([5000-5005](../entities/register-5000-to-5005.md))**: moved 59.5 s of 60 s and ran on 12 s from
  there, over the LAN port. The second firmware after P020.
- 13074 stores a written word as handed (the held 8200 W written back was accepted), as before on 95.03.
- Write paths that took their own word: backup mode, load control, the weekend discharge enable, EMS modes 2, 3 and 4.
  The power maxima 33046-33048, 13052 and the start powers took values above their maximum; 13057 refused 101 %.

## The restart: outcome 5 with everything restored

Six settings were put back and 40 found at their original value. The outcome is 5 for the restart alone: the stop
showed after 2 s, and after the start the inverter **reported Standby for 900 s**, the battery at its floor and no PV.
That is the night behaviour on [register 13000](../entities/register-13000.md) (a start at night waits in Standby
for the sun). Home Assistant keeps the leftover and its "may still be stopped" repair until a poll reads a running
state ([the restore](../concepts/capability-test-restore.md)). The owner read it as "a lot of errors"; the long list
is `not_established`, what the night could not measure.

## What it settles

- On 95.03: the EMS heartbeat, the site import limit, the forced-charging window, the discharge windows (with
  [swo14](sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-4-summary.md)'s) and the clock. Each
  joins `CONFIRMED_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- The forced-charging window works on a version 1 firmware too, not only on P020, P022 and P023.

## Open

- Whether this inverter ran again at sunrise (asked of the owner).
- Why this one stayed in Standby where [peter-sm](../entities/installation-peter-sm.md)'s SH10RT on P023 came back
  after dark at 0.0 % and 1.4 % with no PV ([the capability test](../concepts/capability-test.md)): the firmware, the
  backup mode (on here), or the floor being the owner's 20 % rather than the pack's own. Until a second night restart
  on 95.03 tells them apart, the battery level is no reason to leave the restart out.
