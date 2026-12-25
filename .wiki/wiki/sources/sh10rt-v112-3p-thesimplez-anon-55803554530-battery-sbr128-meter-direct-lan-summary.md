---
type: source
title: sh10rt-v112-3p-thesimplez-anon-55803554530-battery-sbr128-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-3p-thesimplez-anon-55803554530-battery-sbr128-meter-direct-lan.json
ingested: '2026-12-25'
created: '2026-12-25'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-01011-71-21
  - thesimplez
  - direct_lan
  - sbr128
  - proxy
---

# SH10RT-V112 on 01011.71.21, TheSimpleZ, the inverter's own LAN port through a proxy

Read 2026-12-25 at 02:28:29 UTC by the standalone diagnosis on library 1.0.6 (schema 34), read only, at night, through a
Modbus proxy that Home Assistant and evcc kept polling through. Reported by
[TheSimpleZ](../entities/installation-thesimplez.md), whose name replaced `anonymous` in the document after the run. Source:
`device-diagnosis/results/inverter/sh10rt-v112-3p-thesimplez-anon-55803554530-battery-sbr128-meter-direct-lan.json`.
**The first machine on `71.21` read here.**

| | |
| --- | --- |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), type code `0x0E0F`, 10 kW |
| Stand-in serial | `anon-55803554530` |
| Firmware | [`SAPPHIRE-H_01011.71.21`](../entities/firmware-sapphire-h-01011-71-21.md), version 2 `SAPPHIRE-H_03011.71.18`, `SUBCTL-S_04011.01.01`; ARM/DSP `…_V11_V01_B` |
| Transport | the inverter's own LAN port (owner and measured: 6100 answered), behind a Modbus proxy |
| Battery | [SBR128](../entities/device-sbr-battery.md), four modules at unit 200; at its minimum, SoH 93 % |
| Export limit | on (13087 = 0xAA), 10000 W held, bounds 0-10000 W |
| Battery limits | 33047 = 10600 W, 33048 = 10600 W |
| Backup mode | on (0xAA) |

## What did not answer

Timed out 3 of 3 rounds, and field by field afterwards:

- `firmware_block_inverter` (13250), `firmware_block_communication_module` (13265), `firmware_block_battery` (13280)
- `meter_channel_2` (13200)

The same four blocks as on [01011.95.03](../entities/firmware-sapphire-h-01011-95-03.md),
[01011.95.01](../entities/firmware-sapphire-h-01011-95-01.md) and
[01011.51.05](../entities/firmware-sapphire-h-01011-51-05.md). The proxy hides how they fail: the document can only say
that no answer came.

Two more blocks timed out in every round, and each is read straight after one of the four: `faults` (13050) after 13200, and
`sub_controller_firmware` (2613) after 13250. Both answered later in the same run, 13050 in two halves and 2613 field by field, so
they are the silent block's cost to the next read ([contention](../concepts/contention.md)) and not absent.
31211 and 13018 read 0xFFFF: no PV cut, no PV power limitation.
