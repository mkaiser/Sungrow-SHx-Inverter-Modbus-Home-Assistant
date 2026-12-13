---
type: source
title: sh20t-b000v000p071-3p-anonymous-anon-31392497938-battery-sbh100-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh20t-b000v000p071-3p-anonymous-anon-31392497938-battery-sbh100-winet-lan.json
ingested: '2026-12-13'
created: '2026-12-13'
tags:
  - diagnosis
  - sh20t
  - pearl-h-b000-v000-p071
  - winet
  - sbh100
---

# SH20T, B000.V000.P071, anonymous, an SBH100 through a WiNet-S2 on Ethernet

Read 2026-12-13 at 11:59 UTC by `sungrow_diagnosis.py` (schema 32), read only, no address published, posted
to issue #786 ([comment](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7672286346)).
Source: `device-diagnosis/results/inverter/sh20t-b000v000p071-3p-anonymous-anon-31392497938-battery-sbh100-winet-lan.json`.
The second SH20T after [ra1k_0's](sh20t-b000v000p071-3p-ra1k-0-anon-94125810090-battery-sbh400-winet-wlan-summary.md),
and the first with an [SBH100](../entities/device-sbh-battery.md) behind one.

- **Firmware**: inverter `PEARL-H_B000.V000.P071`, ARM and DSP `PEARL-H_V11_V01_A`, battery `SBHBCU-S_22011.04.11`,
  communication module `WINET-SV300.001.03.P033`.
- **At the time**: daylight, PV 813 W, load 1238 W, export 32 W, battery charging 569 W at 22.8 %, EMS mode 0.
- **Three strings**: MPPT1-3 carry voltage (459.2, 341.9, 327.4 V), MPPT4 reads 0.
- **The pack answers at unit 2**: SoC 26 %, 145.0 V, 17.3 °C, health 100 %; 5639 reads 10.13 kWh. Its cell and
  module blocks refused with 0x02, as on every SBH through a dongle.
- **The dongle refuses what it refuses at ra1k_0's**: 6100, the meter's per-phase registers 5741 and 5744, the battery
  and sub-controller firmware blocks (2629, 2613) and both history blocks (6227, 6596), each with 0x02; the
  block read test matched the integration's layout otherwise. 13018 reads 85.
- **The owner reports** that the WiNet-S2 came with port 502 off and only port 516 (Modbus inside TLS) on, which
  the diagnosis cannot read for an inverter; they turned 502 on (#786). The owner offers a capability test.

## Against the code

Nothing in it contradicts the map: every block answered or refused as it does on ra1k_0's SH20T. The dongle with only
516 on is a gap in the diagnosis and the integration, which read an inverter over plain TCP only; filed as
T-189 (Inverter over TLS 516).
