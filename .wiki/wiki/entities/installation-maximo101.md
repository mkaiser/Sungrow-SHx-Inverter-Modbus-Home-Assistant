---
type: entity
title: Installation Maximo101
tags: [installation, maximo101]
created: '2026-11-18'
---

# Installation Maximo101

**The inverter was replaced by December 2026**: an [SH20T](device-sh-t.md) on
[P073](firmware-pearl-h-b000-v000-p073.md) with two SBR224 through a WiNet-S, under the
[iHomeManager](device-ihomemanager.md), which manages the AC22E-01 (the owner, #786, 2026-12-21). Read on 0.1.87, the same
evening, as four downloads: the SH20T and its battery
([first](../sources/sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan-summary.md),
[second](../sources/sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan-2-summary.md)), stand-in
`anon-50230006211`, the machine of the two anonymous P073 readings of that morning; the
[iHomeManager](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-maximo101-port503-summary.md) on P023; and the
[AC22E-01](../sources/ac22e01-maximo101-anon-93060401442-wallbox-tls-summary.md), read in full this time.

- **The iHomeManager drives the battery** while the owner had "Sungrow EMS" disabled for the reading: EMS mode 3, a forced
  discharge of ~1 kW, and a freshly written [13080](register-13080.md).
- **The owner reports the iHomeManager takes one Modbus connection at a time**; not measured (T-244 (iHomeManager connections per port)).
- **The AC22E-01's empty download of 0.1.75 is explained**: the owner's own integration polled the wallbox beside this one then.

What follows was read on the SH10RS before it.

An [SH10RS](device-sh-rs.md) on [P067](firmware-sunstone-h-b000-v002-p067.md) with **two
[SBR192](device-sbr-battery.md)** (38.6 kWh reported), an
[iHomeManager](device-ihomemanager.md) and an **AC22E-01**
[wallbox](device-wallbox.md) at its own address, read through a
[WiNet-S](device-winet-s.md) from Home Assistant. The owner describes it as an Australian
installation, and [register 13074](register-13074.md) holds **5000 W against a 10000 W maximum**,
half the inverter's rating -- though feed-in limitation is off (13087 holds 0x55), so nothing
enforces it. [Register 32998](register-32998.md) holds 13.00 kW, as on every SH-RS read.

Two readings, two days apart, read only, with no capability test
([the first](../sources/sh10rs-b000v002p067-1p-maximo101-anon-09651441112-battery-sungrow-direct-lan-summary.md),
[the second](../sources/sh10rs-b000v002p067-1p-maximo101-anon-09651441112-battery-sungrow-direct-lan-2-summary.md)).
Stand-in `anon-09651441112`.

- **Version 1 is `SUNSTONE-H_01011.02.69` and version 2 `SUNSTONE-H_03021.01.16`** under an
  unchanged `SUNSTONE-H_B000.V002.P067`, where the first P067 read had `.02.67` and `.01.15`
  twelve days earlier. [bigz2012](installation-bigz2012.md)'s SH10RS, read the same day on the
  other side of the world, has the same newer pair.
- **The owner's route and the measurement disagree.** They answer "the inverter's own LAN port,
  through a Modbus proxy", and 6100 is refused with a WiNet-S2 firmware string reading: the proxy
  stands in front of the dongle, not the inverter's own port.
- **Four MPPTs answer and three carry power.** `mppt4` reads 39.5 V to 53.6 V and **0.0 A** in
  all five downloads of this machine, at 3,825 W of PV and at 10,458 W alike, and the other three
  account for `total_dc_power` to within 1 %. 13250 answers as well; both go against what the
  family table expects of an RS, and the probe keeps them.
- **`total_battery_charge`'s high word reads `0xFFFF`**, the specification's *unavailable*, while
  its low word counts properly: 429,494,257.3 kWh, then 429,494,295.3 kWh two days later, which is
  the low word rising by the **38.0 kWh** the battery took. Restoring the wraps that word has lost
  puts the real total at about **17,226.5 kWh**, just above this house's own
  `total_battery_discharge`. The same register is wrong on both other
  [P067](firmware-sunstone-h-b000-v002-p067.md) machines.
- **The pack answers at unit 2**, as through every dongle, and its cells and modules are refused
  with `IllegalDataAddressError`.
- **The inverter's EV charger block reads 161 (*PV surplus*) at 16.0 A**, charging off and
  energy purchase on -- the same words three houses with no wallbox read, so it does not say
  whether the AC22E-01 here is driven by the inverter, by the
  [iHomeManager](device-ihomemanager.md) beside it, or by nobody
  ([the wallbox](device-wallbox.md)).
## Diagnoses

- [SH10RS, B000.V002.P067, Maximo101, through a WiNet-S2, read only](../sources/sh10rs-b000v002p067-1p-maximo101-anon-09651441112-battery-sungrow-direct-lan-summary.md)
- [SH10RS, B000.V002.P067, Maximo101, through a WiNet-S2, second reading](../sources/sh10rs-b000v002p067-1p-maximo101-anon-09651441112-battery-sungrow-direct-lan-2-summary.md)
- [The AC22E-01's empty download](../sources/maximo101-ac22e01-empty-download-2026-12-21-summary.md)
- [SH20T, B000.V000.P073, Maximo101, through a WiNet-S](../sources/sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan-summary.md)
- [SH20T, B000.V000.P073, Maximo101, 6 seconds later](../sources/sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan-2-summary.md)
- [iHomeManager, SV930.001.00.P023, Maximo101, port 503](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-maximo101-port503-summary.md)
- [AC22E-01, Maximo101, over TLS on port 516](../sources/ac22e01-maximo101-anon-93060401442-wallbox-tls-summary.md)
