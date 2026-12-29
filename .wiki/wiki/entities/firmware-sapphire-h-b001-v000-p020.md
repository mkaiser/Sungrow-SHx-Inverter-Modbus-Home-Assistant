---
type: entity
title: SAPPHIRE-H_B001.V000.P020
tags: [firmware, sapphire-h-b001-v000-p020]
created: '2026-10-29'
---

# SAPPHIRE-H_B001.V000.P020

SH-RT firmware in the B001 numbering ([SH-RT](device-sh-rt.md)). Version strings `SAPPHIRE-H_01011.95.12`.

- [Register 13074](register-13074.md) writes **times ten**.
- [Register 31211](register-31211.md) answers the sentinel 0xFFFF: no PV cut. Four houses now,
  on SH10RT, SH10RT-20 and SH10RT-V112.
- The discharge windows obey: moved away from now, a 722.5 W discharge stopped and came back
  ([mkaiser](../sources/mkaiser-discharge-window-2026-11-04-summary.md)).
- The forced-charging window obeys: opened around now, charging went from -633 W to 4499 W and
  back ([mkaiser](../sources/sh10rt-b001v000p020-3p-anonymous-anon-373233-battery-unknown-meter-summary.md)).
- **The charge ceiling acts**: `battery_max_soc` put to 86.8 % under an 88.8 % battery stopped a
  ~2740 W charge at 0 W, and it came back, twice at mkaiser
  ([fourth reading](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-3-summary.md), [fifth](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-4-summary.md)).
- A night of auto repeat at mkaiser established the forced charge, the forced-charging window
  (seven times) and the site import limit (seven times) again; a Modbus restart took 367 s after
  dark and 186 s in daylight ([fourth reading](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-3-summary.md)).
- **Every check the capability test and the readings have is established here**, 56 of 56, 0 failed, at
  mkaiser over 26 runs ([seventh reading](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-6-summary.md)). New on P020: **13059 refuses 51 %**
  with 0x04, above its 50 % maximum; **the export limit holds**, 6674 W to 1247.5 W for 1250 W, with 13088 at
  12.5 %; the forced discharge acts, -3686 W to 1017 W for 1250 W; the charge ceiling at 53 %.
