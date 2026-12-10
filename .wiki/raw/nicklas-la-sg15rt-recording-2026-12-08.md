# nicklas-la's SG15RT, recorded across a third day, 2026-12-08, and the next morning

From the recordings in two Home Assistant diagnostics downloads posted to issue #786 by nicklas-la: on
2026-12-08 at 20:48 UTC, integration 0.1.67
([comment](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7530796787)),
and on 2026-12-09 at 07:45 UTC, integration 0.1.68
([comment](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7544137409)).
The diagnosis sections are committed as
`device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536-4.json` and `-5.json`;
the recordings are not committed, and these figures were taken from them at ingest.

Both recordings (schema 1, `string_inverter`): a sample every 60 s, a register dump every 900 s. The first runs
2026-12-07 21:29 to 2026-12-08 20:44 UTC (425 samples, 94 dumps), the second 2026-12-08 21:10 to 2026-12-09
07:39 UTC (47 samples, 42 dumps). The options allowed the power limitation check and not start/stop.

The owner, with the first: "I'm almost certain that I had auto repeat turned on. [...] It was waiting for the power
limit to exceed 400W or 4%. However, the test finished just one minute after the inverter started. I believe the
power output was only around 100W." With the second: "It appears to be the same result; the test finished before 4%
output power was reached."

## 2026-12-08

| UTC | Total active power (5031) | Total DC power (5017) | Work state (5038) | Daily PV (5003) |
| --- | --- | --- | --- | --- |
| 07:45 | 21 W | 82 W | run | 0.0 kWh |
| 08:58 | 344 W | 376 W | run | 0.2 kWh |
| 10:00 | 437 W | 441 W | run | 0.7 kWh |
| 11:13 | 639 W | 653 W | run | 1.3 kWh |
| 11:54 (peak) | 957 W | 987 W | run | 1.8 kWh |
| 12:48 | 650 W | 701 W | run | 2.6 kWh |
| 13:30 | 121 W | 167 W | run | 2.9 kWh |
| 14:20 | 0 W | 0 W | standby | 2.9 kWh |

- **Work state**: starting and standby alternating 07:09 to 07:41, run from 07:45 to 14:17, standby from 14:20.
- **Output was 600 W or more in every sample from 11:13 to 12:48 UTC** (89 samples), the range the limitation's
  effect check needs on a 15 kW inverter.
- **No gap in the samples outside the dumps**: from 07:45 to 14:18 every minute has a sample or a dump. The recording
  takes no sample while a diagnosis or a test holds the link, so no run longer than about a minute took place.
- **Trackers, the day's highest**: MPPT1 350.8 V, 0.9 A, 316 W; MPPT2 571.4 V, 2.6 A, 908 W. MPPT3 to MPPT12 read 0.
- **Per-string currents** (input 7013-7032, from the dumps): 7013 highest 93, 7015 85, 7016 182; the rest 0.
- **Power limitation**: 5007 `0xAA` and 5008 110.0 % in every sample; 5006 0xCF.
- **Meter block**: energy 0 throughout.

## 2026-12-09, until the download

Starting 07:03 and 07:32, standby between, run from 07:36 at 83 W; the download followed at 07:40. 5007 and 5008
unchanged.
