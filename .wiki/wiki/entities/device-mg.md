---
type: entity
title: MG hybrid inverters
tags: [inverter, mg, mg-rl, barite-h, single-phase]
created: '2026-12-31'
---

# MG hybrid inverters

Sungrow's MG*RL single-phase hybrids, `Family.MG` in `src/sungrow_modbus/hybrid_inverter/capabilities.py`, read
through the hybrid map. Two machines in the corpus, one cluster. The master is an anonymous **MG6RL** (`0x0D28`) on
[`BARITE-H_B001.V001.P021`](firmware-barite-h-b001-v001-p021.md) through a [WiNet-S2](device-winet-s.md), with a
48 V pack of unknown cells and no BMS communication, read twice read only and twice with an extended run
([read only](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-summary.md),
[first run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2-summary.md),
[second run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3-summary.md),
[as master](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4-summary.md)). [The slave](../sources/mg6rl-1p-anonymous-anon-618028-battery-none-winet-lan-summary.md) is an MG6RL on the same firmware without a battery,
with a WiNet-S2 of its own, so each answers at unit 1 of its own address.

**It has no LAN port of its own and no RS485 for a third party**: COM1 takes a WiNet-S2, and Modbus TCP goes
through the module's Ethernet or WLAN ([the manual](../sources/mg5-12rl-user-manual-ver13-summary.md)). So every
MG is read through its dongle, with everything the [WiNet-S page](device-winet-s.md) lists, and none can be compared
over a cable.

On these machines:

- **It answers as an [SH-RS](device-sh-rs.md) does through a dongle**: its DSP string is
  `MDSP_SUNSTONE-H_V11_V01_A`, 36 of 40 blocks answer, and 2613, 2629, 6227 and 6596 refuse.
- **Watched**: the global MPP scan ([30230](register-30230.md)), the export limit, EMS modes 2 to 4, backup mode,
  load control and the weekend discharge switch; [13074](register-13074.md) stores a written word as handed.
- **A battery without BMS communication reads 0 for its BMS currents and the BDC rating**, so the forced charge
  power cannot be resolved until the owner enters a battery power in the options.
- **Not yet measured**: forced charge (537 W from PV stayed 537 W), forced discharge (moved, still settling),
  the charge ceiling (stopped, back after about a minute; the check waits for it now), the import limit, the EMS heartbeat and the
  forced-charging schedule (33208 two answers through the dongle).
- **Fault words stayed 0 in two kinds of fault** the owner saw, a grid overvoltage on the master and a grounding cable fault on
  [the slave](../sources/mg6rl-1p-anonymous-anon-618028-battery-none-winet-lan-summary.md), while 13000 read Fault (0x5500), which `Fault reported` follows too; T-028
  (Fault words in fault).
- **Nine holding registers read 0 alone and a value in a block through both WiNet-S2**, 33208 among them, and two more on
  the slave's ([master](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4-summary.md), [slave](../sources/mg6rl-1p-anonymous-anon-618028-battery-none-winet-lan-summary.md)).
- **33214 follows the app's battery schedule**, period by period for some of its periods, while 33208 reads off and the window
  00:00-24:00 ([the owner's record](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4-summary.md)). So on an MG the forced-charging target is not the owner's own setting, and
  where the app keeps its six periods is unknown.
- **Tracker 2 reads about 189 V and 0.1 A with nothing connected.** Its 6 A in the extended runs was a string.

**Master and slave sharing one battery**, by the owner (#786, 2027-01-02, `.wiki/raw/github-786-839-844-2027-01-02.md`;
not in a diagnosis yet):

- A forced charge or discharge written to the master alone moves the battery through the slave; the master's battery
  power stays at 0 W, so a check that watches the master alone sees nothing. The slave's EMS mode read forced within
  about 10 s, nine times of nine. A run on a cluster member therefore records the other members' battery power beside
  each bracketed check (an effect row's `members`, `device-diagnosis/reference.md`), judging nothing by it, so the
  next run in that setup can show it: T-389 (Shared battery in cluster).
- Only the slave ever charged the battery; the master's *Battery max discharging power* still limits a forced
  discharge.
- Supply stopped at about 0.3 C of the capacity set in iSolarCloud, whatever was commanded: about 480 W at 30 Ah, 930 W
  at 60 Ah.
- iSolarCloud's *Battery parallel connection for multi-inverter system* on the master stopped all charging; a weekday
  ticked in the app's battery schedule stopped the battery completely.
- *Fault reported* followed 13000 on both, 9 faults on the master and 15 on the slave since 1.2.0b1.
- With master/slave mode off the slave still followed a 900 W discharge of the master with 919 W of its own, until its
  *Battery max discharging power* was set to 10 W ([the fifth reading](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-5-summary.md)).

**The battery controls work on the master alone** (master/slave mode off, 2027-01-02, [the fifth reading](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-5-summary.md)): forced
charge and discharge (600 W commanded, 559 W and 605 W measured), the charge ceiling and the
[EMS heartbeat](register-13080.md), which is in `EMS_HEARTBEAT_CONTROL` by version 1. **A schedule that is off refuses
its hours**: 33209 (forced-charging days, 33208 = 85) refuses its own word, and 33180 (weekend discharge start,
33179 = 85) refused a write and its restore, leaving outcome 5 though the value held, while the weekday hours took
theirs: T-392 (Disabled schedule refuses hours).

What the owner asks for in #840 (the six charge and discharge periods, battery type, capacity, currents and
voltages, the overvoltage recovery threshold) waits for Sungrow's document for the MG family: T-358 (MG6RL
schedule map).

## Sources

- [The MG5/6/8/10/12RL user manual, Ver13](../sources/mg5-12rl-user-manual-ver13-summary.md)
- [MG6RL, anonymous, read only through a WiNet-S2](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-summary.md)
- [MG6RL, the first extended run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2-summary.md)
- [MG6RL, the second extended run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3-summary.md)
- [MG6RL, as cluster master, single reads against the blocks](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4-summary.md)
- [MG6RL, the slave, no battery](../sources/mg6rl-1p-anonymous-anon-618028-battery-none-winet-lan-summary.md)
- [MG6RL, forced charge and discharge, and a schedule that refuses its hours](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-5-summary.md)
