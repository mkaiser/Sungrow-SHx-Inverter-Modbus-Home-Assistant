---
type: source
title: sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan.json
ingested: '2027-01-01'
created: '2027-01-01'
tags:
  - diagnosis
  - sh6.0rt-v112
  - sapphire-h-b001-v000-p023
  - josch
  - winet_lan
  - wallbox
  - ac011e-01
  - capability-test
---

# SH6.0RT-V112, B001.V000.P023, Josch, an AC011E-01 charging a car behind a WiNet-S

Extended test from Home Assistant on 1.1.0, read 2027-01-01 at 14:10 UTC (schema 35), posted in discussion #828. Source:
`device-diagnosis/results/inverter/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan.json`.

| | |
| --- | --- |
| Installation | [Josch](../entities/installation-josch.md) |
| Model | [SH6.0RT-V112](../entities/device-sh-rt.md), type code `0x0E0D` |
| Stand-in serials | inverter `anon-120547`, wallbox `anon-433367` |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md), version 1 `SAPPHIRE-H_01011.95.14` |
| Battery | [SBR096](../entities/device-sbr-battery.md) at unit 2, `SBRBCU-S_22011.01.30`; 1.3 to 2.1 % on the inverter, 6.3 % on the pack |
| Transport | a [WiNet-S](../entities/device-winet-s.md) on Ethernet, `WINET-SV200.001.00.P045`, 6100 refused |
| Wallbox | an [AC011E-01](../entities/device-wallbox.md) at unit 3, [33539](../entities/register-33539.md) 161 (RS485-1) |
| Other readers | none, by the owner |
| Capability test | outcome 3 (checks skipped or inconclusive), everything written back |

## The wallbox an inverter manages, on P023

The managed test, at 14:29 UTC, from the **inverter's own entry through the WiNet-S**: the first such run, and the first on a
firmware other than P022. Outcome 0, all three checks *the car did as it was told*:

| Check | What the car did |
| --- | --- |
| user current (33545, in user-defined mode) | drew 9.8 A after 9 s, for 10 A |
| floor | 5 A refused three times with 0x04 |
| start/stop (33540) | stopped after 6 s, charging again after 21 s |

The block held fast mode (33541 = 160), 6.0 A user current and grid purchase on before the run. So the mode was written to
user defined (163) and back to fast. **Not watched**: PV surplus (161), scheduled (162), grid purchase (33550) and the
window (33546-33549).

## The second AC011E-01

Beside [the first](sh10rt-v112-b001v000p023-3p-anonymous-anon-140762-battery-unknown-winet-summary.md), which was idle:

- **The same on both**, so the model's: 230 V, 16.0 A, 4140 W, 11040 W, type code `0x20DA`, the start mode 1, and the version text
  `AC011K-AE-25_V1.7.18`.
- **The version text is cut**: the owner's app shows `AC011K-AE-25_V1.7.186`. Library 1.1.0 asks for ten registers (21226-21235), twenty
  characters, and the text fills them all. The dump's next band starts at 21236 and read 0 there, but a read that starts
  inside a string gets zeros for its rest (`src/sungrow_modbus/dump.py`), so that 0 settles nothing. T-383 (Cut wallbox version).
- Charging at 10561 W: 15.3 to 15.5 A a phase, the setting (holding 21203) 15.8 A, the pilot 6.34 V, 21316 at 1 (0 on the idle one).
- **21313 read 0 before the session, then 233 and 250** in its first two minutes, the status going from 6 (completed) to 3 (charging).
- 21320 holds the time of the reading while charging, as on an AC22E-01.

## The inverter's checks

Through a WiNet-S a readback is not evidence; what the battery and the register's answer did is. See
[the capability test](../concepts/capability-test.md).

- **Forced charge**: 1250 W for 1250 W. **The charge window**: 4763 W.
- **[EMS heartbeat](../entities/register-13080.md)**: 40 written, the charge over 39 to 41 s later.
- **[Site import limit](../entities/register-32998.md): could not tell.** Import went from 12283 to 5723 W under an 11650 W cap and
  stayed at 5723 W after it, with the car as most of the load. Whether the inverter cut the car is not recorded.
- **[13074](../entities/register-13074.md) writes times ten**: 60000 W refused, the held 6000 W left as it was.
- Backup mode, load control, the weekend discharge switch and the EMS modes 2, 3 and 4 took their words; 13088 took 99 % and 13074
  read 5940 W. 32998 refused 0 and 5001 and took 5000.
- The restart: stopped after 2 s, running after 339 s, generating 2 s later, the settings kept.
- Not run: everything that needs a charged battery, PV or an export. The clock was not allowed.

## What did not answer

Refused with 0x02: the sub-controller (2613) and battery (2629) firmware, the histories from 6227, 6417 and 6596, 6100, 5741 and 5744.
Nothing came and went in three rounds. MPPT3 and MPPT4 read 0, the dongle's ([zero means absent](../concepts/zero-means-absent.md)).

## What the owner reports

- 1.1.0 takes 31 s to start where versions before took about 5 s: T-364 (Slow start with sub-devices).
- The iEnergyCharge app calls the wallbox's firmware the newest there is.
