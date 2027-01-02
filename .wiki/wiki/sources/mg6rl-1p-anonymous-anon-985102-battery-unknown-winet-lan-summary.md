---
type: source
title: mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan.json
source_path: ../device-diagnosis/results/inverter/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan.json
ingested: '2026-12-31'
created: '2026-12-31'
tags:
  - diagnosis
  - mg6rl
  - mg
  - barite-h-b001-v001-p021
  - winet-s2
  - read-only
---

# MG6RL on BARITE-H P021, anonymous, through a WiNet-S2: the first MG read

Home Assistant's diagnosis on 1.0.12, read 2026-12-31 at 00:32 UTC (schema 35), read only. Posted with #840
(*MG6RL Support*); the document says `anonymous`, so its owner stays unnamed. Source:
`device-diagnosis/results/inverter/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan.json`.
The first of three readings of this machine, before
[the first extended run](mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2-summary.md) and
[the second](mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3-summary.md).

| | |
| --- | --- |
| Model | [MG6RL](../entities/device-mg.md), type code `0x0D28`, single phase |
| Stand-in serial | `anon-985102` |
| Firmware | [`BARITE-H_B001.V001.P021`](../entities/firmware-barite-h-b001-v001-p021.md) (13250); version 1 `BARITE-H_01011.01.21`, version 2 `BARITE-H_03011.01.21`, DSP `MDSP_SUNSTONE-H_V11_V01_A` |
| Transport | a [WiNet-S2](../entities/device-winet-s.md) on the LAN, port 502 (owner); 6100 refused, so the verdict reads *through a communication module* |
| Battery | 48 V, about 60 Ah, rebuilt with cells of unknown type, no BMS communication (owner, in #840); 5639 reads 2.88 kWh, SoH 0 % |

36 of 40 blocks answered; 2613, 2629, 6227 and 6596 refused with an exception, every round, as on every
dongle path ([WiNet-S](../entities/device-winet-s.md)).

## What it shows

- **The BMS limits read 0**: `bms_max_charging_current`, `bms_max_discharging_current` and `bdc_rated_power` are
  all 0. The owner set 8 A and 18 A in the app, and saw them read for about ten minutes during commissioning
  (#840). With no BMS communication 0 is the inverter's answer, and the integration reads it as absent
  ([zero means absent](../concepts/zero-means-absent.md)).
- **Tracker 2 reads about 189 V and 0.1 A with nothing connected**, at night too (#840: about 18 W). A floating
  input, not a string.
- **The running states seen** over a day of observations: Running, Standby, Starting, Key stop, Emergency
  Charging Operation (0x4001), forced mode (0x0800) and **Fault (0x5500) on 47 polls**. The owner reports a grid
  overvoltage on 2026-12-30 (app fault code 2) for about three minutes, during which `fault_reported`,
  `any_alarm` and every fault word stayed 0 (#840). `fault_reported` was built from the fault words only
  then; it is on in the Fault state as well now (`src/sungrow_modbus/hybrid_inverter/derived.py`). Why the words
  stayed 0 is open; T-028 (Fault words in fault) holds the question.
- **Plausibility**: power balance (0.969 over 240), battery V×I (0.999), the meter's phases and export power,
  daily import against power and the midnight reset matched.
- **33208** read 85 here, in the block; the extended runs show it differs read alone (below).
