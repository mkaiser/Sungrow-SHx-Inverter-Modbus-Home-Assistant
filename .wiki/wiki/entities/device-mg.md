---
type: entity
title: MG hybrid inverters
tags: [inverter, mg, mg-rl, barite-h, single-phase]
created: '2026-12-31'
---

# MG hybrid inverters

Sungrow's MG*RL single-phase hybrids, `Family.MG` in `src/sungrow_modbus/hybrid_inverter/capabilities.py`, read
through the hybrid map. One machine in the corpus: an anonymous **MG6RL** (`0x0D28`) on
[`BARITE-H_B001.V001.P021`](firmware-barite-h-b001-v001-p021.md) through a [WiNet-S2](device-winet-s.md), with a
48 V pack of unknown cells and no BMS communication, read once read only and twice with an extended run
([read only](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-summary.md),
[first run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2-summary.md),
[second run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3-summary.md)).

**It has no LAN port of its own and no RS485 for a third party**: COM1 takes a WiNet-S2, and Modbus TCP goes
through the module's Ethernet or WLAN ([the manual](../sources/mg5-12rl-user-manual-ver13-summary.md)). So every
MG is read through its dongle, with everything the [WiNet-S page](device-winet-s.md) lists, and none can be compared
over a cable.

On that one machine:

- **It answers as an [SH-RS](device-sh-rs.md) does through a dongle**: its DSP string is
  `MDSP_SUNSTONE-H_V11_V01_A`, 36 of 40 blocks answer, and 2613, 2629, 6227 and 6596 refuse.
- **Watched**: the global MPP scan ([30230](register-30230.md)), the export limit, EMS modes 2 to 4, backup mode,
  load control and the weekend discharge switch; [13074](register-13074.md) stores a written word as handed.
- **A battery without BMS communication reads 0 for its BMS currents and the BDC rating**, so the forced charge
  power cannot be resolved until the owner enters a battery power in the options.
- **Not yet measured**: forced charge (537 W from PV stayed 537 W), forced discharge (moved, still settling),
  the charge ceiling (stopped, back after about a minute; the check waits for it now), the import limit, the EMS heartbeat and the
  forced-charging schedule (33208 two answers through the dongle).
- **Fault words stayed 0 during a grid overvoltage** the owner saw, while 13000 read Fault (0x5500), which `Fault reported` follows too; T-028
  (Fault words in fault).
- **Tracker 2 reads about 189 V and 0.1 A with nothing connected.**

What the owner asks for in #840 (the six charge and discharge periods, battery type, capacity, currents and
voltages, the overvoltage recovery threshold) waits for Sungrow's document for the MG family: T-358 (MG6RL
schedule map).

## Sources

- [The MG5/6/8/10/12RL user manual, Ver13](../sources/mg5-12rl-user-manual-ver13-summary.md)
- [MG6RL, anonymous, read only through a WiNet-S2](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-summary.md)
- [MG6RL, the first extended run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2-summary.md)
- [MG6RL, the second extended run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3-summary.md)
