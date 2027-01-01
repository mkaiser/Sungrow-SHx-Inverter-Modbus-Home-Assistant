---
type: concept
title: The inverter's self consumption needs no meter
tags: [self-consumption, register-13034, meter, derived]
created: '2026-12-24'
---

# The inverter's self consumption needs no meter

What the inverter itself uses and loses is **PV (5017) + battery discharge (5214) − AC output (13034)**. The meter's
balance, PV + battery − export (13010) − load (13008), says the same only where the meter is on that inverter; without
one, export and load read 0 and it returns the whole PV power (#820).
`src/sungrow_modbus/hybrid_inverter/derived.py` (`inverter_self_consumption`) uses the first.

The evidence is the committed diagnoses (`device-diagnosis/results/`), 130 of which read all five values once each:

| Situation | Finding |
| --- | --- |
| Producing, meter on the inverter (55) | the two balances differ by 11 W in the median, by at most 50 W in 52 of them; the rest were not read at one moment |
| Of those, the battery above 1 kW either way (21) | all 21 within 50 W, so a moving battery changes nothing |
| Producing, export and load both 0 (14) | the meter's balance returns PV + battery whole: 20105 W where the AC output leaves 413 W ([SH20T](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-2-summary.md)), 2055 W against 65 W ([a cluster slave](../sources/sh10rt-v112-b001v000p023-3p-fwitten-anon-334424-battery-none-winet-summary.md)) |
| Standby, no PV, the battery at 0 (11) | AC output reads exactly 0 and the battery at most 6 W: the draw is visible in neither balance, and the meter's import is all counted in the load (#843) |
| Running, no PV, the battery at 0 (24) | AC output reads -22 to -81 W in 19: the inverter's own draw, which the balance reports |

[Three minutes of reads](../sources/mkaiser-self-consumption-balance-2026-12-24-summary.md) at one SH10RT agree too.

**Unknown while nothing is measured:** PV, battery and AC output all within 10 W of 0 (`IDLE_W` in `derived.py`),
which separates the two rows above. After a whole averaging window of that the sensor goes unknown
(`TimeWeightedAverage.nothing_to_read`), and the energy counter stands still.

**Where it stays unknown altogether:** an inverter with no battery that answers 5214 and 13022 with "unavailable" (fwitten's slave
on `SAPPHIRE-H_01011.95.03`); on P023 the same inverter answers 5214 with 0.

**On P023 at low PV** [5017](../entities/register-5017.md) can read 0 while the inverter produces, and the balance then reads about minus the AC output.
