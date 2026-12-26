---
type: source
title: sh15t-3p-anonymous-anon-15095347842-battery-sbh100-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh15t-3p-anonymous-anon-15095347842-battery-sbh100-meter-direct-lan.json
ingested: '2026-12-26'
created: '2026-12-26'
tags:
  - diagnosis
  - sh15t
  - pearl-h-01011-01-30
  - rs485
  - sbh100
  - proxy
  - capability-test
---

# SH15T on PEARL-H 01011.01.30, anonymous, over RS485 through a Modbus server

Read 2026-12-26 at 10:08:33 UTC by the integration's own diagnosis (schema 34), after two capability-test runs that
morning (09:39 and 10:11 UTC), with this entry's polling held off. Posted in #786; the document says `anonymous`.
Source: `device-diagnosis/results/inverter/sh15t-3p-anonymous-anon-15095347842-battery-sbh100-meter-direct-lan.json`.
**The oldest PEARL-H firmware read here**, and the second SH-T read without a module.

| | |
| --- | --- |
| Model | [SH15T](../entities/device-sh-t.md), type code `0x0E25`, 15 kW |
| Stand-in serial | `anon-15095347842` |
| Firmware | [`PEARL-H_01011.01.30`](../entities/firmware-pearl-h-01011-01-30.md), version 2 `PEARL-H_03011.01.30`; ARM/DSP `…_V11_V01_A`. The firmware block (13250) does not answer, so no `B000.V000.P0xx` name |
| Transport | the inverter's RS485 port through a Modbus server the owner runs, with evcc polling that server (owner: transport `unsure`, proxy `yes`). Measured: 6100 answered, so the verdict reads *direct to the inverter's LAN port*, which is how RS485 reads, as at [oliver-graf](../entities/installation-oliver-graf.md) and icefest |
| Battery | [SBH100](../entities/device-sbh-battery.md), two modules at unit 200; at its 5 % minimum, SoH 99 % |
| Export limit | on (13087 = 0xAA), 15000 W held, bounds 0-15000 W |
| Battery limits | 33047 = 7000 W, 33048 = 3600 W |
| Backup mode | on (0xAA) |

## What did not answer

Each dropped the connection, 3 of 3 rounds and field by field:

- `firmware_block_inverter` (13250), `firmware_block_communication_module` (13265), `firmware_block_battery` (13280)
- `meter_channel_2` (13200)

The same four blocks as on the old SH-RT versions ([95.03](../entities/firmware-sapphire-h-01011-95-03.md),
[95.01](../entities/firmware-sapphire-h-01011-95-01.md), [51.05](../entities/firmware-sapphire-h-01011-51-05.md),
[71.21](../entities/firmware-sapphire-h-01011-71-21.md)). Every newer PEARL-H answered 13250, through a WiNet-S, a Logger
and over RS485 alike ([oliver-graf](../entities/installation-oliver-graf.md), P071, version 1 `01011.01.45`), so the
firmware is the cause, not the Modbus server: [01011.01.30](../entities/firmware-pearl-h-01011-01-30.md) is gated in
`ABSENT_ON_FIRMWARE`. 2612-2659 refused too, as on the T series.

## The capability test

Two runs, both outcome 3 (checks skipped or inconclusive), every setting left as found. Watched and did as told: the
forced charge (1250 W asked, 1249 W), the global MPP scan, the [site import limit](../entities/register-32998.md)
(510 W asked, 405 W during), the EMS heartbeat, backup mode, load control, the weekend discharge enable, the EMS mode
options and a restart (stopped after 2.1 s, running after 127 s, settings kept). Read back as written: 33047, 33048,
battery_max_soc, the forced power and the export limit; [13074](../entities/register-13074.md) stores as handed (the
no-op probe). 33208, the forced-charging days beside [33209](../entities/register-33209.md), refused with 0x04 for both function
codes, as the T series' charge window did at [Mike Grant](../entities/installation-mike-grant.md). Not run: the
battery's minimum and backup reserve, the forced discharge and the charge ceiling (battery at 5-6 %), and the export
cap on PV (no export).

## What it settles

- A firmware without 13250 on the T series too, so its entry carries it, and on the integration's side the export
  limit writes on 2582 alone, as on 95.03.
- RS485 through a Modbus server reads as direct, the same as through a Waveshare gateway.
