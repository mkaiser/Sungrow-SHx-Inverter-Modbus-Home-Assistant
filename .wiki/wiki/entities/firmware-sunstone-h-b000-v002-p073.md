---
type: entity
title: SUNSTONE-H_B000.V002.P073
tags: [firmware, sunstone-h-b000-v002-p073]
created: '2026-12-14'
---

# SUNSTONE-H_B000.V002.P073

[SH-RS](device-sh-rs.md) firmware, read once, through a [WiNet-S](device-winet-s.md) on WiFi at
[KuzonCode](installation-kuzoncode.md), read only. Above the P063 that the EnergyBridge's application note
asks for (#806), and there the inverter takes its meter from an [EnergyBridge](device-energybridge.md).

- **It answers and refuses as P067 does**: 6100, 5741, 5744, 2629, 2613, 6227 and 6596 refused through the dongle, the
  rest of the layout answering.
- **Meter channel 2 is read** (`meter_channel_2_total_active_power`, -4654 W), and 13008 leaves it out of the load.
- **[31211](register-31211.md) answers 0x55**, but no cut has been watched on P073, so its control stays off here
  (`CONFIRMED_ON_FIRMWARE` in `src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- Nothing has been written to it: its controls are what the family's table grants.

## Diagnoses

- [SH10RS, B000.V002.P073, KuzonCode, an SBH300 and an EnergyBridge through a WiNet-S2 on WiFi](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan-summary.md)
