# nicklas-la's SG15RT, recorded across a sunny day, 2026-12-03

From the recording in a Home Assistant diagnostics download posted to issue #786 by nicklas-la on
2026-12-03 at 15:40 UTC
([comment](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7383551888)). The
diagnosis section of the same download is committed as
`device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536-2.json`; the
recording itself is not committed, and these figures were taken from it at ingest.

The recording (schema 1, `string_inverter`): 2026-12-03 06:44:04 to 14:59:14 UTC, a sample every
60 s (420 samples: 9 full, 411 changes only) and a register dump every 900 s (34: the first whole,
the rest the words that changed). The entry's options allowed the power limitation check
(`capability_test_sg_limitation` on) and not start/stop; the owner set *Extended test (auto repeat)*.

The owner: "It was really sunny today, so I ran the extended test (auto-repeat). Unfortunately, the
output did not exceed 20% of the inverter's rated capacity."

## The day

| UTC | Total active power (5031) | Total DC power (5017) | Work state (5038) | Daily PV (5003) |
| --- | --- | --- | --- | --- |
| 06:44 | 0 W | 0 W | standby | 0.0 kWh |
| 07:54 | 118 W | 121 W | run | 0.1 kWh |
| 09:15 | 624 W | 624 W | run | 0.5 kWh |
| 11:02 | 655 W | 630 W | run | 1.4 kWh |
| 11:53 (peak) | 1058 W | 1090 W | run | 2.2 kWh |
| 12:49 | 561 W | 562 W | run | 3.0 kWh |
| 13:42 | 132 W | 126 W | run | 3.3 kWh |
| 14:09 | 0 W | 0 W | standby | 3.3 kWh |

- **Peak 1058 W AC at 11:53 UTC**, 7 % of the SG15RT's 15 kW. Daily PV ended at 3.3 kWh, monthly
  PV (5128) at 5.9 kWh.
- **Work state**: standby, then starting and standby alternating 07:03 to 07:17, starting at 07:35,
  run from 07:39 to 14:01, starting 14:01, standby from 14:08, `uninitialized` for one sample at
  14:26, standby after.
- **Trackers, the day's highest per tracker**: MPPT1 338.6 V, 1.3 A, 390 W; MPPT2 577.1 V, 2.7 A,
  1048 W. MPPT3 to MPPT12 read 0.0 V and 0.0 A in every sample.
- **At the peak**: MPPT1 320.6 V 0.2 A, MPPT2 386.0 V 2.7 A; phases 228.8 / 227.2 / 230.4 V at
  1.4 A each; power factor 1.0, reactive -7 var, apparent 1059 VA, grid 50.01 Hz (5148), inverter
  temperature 16.2 °C, bus voltage 659.9 V, negative voltage to ground 0.0 V.
- **Meter block** (5083-5104): every power and energy 0 throughout, also daily and total exported
  energy, while the inverter fed in up to 1 kW.
- **Per-string currents** (input 7013-7032, from the dumps): 7013 highest 121, 7015 highest 99,
  7016 highest 184 (at 11:59, beside 7015 at 56); 7014 and 7017-7032 read 0 in every dump.
- **Power limitation** (5008) 110.0 % all day; no capability test ran.
