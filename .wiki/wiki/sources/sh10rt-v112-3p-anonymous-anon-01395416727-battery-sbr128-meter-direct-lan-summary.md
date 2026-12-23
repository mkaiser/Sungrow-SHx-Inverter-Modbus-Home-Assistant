---
type: source
title: sh10rt-v112-3p-anonymous-anon-01395416727-battery-sbr128-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-3p-anonymous-anon-01395416727-battery-sbr128-meter-direct-lan.json
ingested: '2026-12-23'
created: '2026-12-23'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-01011-51-05
  - anonymous
  - direct_lan
  - sbr128
---

# SH10RT-V112 on 01011.51.05, anonymous, the inverter's own LAN port

Read 2026-12-22 at 18:07:37 UTC by the standalone diagnosis 1.0.1 (schema 34), read only, with the owner's Modbus proxy
stopped so nothing else polled; attached to issue #813, whose entry never finished setting up behind that proxy. No
reporter given. Source:
`device-diagnosis/results/inverter/sh10rt-v112-3p-anonymous-anon-01395416727-battery-sbr128-meter-direct-lan.json`.
**The first machine on a `51.0x` version 1 read here.**

| | |
| --- | --- |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), type code `0x0E0F`, 10 kW |
| Stand-in serial | `anon-01395416727` |
| Firmware | [`SAPPHIRE-H_01011.51.05`](../entities/firmware-sapphire-h-01011-51-05.md), version 2 `SAPPHIRE-H_03011.51.04`, `SUBCTL-S_04011.01.01`; ARM/DSP `…_V11_V01_B` |
| Transport | the inverter's own LAN port (owner and measured: 6100 answered, no link drop); a WiNet-S on the network too |
| Battery | [SBR128](../entities/device-sbr-battery.md), four modules at unit 200; 15.7 %, SoH 97 % |
| Export limit | on (13087 = 0xAA), 7000 W held, bounds 0-10000 W |
| Battery limits | 33047 = 10000 W, 33048 = 10600 W |
| Backup mode | off (0x55) |

## What did not answer

Timed out 3 of 3 rounds, every other block answering; the narrowing timed out register by register until its budget ran out:

- `firmware_block_inverter` (13250), `firmware_block_communication_module` (13265), `firmware_block_battery` (13280)
- `meter_channel_2` (13200)

The same four blocks as on [01011.95.03](../entities/firmware-sapphire-h-01011-95-03.md) and
[01011.95.01](../entities/firmware-sapphire-h-01011-95-01.md). This confirms the YAML package's reports of 13250-13280
missing on 51.0x (#660, #673), on one version. 31211 and 13018 read 0xFFFF: no PV cut.

## Against the code (#813)

- **Setup fails behind a proxy.** The owner's log: 13249 gets no answer, the integration gives up after 10 s, and modbus-proxy
  repeats the request for another 10 s. The next read (12999, the realtime tier) times out waiting behind it, and setup ends
  with "No register block answered". `SungrowInverter._async_update_components`
  (`src/sungrow_modbus/hybrid_inverter/device.py`) retries a lost connection once, not a timeout. PR #818 waits for the
  link after a silent block.
- **`51.05` is now in `ABSENT_ON_FIRMWARE`**, on this reading: the integration no longer asks these blocks, at setup or
  in a poll, which alone lets this entry set up behind the proxy.
- **The diagnostics download fails with HTTP 500 while the entry retries setup**:
  `custom_components/sungrow_modbus/diagnostics.py`, `_async_report`, reads `entry.runtime_data`, which a never-loaded
  entry does not have.