- **The forced discharge and the charge ceiling still act** (2026-11-26, after both read "nothing measurable
  happened" on 2026-11-25): 1252 W for 1250 W at 71 %, and 69 % under 71 % stopped a 4499 W charge. The
  discharge miss was the pack's own floor at 8.8 %; the ceiling miss, 53.5 % under 55.5 %, is unexplained
  ([the recheck](../sources/mkaiser-t096-recheck-2026-11-26-summary.md)).
- **Five battery-power upper bounds are not enforced**: a short auto-repeat collection stored
  7204 W above the 7104 W maximum (33047/33048/13052) and 1010 W above 1000 W (33149/33150), each
  read back ([sixth reading](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-5-summary.md)).
  The same holds on [P023](firmware-sapphire-h-b001-v000-p023.md)
  ([peter-sm](installation-peter-sm.md)).
- **The eight daily counters reset in one poll**, at the inverter's own midnight and to zero, with
  none left standing: `pv_generation` 4.9, `imported_energy` 12, `exported_energy` 0.2,
  `battery_charge` 1.8, `battery_discharge` 1.6, `exported_energy_from_pv` 0.2,
  `battery_charge_from_pv` 1.5 and `direct_energy_consumption` 3.2, each to 0 at mkaiser
  ([eight in one poll](../sources/mkaiser-midnight-reset-answered-2026-11-20-summary.md)).
- **The plausibility checks match**: power balance (median 0.828), tracker V×I (0.934), the meter's
  phases (0.999) and the meter against export (1.000), over 67 observations at mkaiser
  ([sixth reading](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-5-summary.md)).
- The history block (inputs 6101-6826) answers whole over the cable, on the SH10RT-V112 and on
  [robbensonmio](installation-robbensonmio.md)'s SH10RT.
- **[Register 32998](register-32998.md), the site import limit, holds during a forced charge**: set to
  2.00 kW under a 4500 W forced charge, import held at 1978 W by cutting the charge; [the run](../sources/mkaiser-import-limit-2026-11-07-summary.md). With PV it caps
  grid import alone, 1 (0.01 kW) charges from PV only, and 0 and 5001 are refused; [the PV run](../sources/mkaiser-import-limit-pv-2026-11-07-summary.md).
  The capability test's `--import-limit` check confirmed it; [the engine run](../sources/mkaiser-import-limit-engine-2026-11-07-summary.md).
  It does not hold against house load with the battery idle: import ran at the whole ~2.2 kW
  load against a 2.00 kW cap; [the load run](../sources/mkaiser-import-limit-load-2026-11-07-summary.md).
  With PV above the load it disturbs neither a charge from PV nor export;
  [the export run](../sources/mkaiser-import-limit-export-2026-11-08-summary.md).
  With the battery's discharge limit below the load, a 0.05 kW cap neither made it discharge past
  the limit nor cut the load; [the discharge run](../sources/mkaiser-import-limit-discharge-2026-11-08-summary.md).
  So it is a control here: the number *Grid import limit*.
- **A one-off charge ends by itself under the External EMS heartbeat ([register 13080](register-13080.md))**:
  External EMS with a charge command at 1000 W and a heartbeat of 900 s charged at 1000 W, and at 0 the inverter
  went back to self-consumption and cleared the command and its power; [the run](../sources/mkaiser-ems-charge-2026-12-14-summary.md).
  iSolarCloud's rapid charge is the same in VPP (13050 = 4), its heartbeat topped up by the cloud every five minutes;
  [the rapid charge](../sources/mkaiser-rapid-charge-2026-12-14-summary.md).
- **[Register 13017](register-13017.md), forced startup under low SoC, is a switch here too**: 0xAA
  woke the inverter from low-SoC Standby (Running after 3 min 35 s), 0x55 sent it back, 0x01 and 0
  are refused; [the run](../sources/mkaiser-forced-startup-2026-11-08-summary.md). So the switch
  *Low-SoC standby* exists here.
- **[The clock (5000-5005)](register-5000-to-5005.md) can be set**: 60 s ahead in one write, it ran on from there and went back
  by its offset; [the run](../sources/mkaiser-inverter-clock-2026-12-29-summary.md). So the button *Set clock to Home Assistant time* exists here.
- **A minimum SoC (13059) raised above the battery's SoC** made the inverter report 0x8000 (Stop)
  while charging the battery from the grid at its charge limit; [the run](../sources/mkaiser-forced-startup-2026-11-08-summary.md).

## Diagnoses

- [SH10RT, B001.V000.P020, mkaiser, seventh reading: every check established](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-6-summary.md)
- [SH10RT-20, B001.V000.P020, bar12, a WiNet-S on Ethernet](../sources/sh10rt-20-b001v000p020-3p-bar12-anon-812576-battery-sbr096-winet-lan-summary.md)
- [SH10RT-20, B001.V000.P020, bar12, a WiNet-S on WiFi](../sources/sh10rt-20-b001v000p020-3p-bar12-anon-812576-battery-sbr096-winet-wlan-summary.md)
- [SH10RT, B001.V000.P020, mkaiser, the inverter's own LAN port](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-summary.md)
- [SH10RT, B001.V000.P020, mkaiser, the inverter's own LAN port, fourth reading: a night of auto repeat](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-3-summary.md)
- [SH10RT, B001.V000.P020, mkaiser, the inverter's own LAN port, sixth reading: auto repeat with plausibility](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-5-summary.md)
- [SH10RT, B001.V000.P020, mkaiser, the inverter's own LAN port, fifth reading](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-4-summary.md)
- [SH10RT, B001.V000.P020, mkaiser, the inverter's own LAN port, second reading](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-2-summary.md)
- [SH10RT, B001.V000.P020, mkaiser, the inverter's own LAN port, third reading](../sources/sh10rt-b001v000p020-3p-anonymous-anon-373233-battery-unknown-meter-summary.md)
- [SH10RT, B001.V000.P020, robbensonmio, the inverter's own LAN port, SBR256](../sources/sh10rt-b001v000p020-3p-robbensonmio-anon-210041-battery-sbr256-direct-lan-summary.md)
- [SH10RT-V112, B001.V000.P020, anonymous, through a Modbus proxy to the inverter's own LAN port](../sources/sh10rt-v112-b001v000p020-3p-anonymous-anon-334725-battery-thirdparty-meter-direct-lan-summary.md)
- [SH10RT-V112, B001.V000.P020, anonymous, the inverter's own LAN port, second reading](../sources/sh10rt-v112-b001v000p020-3p-anonymous-anon-334725-battery-thirdparty-meter-direct-lan-2-summary.md)
