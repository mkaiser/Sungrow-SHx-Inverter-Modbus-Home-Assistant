---
type: source
title: sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan.json
ingested: '2026-12-28'
created: '2026-12-28'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p073
  - rs485
  - sbh100
  - proxy
  - capability-test
---

# SH15T on P073, anonymous, over RS485 through a Modbus server: the same machine after a firmware update

Read 2026-12-28 at 08:32 UTC by the integration's own diagnosis (schema 34) with this entry's polling held off, with
one capability-test run stamped 08:40 UTC. Posted in #786; the document says `anonymous`. Source:
`device-diagnosis/results/inverter/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan.json`, committed with its stand-in cut to six digits
(`scripts/helpers/shorten_stand_ins.py`), otherwise unchanged. **The machine read two days before on
[PEARL-H 01011.01.30](../sources/sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md), now updated**, and **the first
capability test on [P073](../entities/firmware-pearl-h-b000-v000-p073.md) without a dongle in the path**.

| | |
| --- | --- |
| Model | [SH15T](../entities/device-sh-t.md), type code `0x0E25`, 15 kW |
| Stand-in serial | `anon-150953` |
| Firmware | [`PEARL-H_B000.V000.P073`](../entities/firmware-pearl-h-b000-v000-p073.md), version 1 `PEARL-H_01011.01.47`, version 2 `PEARL-H_03011.01.47`; module `WINET-SV300.001.03.P036`, battery `SBHBCU-S_22011.04.11` |
| Transport | the inverter's RS485 port through a Modbus server the owner runs, with evcc polling that server (owner: transport `unsure`, proxy `yes`, the comment names RS485). Measured: 6100 answered, so the verdict reads *direct to the inverter's LAN port, with a communication module fitted as well but not in the path* |
| Battery | [SBH100](../entities/device-sbh-battery.md), two modules at unit 200, cells and modules answering; at 4.3 %, SoH 99 % |
| Export limit | on (13087 = 0xAA), 15000 W held; 13088 reads 100 % |
| Battery limits | 33047 = 7000 W, 33048 = 3600 W |
| Backup mode | on (0xAA) |

## What the update changed

Against [the reading on 01.30](../sources/sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md), same wiring, same Modbus
server:

- **Every block answers now**: 40 of 40, 3 of 3 rounds, none intermittent. On 01.30 the firmware block (13250, 13265,
  13280) and meter channel 2 (13200) dropped the connection on every attempt. So that was the firmware, as its entry in
  `ABSENT_ON_FIRMWARE` says, and the inverter now gives its `B000.V000.P0xx` name, the module's and the battery's.
- **Registers that read 0xFFFF or nothing on 01.30 hold a value**: the PV generation cut (31211 = 0x55), the PV power
  limitation (13018 = 0x55), the active power limit and its ratio (100 %), the forced startup (13017 = 0x55), the
  feed-in ratio (13088 = 100 %), the BMS alarm and fault words (0) and total direct energy consumption (5689.6 kWh).
- The granted capabilities grew by the active power limit, the feed-in ratio, the firmware versions, the forced
  startup, the PV cut, the PV power limitation and the Sungrow battery.
- Unchanged: 6100 answers (`0xFFFF 0xFFFF`), the pack at unit 200, and 32998's range words (0 refused with 0x04, 5000
  and 5001 taken).

## The capability test

One run at dawn (14 W of PV, the battery at 4.3 % against a 5 % floor), outcome 3 (checks skipped or inconclusive),
all 45 settings found holding their original value afterwards.

- **The EMS heartbeat ended the charge**: 40 written to [13080](../entities/register-13080.md) under External EMS, and
  a 1249 W charge ended by itself between 37 and 40 s later, the inverter having set its EMS mode to 0. The
  [other P073 machine](sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan-summary.md), through a
  WiNet-S2, was still charging after 66 s; here nothing is in the path and the EMS mode was read. P073 joins
  `EMS_HEARTBEAT_CONTROL` in `CONFIRMED_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **The site import limit held**: a 3720 W cap on [32998](../entities/register-32998.md) took import from 4311 W to
  3368 W, 4344 W after. P073 joins `SITE_IMPORT_LIMIT_CONTROL`.
- **The feed-in ratio stores as handed and 13074 follows it**: 13088 held 100 %, 99 % written, 99.0 % read back, and
  [13074](../entities/register-13074.md) read 14850 W for its 15000 W.
- 13074 stores a written word as handed (the no-op probe: the held 15000 written back was accepted), and 1500 W read
  back 1500.
- The forced charge: 1250 W asked, 1249.5 W.
- A restart: stopped after 2.1 s, running again 129 s after the start command, settings kept.
- Read back as written: 13058 (95 %), 33047 (700 W), 33048 (600 W), 13052 (400 W). 101 % on 13058 refused with 0x04;
  7225 W, above the 7125 W maximum, was taken and stored by 33047 and 33048, and stored as 7220 W by 13052: those
  bounds are not enforced.
- 33208, the forced-charging days beside [33209](../entities/register-33209.md), refused its own word with 0x04 by 0x06
  and by 0x10, as on 01.30 and on P067, P069 and P071.
- Write paths that took their own word: backup mode (13075), load control (13011, 13002), the weekend discharge enable
  (33179), EMS modes 2, 3 and 4.
- Not run: the battery's minimum and backup reserve, the forced discharge, the charge ceiling and the export cap under
  a discharge (battery at its floor), the export cap on PV, the PV cut and the global MPP scan (25 W of PV), the
  discharge windows (not discharging).

The plausibility checks had three observations in two minutes: nothing judged but the battery counters.

## What it settles

- The four blocks 01.30 hangs up on are the firmware's: the same machine answers them all on P073.
- The heartbeat works on P073; the run that saw a charge go on was the dongle's or the house's, not the firmware's.
- The site import limit and the feed-in ratio on P073, both over RS485.
