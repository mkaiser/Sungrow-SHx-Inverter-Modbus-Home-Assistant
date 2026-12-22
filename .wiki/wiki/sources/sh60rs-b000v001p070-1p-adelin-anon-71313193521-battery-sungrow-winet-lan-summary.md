---
type: source
title: sh60rs-b000v001p070-1p-adelin-anon-71313193521-battery-sungrow-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh60rs-b000v001p070-1p-adelin-anon-71313193521-battery-sungrow-winet-lan.json
ingested: '2026-12-22'
created: '2026-12-22'
tags:
  - diagnosis
  - sh60rs
  - sunstone-h-b000-v001-p070
  - adelin
  - winet
  - sbs050
---

# SH6.0RS, B000.V001.P070, adelin, a WiNet-S on Ethernet, the PV cut watched

Read 2026-12-22 at 09:21 UTC by the integration, schema 33, posted to issue #786. The second reading of
[adelin](../entities/installation-adelin.md)'s SH6.0RS, after
[the first](sh60rs-b000v001p070-1p-adelin-anon-52487650120-battery-sungrow-winet-lan-summary.md): same model, firmware,
dongle, batteries and owner's answers, and it carries that reading's capability test run (2026-12-21 08:21 UTC) as its
run 0. Its second run is 2026-12-22 09:26 UTC.
Source: `device-diagnosis/results/inverter/sh60rs-b000v001p070-1p-adelin-anon-71313193521-battery-sungrow-winet-lan.json`.

| What | Value |
| --- | --- |
| Model | [SH6.0RS](../entities/device-sh-rs.md), type code `0x0D10`, single phase |
| Stand-in serial | `anon-71313193521`, where the first reading has `anon-52487650120`; the dongle's and the three packs' stand-ins differ too |
| Firmware | [`SUNSTONE-H_B000.V001.P070`](../entities/firmware-sunstone-h-b000-v001-p070.md) |
| Communication module | [WiNet-S](../entities/device-winet-s.md), `WINET-SV200.001.00.P045`; 6100 refused |
| Battery | three SBS050-V11, `SBSBCU-S_22011.05.03` |
| Other pollers (owner) | evcc and a WiNet extractor, through a Modbus proxy |

**Every stand-in changed between the two readings** of one device a day apart. `stand_in`
(`src/sungrow_modbus/document_privacy.py`) is a bare SHA-256 of the serial and did not change in between, and the first
file is byte for byte what was posted. So the inverter, or the integration, handed it a different string. Why is open:
T-249 (Stand-in drift).

## The second run

976 W of PV, the battery at 25.0 %, its floor.

- **The PV cut acts**: DC power 976 W before, 0 W during, 819 W after, by the behaviour, which a dongle cannot spoil.
  [31211](../entities/register-31211.md) answers 0x55.
- **The forced charge acts** again: 1284 W for 1250 W, 508 W before and 502 W after.
- The upper bound of 13057 (`battery_max_soc`) could not tell: 101 % refused with 0x04 through the dongle, which refuses
  writes when busy.
- Not watched: the forced discharge and the charge ceiling (the battery at its 25 % floor), the export limit (no export),
  the charge window (the owner's schedule is on), the discharge windows (-282 W, under the 500 W needed).

## The plausibility checks

Over 43 hours: the power balance, the battery's and the trackers' voltage times current and the meter against the
export power match. **The daily import counter (13036) stood at 0 again** while the lifetime one rose five times by
1.0 kWh, as in the first reading.

## Against the code

- P070 joins `CONFIRMED_ON_FIRMWARE` for the PV cut (`src/sungrow_modbus/hybrid_inverter/capabilities.py`): the switch
  **Cut PV generation** appears on P070.
- Nothing else is new: every other verdict is the first reading's.
