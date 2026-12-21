---
type: entity
title: Sungrow SBS battery
tags: [battery, sbs, sbs050]
created: '2026-12-21'
---

# Sungrow SBS battery

A Sungrow pack beside the [SBR](device-sbr-battery.md) and [SBH](device-sbh-battery.md). One house:
three SBS050 on [adelin](installation-adelin.md)'s SH6.0RS, through a WiNet-S ([the diagnosis](../sources/sh60rs-b000v001p070-1p-adelin-anon-52487650120-battery-sungrow-winet-lan-summary.md)).

- The battery firmware string reads `SBSBCU-S_22011.05.03`; the dongle's mDNS record names `SBS050-V11`.
- 5639 reads 15.36 kWh for the three, 5.12 kWh each. 105.3 V, and the BMS allows 50 A each way.
- **Each pack is a unit of its own**, 2, 3 and 4 by the mDNS record. The integration reads unit 2, which answers its
  summary only: 31.0 % and 1245.1 kWh charged where the inverter reads 21.3 % and 2813.4 kWh for all three.
- The library's battery table has no SBS, so the power limit is the BMS's current times the voltage.
