---
type: source
title: sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan.json
source_path: ../device-diagnosis/results/inverter/sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan.json
ingested: '2026-12-14'
created: '2026-12-14'
tags:
  - diagnosis
  - sh10rs
  - sunstone-h-b000-v002-p073
  - kuzoncode
  - winet
  - sbh300
  - energybridge
---

# SH10RS, B000.V002.P073, KuzonCode, an SBH300 and an EnergyBridge through a WiNet-S2 on WiFi

Read 2026-12-14 at 03:31 UTC by `sungrow_diagnosis.py` (schema 33, library 0.1.74), read only, the address's
last two octets published, posted to issue #786
([comment](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7686870975))
for #806, where the owner set out what it shows. Source:
`device-diagnosis/results/inverter/sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan.json`.
**The first document with a `meter` section**: an [EnergyBridge](../entities/device-energybridge.md) at unit 3.

- **Firmware**: inverter `SUNSTONE-H_B000.V002.P073`, ARM and DSP `SUNSTONE-H_V11_V01_A`, battery
  `SBHBCU-S_22011.04.11`, communication module `WINET-SV300.001.03.P035`.
- **At the time**: no PV of its own (the owner's array is a SolaX of about 5 kW, AC-coupled on the
  EnergyBridge's channel 2), the inverter taking 3241 W from AC into the battery (439.5 V, -7.2 A, 53 %),
  the meter importing 77 W, EMS mode 0.
- **The pack answers at unit 2**: SoC 53.7 %, 441.3 V, 33.2 °C, health 100 %; its cell and module blocks refused.
- **The dongle refuses what it refuses on every SH-RS**: 6100, the meter's per-phase 5741 and 5744, the battery and
  sub-controller firmware blocks (2629, 2613) and both history blocks (6227, 6596), each with 0x02; 35 of 39 blocks
  answered, no connection lost.
- **The inverter's meter is the EnergyBridge**: `meter_active_power` 77 W, and `meter_channel_2_total_active_power`
  **-4654 W**, the SolaX's output through the bridge's second CT.
- **Its load reads -3224 W** (13008): 77 W imported plus the 3241 W the inverter took in, with channel 2 left out.
  The house was about 77 + 4654 - 3241 ≈ 1.49 kW. See *Against the code*.

## The EnergyBridge at unit 3

`unit 3 meter device code` answered 4212, and the window 4096-4300 was read raw, the serial at 4097-4106 masked,
the bridge published as a stand-in. Every field the integration maps from the point table decodes as the table says:

| Register | Raw | Reads |
| --- | --- | --- |
| 4096 protocol version | 368 | 368 |
| 4107 model | text | `EB80S` |
| 4117 manufacturer | text | **`LAZZEN`**, the bridge's maker, not Sungrow |
| 4127 device code | 4212 | EB80S |
| 4128 firmware | text | `B2F100E_74013.S2.11` |
| 4161 switch status | 2 | closed |
| 4163 channel 1 voltage | 2409 | 240.9 V |
| 4170 frequency | 4997 | 49.97 Hz |
| 4171 channel 1 power, S32 low word first | 65527, 65535 | -9 W |
| 4182 channel 2 power | 60970, 65535 | -4566 W, the SolaX at 4646 W by its own count that minute (#806) |
| 4209, 4211 channel 1 forward, reverse | 4585, 38 | 45.85, 0.38 kWh |
| 4213, 4215 channel 2 forward, reverse | 4, 13276 | 0.04, 132.76 kWh |
| 4217 breaker trips | 13 | 13 |

What the table leaves unscaled reads as follows:

- **4173 and 4184 repeat the channel totals** (-9 W, -4566 W): per-phase powers that equal the total on a
  single-phase bridge.
- **4179 = 584 and 4190 = 2068 read as currents at 0.01 A**: 5.84 A beside -9 W makes sense only with 4193 = 1267,
  about 1.27 kvar of reactive power, which at 240.9 V is 5.26 A, and channel 2's 4566 W is 18.96 A against 20.68 A.
  4195 repeats 4193. The owner's arithmetic, in #806; the scale of 4193 (var or 0.001 kvar, one integer) is
  not settled by one reading.
- 4201 = 1933 and 4203 = 1937, 4220 = 1 and 4221 = 14 have no name in the table.
- **The window ends at 4250**: 4138-4160 and 4251-4300 were refused one register at a time on an idle line, with
  32 answering addresses (mostly 0) above the inverter's three blocks.
- The channel 2 reverse counter rose 2.38 kWh in the 31 minutes between two of the owner's runs, about the array's
  output: it is that CT's energy, not a site total (#806).

## Against the code

- **The map holds**: every field in `src/sungrow_modbus/energybridge/registers.py` decodes to what the owner and
  the inverter read. Nothing to change.
- **The currents and reactive power** are a reading for registers the map leaves out; mapping them is
  T-191 (EnergyBridge currents).
- **The window**: `METER_BANDS` reads to 4300 on purpose, since a three-phase bridge may serve more; one reading of an
  EB80S does not shorten it.
- **The house load of an AC-coupled site is negative** where the coupled array is on the meter's channel 2: 13008
  leaves channel 2 out, and the integration shows 13008 as *Load power*. T-192 (Channel 2 house load): Configure
  now asks what is on channel 2 where it carries power, and a generator there joins the corrected sensors
  (`CONF_METER_CHANNEL_2`, `custom_components/sungrow_modbus/external.py`).
- **13200 answers on this SH-RS**, which V1.1.16 says the SH3.0-10RS does not support; the probe, not the family
  table, decides (`capabilities.resolve`), so the integration reads it here.
