---
type: source
title: sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan.json
ingested: '2026-12-28'
created: '2026-12-28'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p073
  - winet_lan
  - sbh100
  - proxy
  - capability-test
---

# SH15T on P073, Tobi, through a wired WiNet-S2 and a Modbus proxy: a daily import counter that falls behind

Read 2026-12-28 at 09:17 UTC by the integration's own diagnosis (schema 34, 1.0.9) with this entry's polling held off,
with one capability-test run stamped 09:27 UTC. Posted in #786 and with the bug report #832. Source:
`device-diagnosis/results/inverter/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan.json`, committed with its stand-in cut to six digits
(`scripts/helpers/shorten_stand_ins.py`), otherwise unchanged. The first installation where a daily grid register was
seen standing still **above** 0.

| | |
| --- | --- |
| Model | [SH15T](../entities/device-sh-t.md), type code `0x0E25`, 15 kW |
| Stand-in serial | `anon-386851` |
| Firmware | [`PEARL-H_B000.V000.P073`](../entities/firmware-pearl-h-b000-v000-p073.md), version 1 `PEARL-H_01011.01.47`, version 2 `PEARL-H_03011.01.47`; module `WINET-SV300.001.03.P036`, battery `SBHBCU-S_22011.04.11` |
| Transport | a [WiNet-S2](../entities/device-winet-s.md) (its own mDNS record names the board) on Ethernet, behind a Modbus proxy (owner: `winet_lan`, proxy `yes`). Measured: 6100 refused, so *through a communication module* |
| Battery | [SBH100](../entities/device-sbh-battery.md), the pack answering at unit 2; at 15 %, SoH 100 % |
| Export limit | on (13087 = 0xAA), 10720 W held; 13088 reads 60 % |
| Battery limits | 33047 = 4500 W, 33048 = 15000 W |
| Backup mode | on (0xAA), reserve 15 % |
| Running state | `0x8200`, Dispatch Running, in all 2201 observations |

36 of 40 blocks answered, 3 of 3 rounds, none intermittent. Refused with an exception: 2613, 2629, 6227 and 6596, as
on P071 through a dongle.

## The daily import counter

The plausibility checks had 2201 observations from 2026-12-26 21:36 to 2026-12-28 10:16 (+01:00). *Daily counters keep up
with the totals* failed on daily import (13036) alone. While total import (13037) rose 1.0 kWh, 13036 stood at:

| until | 13036 |
| --- | --- |
| 13:16 | 0 kWh |
| 18:39 | 1.8 kWh |
| 19:43 | 1.9 kWh |
| 05:23 | 0 kWh |
| 08:41 | 0 kWh |

So it does count, but short: between 18:39 and 19:43 it moved by one step while the total rose by about a kWh. It is
zeroed at midnight like the others (3.0 kWh to 0 at 23:59). Daily export (13045), PV (13002) and the battery's counters
kept up. At 09:17 UTC the register read 0.0.

The owner saw the sensor drop from 4.8 to 0.9 kWh on 2026-12-27 between 14:00 and 15:00 without a change in the total
(#832). That fits the integration's own stand-in on 1.0.9: it counted the day from the total while 13036 read 0, and
went back to the register as soon as that left 0. No recording of the moment is in the document.

Cause unknown. [jusmop](../entities/installation-jusmop.md)'s SH15T on P069 kept both daily grid registers at 0; other
SH-Ts through a WiNet-S count them. The [P073 machine over RS485](sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)
was observed for two minutes only, so whether the dongle, the proxy or the firmware does it is open.

## The capability test

One run with 0.5 kW of PV and the battery at its 15 % reserve, outcome 3 (checks skipped or inconclusive). Every one of
the 45 settings is reported restored; through a WiNet-S that means the writes were taken, not that they were read back.

- **The EMS heartbeat ended the charge through a WiNet-S2**: 40 written to [13080](../entities/register-13080.md), and a
  1250 W charge ended by itself between 39 and 41 s later. The [other P073 machine behind a WiNet-S2](sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan-summary.md)
  went on charging, so that was not the dongle as such.
- **The PV cut** ([31211](../entities/register-31211.md)): 910 W, 1 W, 772 W. **The global MPP scan**
  ([30230](../entities/register-30230.md)): tracker 2 from 574 V to 324 V.
- The feed-in ratio: 13088 held 60 %, 70 % written, 70.0 % read back, [13074](../entities/register-13074.md) 10720 W then
  12510 W, where 12502 W would follow. Through a dongle, so possibly its cache.
- 13074 stores a written word as handed (the held 10720 written back was accepted).
- A restart: stopped after 2.0 s, running again 145 s after the start command.
- 33208 refused its own word with 0x04 by 0x06 and by 0x10, as on P067, P069,
  P071 and the other P073 machines ([33209](../entities/register-33209.md)).
- Could not tell: the forced charge (1250 W reached for 1250 W asked, but the house was 305 W different afterwards) and
  the upper bounds.
- Skipped: the discharge checks and the charge ceiling (battery at 15 %), the export limit (32 W of PV export), the
  import limit (778 W from the grid), 33048 (its 15000 W is outside what the device takes back now, 10 to 7145 W).

## Auto repeat never ends here

The owner reports runs "every couple minutes" for some checks. Two of the skipped checks can be settled by no run here:
the forced-charging window (33208 refuses its own word) and the upper bound of 33048. A run that skips a check does not
count as a try, so both stay due in every state of the house and auto repeat goes on, five minutes after a run that
settled something and 30 to 60 minutes after one that did not (`ledger.awaited` in
`src/sungrow_modbus/capability_test/ledger.py`, fed this document's block).
