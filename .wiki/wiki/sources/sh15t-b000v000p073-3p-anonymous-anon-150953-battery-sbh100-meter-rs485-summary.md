---
type: source
title: sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-rs485.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-rs485.json
ingested: '2026-12-30'
created: '2026-12-30'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p073
  - rs485
  - sbh100
  - proxy
  - capability-test
  - discharge-schedule
---

# SH15T on P073, anonymous, over RS485 through a Modbus server: the discharge windows watched

Home Assistant's diagnosis, read 2026-12-30 at 14:39 UTC (schema 35), carrying six capability-test runs between
2026-12-29 22:59 and 2026-12-30 14:42 UTC. Posted to #786 by DaveR2408 ("more PV today answering the discharge
schedule question"); the document says `anonymous`. Source:
`device-diagnosis/results/inverter/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-rs485.json`.
The third reading of this machine, after
[01.30](sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md) and
[the first on P073](sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md).

| | |
| --- | --- |
| Model | [SH15T](../entities/device-sh-t.md), type code `0x0E25` |
| Stand-in serial | `anon-150953` |
| Firmware | [`PEARL-H_B000.V000.P073`](../entities/firmware-pearl-h-b000-v000-p073.md); module `WINET-SV300.001.03.P036`, battery `SBHBCU-S_22011.04.11` |
| Transport | RS485 through a Modbus server, evcc polling that server (owner: transport `rs485`, proxy `yes`); 6100 answered, so the verdict reads *direct to the LAN port*, as in the earlier reading |
| Battery | [SBH100](../entities/device-sbh-battery.md) at unit 200, 45.7 %, SoH 99 % |
| Export limit | on (13087 = 0xAA), 15000 W held |

40 of 40 blocks answered, none intermittent. All 270 settings were found at their original value after the runs.

## What the runs watched

- **The discharge windows (33151-33158)**, the question this reading
  answers: moved away from now, the battery went from 3599 W discharging to 0 W and back to 1334.5 W (run 5). A
  first try in run 2 drifted. P073 joins `DISCHARGE_SCHEDULE_CONTROL`.
- **Forced discharge**: 1249 W for 1250 W (run 3).
- **Export limit under a discharge**: a 1250 W cap held export to 1242.5 W while the battery discharged 3430 W, 4260.5 W
  before and 4408 W after (run 3).
- **Site import limit ([32998](../entities/register-32998.md))**: a 900 W cap took import from 1534.5 W to 857.5 W,
  1570 W after (run 4), as on 2026-12-28.
- **Global MPP scan**: tracker 2 from 810 V to 223 V (run 1); P073 was already confirmed.
- **Plausibility**: power balance, battery and tracker V×I matched over a day of observations.
- 33209 and window 2's registers refused with 0x04 again: the forced-charging window stays unconfirmed on P073.

## What it settles

- The discharge windows work on P073 over RS485.
- Forced discharge and the export cap under a discharge, which the first P073 reading could not run with the battery
  at its floor.
