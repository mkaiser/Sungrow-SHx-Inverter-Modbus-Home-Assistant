# nicklas-la's SG15RT, recorded across a second day, 2026-12-04

From the recording in a Home Assistant diagnostics download (integration 0.1.65) posted to issue
#786 by nicklas-la on 2026-12-04 at 14:52 UTC
([comment](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7414987775)).
The diagnosis section of the same download is committed as
`device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536-3.json`; the
recording itself is not committed, and these figures were taken from it at ingest.

The recording (schema 1, `string_inverter`): 2026-12-04 07:06:29 to 14:36:39 UTC, a sample every
60 s (411 samples: 8 full, 403 changes only) and a register dump every 900 s (31: the first whole,
the rest the words that changed). The entry's options allowed the power limitation check
(`capability_test_sg_limitation` on) and not start/stop. The owner: "here is today's log from
version 0.1.65".

## The day

| UTC | Total active power (5031) | Total DC power (5017) | Work state (5038) | Daily PV (5003) |
| --- | --- | --- | --- | --- |
| 07:06 | 0 W | 0 W | standby | 0.0 kWh |
| 08:12 | 235 W | 259 W | run | 0.1 kWh |
| 09:32 (peak) | 1273 W | 1308 W | run | 0.6 kWh |
| 10:54 | 761 W | 794 W | run | 1.8 kWh |
| 12:30 | 956 W | 963 W | run | 3.0 kWh |
| 13:34 | 114 W | 162 W | run | 3.7 kWh |
| 14:29 | 0 W | 0 W | standby | 3.7 kWh |

- **Peak 1273 W AC at 09:32 UTC**, 8.5 % of the SG15RT's 15 kW. Output was at or above 600 W in
  177 samples between 09:11 and 13:13 UTC. Daily PV ended at 3.7 kWh, monthly PV (5128) at 9.6 kWh.
- **Work state**: standby, then starting and standby alternating 07:09 to 07:49, run from 07:53 to
  14:05, starting 14:07, standby from 14:13.
- **Trackers, the day's highest per tracker**: MPPT1 348.0 V, 1.4 A, 450 W; MPPT2 551.8 V, 3.1 A,
  1077 W. MPPT3 to MPPT12 read 0.0 V and 0.0 A in every sample.
- **At the peak**: MPPT1 332.5 V 1.3 A, MPPT2 547.3 V 1.5 A; phases 226.4 / 224.8 / 227.2 V at
  1.9 A each; power factor 1.0, reactive -1 var, apparent 1274 VA, grid 50.06 Hz (5148), inverter
  temperature 16.6 °C, bus voltage 659.2 V.
- **Meter block** (5083-5104): every power and energy 0 throughout, exported energy included.
- **Per-string currents** (input 7013-7032, from the dumps): 7013 highest 126, 7015 highest 115,
  7016 highest 188; 7014 and 7017-7032 read 0 in every dump.
- **Power limitation** (5008) 110.0 % and 5007 `0xAA` all day; holding 5008 read 1100 in the
  whole dump, and only the clock (holding 5001-5005) changed in the later ones. No capability test
  ran: 0.1.65 still waits for output over 20 % of the rating.
