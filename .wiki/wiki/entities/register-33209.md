---
type: entity
title: Register 33209 (forced-charging days)
tags: [register, holding, write, forced-charging, capability-test, restore]
created: '2026-11-29'
---

# Register 33209 (forced-charging days)

Holding register 33209 (protocol 33208), beside 33208, the forced-charging schedule's enable: the integration's
`forced_charging_days_raw` (`src/sungrow_modbus/hybrid_inverter/registers.py`, `InverterForcedCharging`). The
capability test writes it to open a forced-charging window and writes it back afterwards.

## It refuses writes on three firmwares, and a refused restore is an outcome 5

| Firmware | What happened | Measured at |
| --- | --- | --- |
| SH-RS [P066](firmware-sunstone-h-b000-v001-p066.md) | refused with 0x04 through the WiNet-S **and over RS485**; the RS485 run found it holding its original value | [icefest](installation-icefest.md) |
| SH-T [P071](firmware-pearl-h-b000-v000-p071.md) | the check's write and the restore's five refused with 0x04 through a WiNet-S: outcome 5 | [ra1k-0](installation-ra1k-0.md) ([the reading](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-94125810090-battery-sbh400-winet-wlan-3-summary.md)) |
| SH-T [P041](firmware-pearl-h-b001-v001-p041.md) | writing 1 refused in the test, and writing the original 1 back refused five times at the restore of 2026-11-29 12:24: outcome 5 | [Omar](installation-omar.md), through a WiNet-S2 ([the diagnosis](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan-summary.md)) |

Where it could be read afterwards, on a direct link, the refused write had changed nothing. Through a dongle it
cannot be read back, so the restore reports the house possibly changed. At Omar's the block also answered reads
intermittently, mixing answers with 0x04, and the document was read two minutes before the run, so it does not say
what 33209 holds now.
