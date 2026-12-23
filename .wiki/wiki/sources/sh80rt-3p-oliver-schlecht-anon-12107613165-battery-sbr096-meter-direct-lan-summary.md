---
type: source
title: sh80rt-3p-oliver-schlecht-anon-12107613165-battery-sbr096-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh80rt-3p-oliver-schlecht-anon-12107613165-battery-sbr096-meter-direct-lan.json
ingested: '2026-12-23'
created: '2026-12-23'
tags:
  - diagnosis
  - sh80rt
  - sapphire-h-01011-95-01
  - oliver-schlecht
  - direct_lan
  - sbr096
---

# SH8.0RT on 01011.95.01, Oliver Schlecht, the inverter's own LAN port

Read 2026-12-22 at 19:52:47 UTC by the standalone diagnosis (schema 34), read only, YAML polling paused for the run,
posted by apographon to issue #786 (comment 7966447991). Source:
`device-diagnosis/results/inverter/sh80rt-3p-oliver-schlecht-anon-12107613165-battery-sbr096-meter-direct-lan.json`.
**The first SH8.0RT that is not a V112 read here, and the first machine on `SAPPHIRE-H_01011.95.01`**, the oldest
version 1 read.

| | |
| --- | --- |
| Installation | [Oliver Schlecht](../entities/installation-oliver-schlecht.md) |
| Model | [SH8.0RT](../entities/device-sh-rt.md), type code `0x0E02`, 8 kW (5001 = 80) |
| Stand-in serial | `anon-12107613165` |
| Firmware | [`SAPPHIRE-H_01011.95.01`](../entities/firmware-sapphire-h-01011-95-01.md), version 2 `SAPPHIRE-H_03011.95.01`, `SUBCTL-S_04011.01.01`; ARM/DSP `…_V11_V01_B` |
| Transport | the inverter's own LAN port (owner and measured: 6100 answered); a WiNet-S on the network too |
| Battery | [SBR096](../entities/device-sbr-battery.md), three modules at unit 200; 14 %, SoH 96 % |
| Export limit | on (13087 = 0xAA), 9100 W held, bounds 2500-10500 W |
| Battery limits | 33047 = 33048 = 5000 W |

## What did not answer

Timed out 3 of 3 rounds, every other block answering in the same session; 126 link drops counted over the run:

- `firmware_block_inverter` (13250), `firmware_block_communication_module` (13265), `firmware_block_battery` (13280)
- `meter_channel_2` (13200)

The narrowing timed out register by register until its budget ran out. These are the four blocks
[01011.95.03](../entities/firmware-sapphire-h-01011-95-03.md) fails at fwitten, which close the connection there.

- 31211 (PV cut) and 13018 (PV power limitation) read the sentinel 0xFFFF: no PV cut, as on 95.03.
- Units 2 and 3 and 248 are silent: no slave, no wallbox, no EnergyBridge.

## Against the code

- `SAPPHIRE-H_01011.95.01` is not in `ABSENT_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`), so the
  integration polls the four blocks and loses a 10 s timeout on each slow poll. With the anonymous 51.05 reading
  ([its source](sh10rt-v112-3p-anonymous-anon-01395416727-battery-sbr128-meter-direct-lan-summary.md)) it is the evidence
  for adding both versions there (#813).
- 13250 unread means the export limit's write is refused in Home Assistant until the version is gated
  (`custom_components/sungrow_modbus/number.py`, `_async_write_scale`): a gated firmware writes with 2582 alone.
