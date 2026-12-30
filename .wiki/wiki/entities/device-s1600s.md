---
type: entity
title: S1600S microinverter
tags: [inverter, microinverter, s1600s]
created: '2026-12-20'
---

# S1600S microinverter

Sungrow's microinverter with four PV inputs, 1600 W, single phase; the S450S (one input), S800S and S1000S (two) are its
siblings. **Read twice**, two units at [PVSonnenfreund](installation-pvsonnenfreund.md) on `PEARL-S_03001.02.04`
([one](../sources/s1600s-pvsonnenfreund-anon-067133-summary.md), [the other](../sources/s1600s-pvsonnenfreund-anon-335471-summary.md)):
the model text at 2516 and the firmware at 2582 answer, and the SG and hybrid blocks (input 4949-5214, holding 4999-5158)
do not. The integration finds one and offers its diagnosis; it has no sensors. What is known comes from
[an owner's register list](../sources/s1600s-registers-pvsonnenfreund-2026-10-24-summary.md), from two units,
[a forum thread and openWB](../sources/microinverter-registers-forum-and-openwb-2026-12-20-summary.md), and
[Sungrow's datasheet and manual](../sources/s1600s-datasheet-v10-and-user-manual-ver15-summary.md).

- **It answers Modbus TCP locally**, on port 502 at unit 1, by that owner's report. The manual documents the port for
  third-party systems and says it is **disabled by default**, not how to enable it;
  owners name a switch in the app's local access.
- **It is offline at night**, which the manual calls normal: silence after dark is no fault and no missing device.
- **Its map is its own**: total yield at 5228, AC power at 5232, the PV inputs at 5333-5340, the power limitation at 5506 and
  5509, the serial at 5378. The [SG](device-sg-rt.md)'s block (5003-5148) is not in the list.
  S800S owners read the same 5333-5336, 5644 and 5646.
- **Holding registers answer too**: 32214 (AC power, the apparent power by one owner's comparison), 32230 (temperature) and
  32223 (insulation, disputed), on the S800S.
- **In the mesh only one unit may answer.** Units that leave the WLAN for the mesh are still in the cloud but no longer answer
  Modbus; a better signal brought one back.
- **No Sungrow document names its registers**: not its manual, nor the hybrid, SG, iHomeManager or Logger protocols
  ([where they are](../queries/where-are-sungrows-documents.md)).

## How the integration finds one

Where unit 1 refuses 4990 or names no serial there, the search asks for a model text at 2516 that is exactly one of the
four models, then the serial at 5378 (`src/sungrow_modbus/discovery.py`, `async_identify_micro_on`). The entry it makes
is a diagnosis only, which reads the reported ranges raw, holding 32200-32250 included, and masks the serial
(`src/sungrow_modbus/micro_inverter/`). Both registers hold on two units on `PEARL-S_03001.02.04`, and 4990 and 5000 do
not answer there ([one](../sources/s1600s-pvsonnenfreund-anon-067133-summary.md),
[the other](../sources/s1600s-pvsonnenfreund-anon-335471-summary.md)).

What finding one takes beyond that:

- on the owner's side: port 502 switched on, daylight, and each unit on the WLAN itself rather than behind the mesh;
- for Home Assistant to announce one by itself: its MAC prefix, host name and mDNS record, none of them known. The manual
  lists port 5353 for the units finding each other.

Which register holds its power limit is what the interactive diagnosis step `micro_inverter_power_limit` asks
([interactive diagnosis](../concepts/interactive-diagnosis.md)): it watches input 5506 and 5509 while the owner sets a
limit in the app and types it in W, and judges 5509's unit against the typed value
(`src/sungrow_modbus/micro_inverter/interactive_diagnosis.py`). Both registers read 5 and 0 on the two units so far, with
no limit known to be set. The firmware is read once at setup and files the runs (`custom_components/sungrow_modbus/entry_kinds.py`).

Open, and what a diagnosis has to answer: whether it gives a type code, how many connections it takes, and through which registers, if any, its power can be limited. The work is T-225 (S1600S microinverter support).
