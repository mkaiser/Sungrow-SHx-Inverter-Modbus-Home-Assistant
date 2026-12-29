---
type: entity
title: SUNSTONE-H_B000.V002.P073
tags: [firmware, sunstone-h-b000-v002-p073]
created: '2026-12-14'
---

# SUNSTONE-H_B000.V002.P073

[SH-RS](device-sh-rs.md) firmware, read twice, each time through a WiNet-S2: on WiFi at
[KuzonCode](installation-kuzoncode.md), read only, and on Ethernet at [bigz2012](installation-bigz2012.md), with a capability test. Above the P063 that the EnergyBridge's application note
asks for (#806), and at KuzonCode's the inverter takes its meter from an [EnergyBridge](device-energybridge.md).

- **It answers and refuses as P067 does**: 6100, 5741, 5744, 2629, 2613, 6227 and 6596 refused through the dongle, the
  rest of the layout answering.
- **Meter channel 2 is read** at KuzonCode's (`meter_channel_2_total_active_power`, -4654 W), and 13008 leaves it out of the load; at bigz2012's it is 0.
- **[31211](register-31211.md) cuts the PV here**: 10046 W, 68.5 W, 10027 W ([bigz2012](../sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md)), so the switch is offered
  (`CONFIRMED_ON_FIRMWARE` in `src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **The charge total (13042) misses a wrap, as on P067**: 16,216.0 kWh charged against 22,217.4 discharged ([bigz2012](../sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md)).
- A forced charge landed at 1298 W for 1250 W; a forced discharge gave 174.5 W with PV at the inverter's rating, which
  says nothing about its scale ([the test](../sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md)).

## Diagnoses

- [SH10RS, B000.V002.P073, bigz2012, two SBR224 through a wired WiNet-S2](../sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md)
- [SH10RS, B000.V002.P073, KuzonCode, an SBH300 and an EnergyBridge through a WiNet-S2 on WiFi](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan-summary.md)
