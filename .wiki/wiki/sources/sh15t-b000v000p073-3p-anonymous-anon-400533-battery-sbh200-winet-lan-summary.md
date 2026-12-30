---
type: source
title: sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan.json
ingested: '2026-12-27'
created: '2026-12-27'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p073
  - winet-s
  - sbh200
  - capability-test
---

# SH15T on P073, anonymous, an SBH200 through a WiNet-S2

Read 2026-12-27 at 10:06 UTC by the integration's own diagnosis (schema 34) with this entry's polling held off, and
followed by one capability-test run at 10:18 UTC. Posted in #786; the document says `anonymous`. Source:
`device-diagnosis/results/inverter/sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan.json`.
**The first capability test on [P073](../entities/firmware-pearl-h-b000-v000-p073.md)**, and the first P073 read that
names no iHomeManager.

| | |
| --- | --- |
| Model | [SH15T](../entities/device-sh-t.md), type code `0x0E25`, 15 kW |
| Stand-in serial | `anon-400533` |
| Firmware | [`PEARL-H_B000.V000.P073`](../entities/firmware-pearl-h-b000-v000-p073.md), version 1 `PEARL-H_01011.01.47`; battery `SBHBCU-S_22011.04.11` |
| Transport | a [WiNet-S2](../entities/device-winet-s.md) on Ethernet, `WINET-SV300.001.03.P036` (owner; measured: 6100 refused, and mDNS names the board a WiNet-S2). The owner names a heat pump as another poller |
| Battery | [SBH200](../entities/device-sbh-battery.md), 20.27 kWh, at 81.5 %, SoH 100 %; the pack answers at unit 2 with its summary only, no cells or modules, as behind every dongle |
| Trackers | two in use (584 V, 673 V); MPPT3 and MPPT4 read 0 in daylight |
| Export limit | off (13087 = 0x55), 13000 W held, bounds 0-15000 W; 13088 reads 86.6 % |
| Battery limits | 33047 = 11800 W, 33048 = 12000 W |
| Backup mode | on (0xAA), reserve 80 % |
| Site import limit | 32998 reads 43.47 kW |

## What did not answer

Refused with 0x02, 3 of 3 rounds and register by register: `battery_firmware` (2629-2643), `sub_controller_firmware`
(2613-2627), `pv_generation_history` (6227) and `export_from_pv_history` (6596); 6100, 5741 and 5744 refused too. That
is what P073 refuses through a dongle on the other two machines. `direct_consumption_history` (6417) answered, every
month and year at 0 kWh.

## The capability test

One run, outcome 3 (checks skipped or inconclusive), every setting put back (twelve written back; a WiNet-S's readback
is a stale cache, so the restore was not read).

- **The PV cut works**: [31211](../entities/register-31211.md) = 0xAA took total DC power from 1838 W to 1 W, 1133 W
  after. P073 joins `CONFIRMED_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **The global MPP scan works**: tracker 1 went from 608 V to 222 V after [30230](../entities/register-30230.md) = 0xAA.
  P073 joins `CONFIRMED_ON_FIRMWARE` for it.
- **The EMS heartbeat did not end the charge**: 40 written to [13080](../entities/register-13080.md) under External
  EMS, and the battery was still charging 1251 W 66 s later (451 W before). The first firmware where the check ran and
  the charge went on. Through a dongle the test cannot read the EMS mode afterwards, so what kept it running is open:
  the firmware, the WiNet-S2 not passing the write of 13080 on, or something in the house writing 13080 again (on the
  other P073 machine an iHomeManager did). P073 is in `EMS_HEARTBEAT_CONTROL` all the same, from two other machines
  that ended the charge ([13080](../entities/register-13080.md)), so this one is a single house's exception.
- **A restart**: stopped after 2.0 s (13000 read `0x1300`), running again 129 s after the start command, settings kept.
- [13074](../entities/register-13074.md) stores a written word as handed: the held 13000 written back was accepted,
  and 600 W read back 600 through the dongle. As at [WS](../entities/installation-ws.md)'s SH25T.
- Read back as written, as far as a dongle's readback goes: 13059 (3 %), 13058 (95 %), 13100 (7 %), 33047 (1300 W),
  33048 (1400 W). The forced power's readback lost the link once.
- The forced charge reached 1250 W for 1250 W asked (455 W before, 305 W after); *could not tell*, because the house
  moved across the measurement. The same verdict for the charge ceiling and the
  [site import limit](../entities/register-32998.md) (620 W asked; import 685 W before, 1207 W during, 1118 W after).
- 32998's range words: 0 refused with 0x04, 5000 taken, and **5001 taken**, where every inverter read over a cable
  refuses 5001. Through a dongle that says nothing of the register.
- 33208, the forced-charging days, refused its own word with 0x04 by 0x06 and by 0x10, as on P067, P069 and P071.
- Write paths that took their own word: backup mode (13075), load control (13011, 13002), the weekend discharge enable
  (33179), EMS modes 2, 3 and 4.
- Not run: the forced discharge and the export cap under a discharge (battery at 81.5 % against the 80 % backup
  reserve), the export cap on PV (1289 W of export, 1812 W needed), the discharge windows (not discharging), the
  feed-in ratio write (limitation off).

The plausibility checks had eight observations in seven minutes: nothing judged but the battery counters.

## What it settles

- The PV cut and the global MPP scan on P073, both in the firmware table now.
- 13074 stored as handed on a second P073 machine, an SH15T.
- A heartbeat that did not end a charge, once, through a WiNet-S2; at [Tobi's](sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan-summary.md) a WiNet-S2 on P073 passed the write on, so a
  second Modbus client in this house (a Nibe heat pump talks to the inverter, by the owner in #786) is the likelier cause, unmeasured.
