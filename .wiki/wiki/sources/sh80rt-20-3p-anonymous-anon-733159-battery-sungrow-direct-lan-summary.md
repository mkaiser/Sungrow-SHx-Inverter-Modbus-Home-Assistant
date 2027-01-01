---
type: source
title: sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan.json
ingested: '2027-01-01'
created: '2027-01-01'
tags:
  - diagnosis
  - sh80rt-20
  - sapphire-h-b001-v000-p023
  - winet-s
  - capability-test
---

# SH8.0RT-20 on 01011.95.14, anonymous, through a WiNet-S that forwards little: no live values

Home Assistant's diagnosis with its kept test runs, read 2026-12-31 at 21:11 UTC (schema 35), posted to #786. The first
SH8.0RT-20 here. Source:
`device-diagnosis/results/inverter/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan.json`.

| | |
| --- | --- |
| Model | [SH8.0RT-20](../entities/device-sh-rt.md), type code `0x0E12`, 8 kW, three phase |
| Stand-in serial | `anon-733159` |
| Firmware | version 1 `SAPPHIRE-H_01011.95.14`, version 2 `SAPPHIRE-H_03011.95.14SU`; 13250, 13265 and 13280 refused. 95.14 is [P023](../entities/firmware-sapphire-h-b001-v000-p023.md) wherever both are read |
| Battery | an [SBR096](../entities/device-sbr-battery.md) (owner), at unit 2; 4.3 % on the inverter, 9.1 % on the pack |
| Transport | a [WiNet-S](../entities/device-winet-s.md): 6100 refused, and the address announces itself as `WiNet-S` over mDNS. The owner answered *direct LAN*, and the file name repeats it |
| Capability test | 13 runs, outcome 3 (checks skipped or inconclusive), everything put back |

## What this dongle does not forward

- **It refuses 5115-5116, 5214-5215, 5242, 13200-13207, 13250, 13265 and 13280**, every round, with exception code
  **0x00**, which is no Modbus code. Every other WiNet-S in the corpus forwards 5115, 5214, 5242 and 13200, and refuses with 0x02.
- **5631 is refused alone and answers inside a longer read** (0, in 5601-5664), as the battery's capacity at 5639 is.
- **It took the whole fast block of the integration the reading came from**: with one component for all, the trackers, phases,
  grid power, currents and 13020 went with 5115. 13020 itself answers, 193.5 V. 5115, 5242 and 5631 are components of
  their own since (`layout.ISOLATE`); with this house's words the live values and the battery are there (`tests/test_sparse_dongle.py`).
- **Without 13020 no battery is granted**, so no battery sensor or control was there, and the test left every battery check out.
  The power checks of the plausibility never got a reading in two and a half days.
- Which firmware the dongle runs is unknown: 13265 is refused. Its mDNS record names only the board, where newer ones list the
  devices behind them.

## What the runs say

- [Register 13017](../entities/register-13017.md) **woke it from a low-SoC standby**: out of standby after 227 s, running after
  307 s, back 26 s after 0x55.
- The restart stopped after 2 s and ran again after 368 s, the settings kept. EMS modes 2, 3 and 4, the start thresholds,
  the load control, the backup mode and the weekend discharge enable took their words; through a dongle the read-back is no proof.
- [Register 13074](../entities/register-13074.md) was never written: the probe's own word (8000) came back with exception 0x00,
  and the scale is known for P023 by its package name only, which this dongle does not give.
- **Ten runs, one an hour, found only that check to try again**: auto repeat had nothing else left to do there.
- **13036 stood at 8.0 kWh over two midnights** while its total rose 1 kWh four times in a night, and the daily direct
  consumption at 2.5 kWh beside it; the PV and battery counters reset at 23:59. The first SH-RT with a standing daily
  import. T-229 (Stuck daily counters).
