---
type: entity
title: S1600S microinverter
tags: [inverter, microinverter, s1600s]
created: '2026-12-20'
---

# S1600S microinverter

Sungrow's microinverter with four PV inputs, 1600 W, single phase; the S450S (one input), S800S and S1000S (two) are its
siblings. **Two units read**, at [PVSonnenfreund](installation-pvsonnenfreund.md) on `PEARL-S_03001.02.04`
([one](../sources/s1600s-pvsonnenfreund-anon-067133-summary.md), [the other](../sources/s1600s-pvsonnenfreund-anon-335471-summary.md)):
the model text at 2516 and the firmware at 2582 answer, and the SG and hybrid blocks (input 4950-5215, holding 5000-5159)
do not. The integration finds one, shows its readings, read only, and offers its diagnosis. What is known comes from
[the owner's register overview](../sources/s1600s-register-overview-pvsonnenfreund-2026-12-30-summary.md), which
replaces [their earlier list](../sources/s1600s-registers-pvsonnenfreund-2026-10-24-summary.md) where the two differ, from two units,
[a forum thread and openWB](../sources/microinverter-registers-forum-and-openwb-2026-12-20-summary.md), and
[Sungrow's datasheet and manual](../sources/s1600s-datasheet-v10-and-user-manual-ver15-summary.md).

- **It answers Modbus TCP locally**, on port 502 at unit 1, by that owner's report. The manual documents the port for
  third-party systems and says it is **disabled by default**, not how to enable it;
  owners name a switch in the app's local access.
- **It is offline at night**, which the manual calls normal: silence after dark is no fault and no missing device.
- **Its map is its own**: total yield at 5228, AC power at 5232, the PV inputs at 5333-5340, the serial at 5378 and again
  at 2505, the operating status at 5221 (0x0000 running, 0x8200 running limited, 0x1300 stopped, 0x1400 standby,
  0x1600 starting). The [SG](device-sg-rt.md)'s block (5003-5148) is not in it; 4990 and 5000 answer neither as input
  nor as holding. S800S owners read the same 5333-5336, 5644 and 5646
  ([overview](../sources/s1600s-register-overview-pvsonnenfreund-2026-12-30-summary.md)).
- **The power limitation is holding 31204 and 31206**: 31204 the switch (0xAA on, 0x55 off), followed in both
  directions when switched in the app; 31206 the limit in 0.1 W, by two values (8000 at 800 W, 6000 at 600 W). Input 5506 (state: 0 off,
  2 on) and 5509 (the limit in W) read it back. Holding 31205 follows too, in 0.1 % of the rated 1600 W (500, 375): a setting
  of its own or a mirror is open ([three runs](../sources/s1600s-pvsonnenfreund-anon-067133-2-summary.md)). Only read so far: nobody has written either over Modbus
  ([overview](../sources/s1600s-register-overview-pvsonnenfreund-2026-12-30-summary.md)).
- **Holding registers answer too**: 9 (operating state), the clock at 30020-30025, the installed PV power at 31225,
  32214 (AC power, apparent or the magnitude of active: not 5232, which reads 0 while the unit draws from the grid),
  32230 (temperature) and 32223 (always 2, meaning unknown). The owner's scans got exception responses in input
  4950-5215 and holding 5000-5159, where the diagnoses recorded `no_answer`, and a block read across input 30339 came
  back shifted by one address ([overview](../sources/s1600s-register-overview-pvsonnenfreund-2026-12-30-summary.md)).
- **In the mesh only one unit may answer.** Units that leave the WLAN for the mesh are still in the cloud but no longer answer
  Modbus; a better signal brought one back.
- **No Sungrow document names its registers**: not its manual, nor the hybrid, SG, iHomeManager or Logger protocols
  ([where they are](../queries/where-are-sungrows-documents.md)).

## What the integration shows

The owner's map, as `src/sungrow_modbus/micro_inverter/registers.py` declares it: state, AC and DC power, apparent power,
power factor, grid, temperature, total yield, power, voltage, current and yield of each PV input, and the power limit as
set. All five documents of the two units decode by it: 5236 is the sum of the four input powers in each, and the figures the
owner read in the app beside two of them match (`tests/test_micro_inverter_entities.py`). The yields per input
(6008-6015), which the owner only assumes, rose 1.09 kWh between two documents a day apart where the AC yield
rose 1.0 kWh.

- **The model decides the PV inputs**, not the registers: an unused input reads 30.0 V and 0 A, not "unavailable".
- **5245 has no unavailable value**: 0xFFFF is -0.1 °C. 5506 showed 32, 256 and 8192 too, which stay without a meaning.
- **Left out**: 5234 (reactive power, only ever 0), 5246 (always 2, called an insulation resistance in kOhm by the app, far
  below what a working unit has), 5656 (a mask of the inputs), and every holding register.
- **Unproven**: the word order of the 32-bit values, as each high word has read 0; the map on the S450S, S800S and S1000S; and
  how the integration's own polling behaves on a real unit, which nobody has run yet.

## How the integration finds one

Where unit 1 refuses 4990 or names no serial there, the search asks for a model text at 2516 that is exactly one of the
four models, then the serial at 5378 (`src/sungrow_modbus/discovery.py`, `async_identify_micro_on`). Its diagnosis
reads the reported ranges raw, holding 32200-32250 included, and masks the serial
(`src/sungrow_modbus/micro_inverter/`). Both registers hold on two units on `PEARL-S_03001.02.04`, and 4990 and 5000 do
not answer there ([one](../sources/s1600s-pvsonnenfreund-anon-067133-summary.md),
[the other](../sources/s1600s-pvsonnenfreund-anon-335471-summary.md)).

What finding one takes beyond that:

- on the owner's side: port 502 switched on, daylight, and each unit on the WLAN itself rather than behind the mesh;
- for Home Assistant to announce one by itself: its MAC prefix, host name and mDNS record, none of them known. The manual
  lists port 5353 for the units finding each other.

Which register holds its power limit is what the interactive diagnosis step `micro_inverter_power_limit` asks
([interactive diagnosis](../concepts/interactive-diagnosis.md)): it watches input 5506 and 5509 and holding 31204 and
31206 while the owner sets a limit in the app and types it in W, and judges the unit of 5509 and of 31206 against the
typed value (`src/sungrow_modbus/micro_inverter/interactive_diagnosis.py`). The readback holds 0 and 800 on the two
units: the diagnoses' dumps are keyed by protocol address, 5505 and 5508. The diagnosis reads holding 31200-31229 too
(`dump.MICRO_INVERTER_BANDS`), so runs without Home Assistant, the limit changed in the app between them, answer the same; [three did](../sources/s1600s-pvsonnenfreund-anon-067133-2-summary.md), and settled both units. The firmware is read once at setup and files the runs (`custom_components/sungrow_modbus/entry_kinds.py`).

Open: whether 0x0904 at input 2515 is a type code (one model read), how many connections it takes, and whether the
limitation can be written at 31204 and 31206, what it does to the output, and what is left of it after a restart. The work is T-225 (S1600S microinverter support).
