---
type: source
title: sh10rt-v112-3p-jp-anon-03502042584-battery-sbr128-meter-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-3p-jp-anon-03502042584-battery-sbr128-meter-winet-lan.json
ingested: '2026-12-27'
created: '2026-12-27'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-01011-51-04
  - proxy
  - sbr128
  - capability-test
---

# SH10RT-V112 on SAPPHIRE-H 01011.51.04, JP, behind a Modbus proxy

Read 2026-12-27 at 16:19 UTC by the integration's own diagnosis (schema 34) with this entry's polling held off,
followed by one capability-test run at 16:43 UTC, after dark. Posted in #786 by jpwenzel; the document's reporter is
`JP`. Source: `device-diagnosis/results/inverter/sh10rt-v112-3p-jp-anon-03502042584-battery-sbr128-meter-winet-lan.json`.
**The first reading of [51.04](../entities/firmware-sapphire-h-01011-51-04.md)**, the version before the measured
51.05, and the first capability test on a `51.0x` firmware.

| | |
| --- | --- |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), type code `0x0E0F`, 10 kW |
| Stand-in serial | `anon-03502042584` |
| Firmware | version 1 [`SAPPHIRE-H_01011.51.04`](../entities/firmware-sapphire-h-01011-51-04.md), version 2 `SAPPHIRE-H_03011.51.03`, sub-controller `SUBCTL-S_04011.01.01`, battery `SBRBCU-S_22011.01.24`. The firmware block (13250) does not answer, so no `B001.V000.P0xx` name |
| Transport | a Modbus proxy with evcc beside Home Assistant (owner: `winet_lan`, proxy `yes`). **Measured: the inverter's own LAN port.** The capability test's read of 6100 answered, 5741 and 2613-2643 answer, and what fails times out and is never refused. A WiNet-S is on the network too (mDNS) |
| Battery | [SBR128](../entities/device-sbr-battery.md), four modules at unit 200, 12.8 kWh, at 62 to 65 %, SoH 95 % |
| Export limit | off (13087 = 0x55), 10000 W held, bounds 0-10000 W |
| Battery limits | 33047 = 7000 W, 33048 = 8500 W; start thresholds 33149 = 320 W, 33150 = 100 W |
| Backup mode | off |
| Site import limit | 32998 reads 20.0 kW |

## What did not answer

Timed out after 10 s, 3 of 3 rounds, and register by register as far as the narrowing got:

- `firmware_block_inverter` (13250), `firmware_block_communication_module` (13265), `firmware_block_battery` (13280)
- `meter_channel_2` (13200)

The four blocks of [51.05](../entities/firmware-sapphire-h-01011-51-05.md), [95.01](../entities/firmware-sapphire-h-01011-95-01.md),
[95.03](../entities/firmware-sapphire-h-01011-95-03.md) and [71.21](../entities/firmware-sapphire-h-01011-71-21.md);
51.04 is gated in `ABSENT_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`). The running entry had
given them up already (`custom_components/sungrow_modbus/silent_blocks.py`), so its readings list no failed component.
`faults` (13050, 30 registers) answered inconsistently between rounds. 31211 and 13018 read 0xFFFF: no PV cut, no PV
power limitation. The energy history (6227, 6417, 6596) and the EV-charger block answer.

**The document's own transport verdict, *not determined*, is an artefact**: the diagnosis that wrote it asked 13250
and then 6100, and behind a proxy a silent 13250 costs the next read its answer too. The probes now ask 6100 first, and
wait for the link after any probe left unanswered (`PROBES` in `src/sungrow_modbus/document_probes.py`,
`async_probe_words` in `src/sungrow_modbus/diagnosis.py`). The first probe, 5000, which follows the block read test, got no answer either, though the identity block read
the type code. The capability test asked 6100 by itself and was answered.

## The capability test

One run, outcome 3, every setting left as found, over the cable, so the readbacks count.

- **The EMS heartbeat works**: 40 written to [13080](../entities/register-13080.md) under External EMS ended a 1255 W
  charge between 39 and 41 s later, the inverter setting its EMS mode to 0.
- **The site import limit holds**: [32998](../entities/register-32998.md) at 1650 W took import from 2279 W to
  1604 W, 2302 W after. Its range words: 0 and 5001 refused with 0x04, 5000 taken.
- **The forced-charging window works**: 7295 W of charge while a window was open around now, from a battery
  discharging 694 W; [33208](../entities/register-33209.md) took its own word by 0x06, and window 2's six registers
  read back what was written.
- **The discharge windows work**: 1754.5 W of discharge, 0 W with every window moved away from now, 1069.5 W after.
- The forced charge (1255 W for 1250 W) and forced discharge (1245 W) did as told.
- The export limit under a discharge: export fell from 2546 W to 1170 W under a 1250 W cap, 2083.5 W after; *could not
  tell*, the house having moved 462 W. [13074](../entities/register-13074.md) stores a written word as handed here
  (the held 10000 accepted written back; 600 read back 600).
- A restart: stopped after 2.0 s (13000 read `0x0002`), running again **377 s** after the start command, settings kept.
- Upper bounds: 13059 refused 51 % and 13058 101 %; **33047, 33048, 13052, 33149 and 33150 each stored a value over
  the maximum the integration offers** (8600 W over 8500 W, 1010 W over 1000 W).
- Stored as written: 13059, 13058, 13100, 33047, 33048, 13074, 13052, 33149, 33150. Backup mode, load control, the
  weekend discharge enable and EMS modes 2, 3 and 4 took their words.
- Not run: the charge ceiling, the export cap on PV and the global MPP scan (no PV), the start thresholds (the battery
  outside 200 to 800 W), the feed-in ratio write (13088 does not read here).

The plausibility checks, 3932 observations since 2026-12-24, match on 21; the rest wait for export or a longer month.

## What it settles

- 51.04 lacks the same four blocks as 51.05, so it is gated, and its export limit writes on 2582's identity alone.
- Four controls watched on 51.04, now in `CONFIRMED_ON_FIRMWARE`: the EMS heartbeat, the site import limit, the
  forced-charging schedule and the discharge schedule.
- 13074 stored as handed on a `51.0x` firmware, where 51.05 was unmeasured.
