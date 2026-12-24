---
type: entity
title: Register 30230 (global MPP scan)
tags: [register, holding, mpp-scan, firmware-gated, undocumented]
created: '2026-12-24'
---

# Register 30230 (global MPP scan)

Holding register 30230 starts one global MPP scan when written `0xAA`, and the inverter writes `0x55` back by itself.
**It is not in Sungrow's protocol document**: no hybrid protocol from V1.1.2 to V1.1.17, no SG protocol and no
SH user manual names it; owners found it by what iSolarCloud writes (discussion #261, #819). The YAML package read and
wrote it in 2025 and dropped it as not working; the measurement below says it works.

## Measured

On the maintainer's [SH10RT](device-sh-rt.md) on [P020](firmware-sapphire-h-b001-v000-p020.md), over the cable, with
about 220 W of PV ([the measurement](../sources/mkaiser-global-mpp-scan-2026-12-24-summary.md)):

- It reads **0x55** before any write, and again by the next read after one: a readback of 0xAA is never seen.
- **A write of 0xAA starts a scan**: within 0.4-1.6 s both trackers swept their voltage (MPPT1 358-518 V, MPPT2
  277-518 V, from 414 V and 471 V), total DC power read 0 W twice, and both settled about 1.6 s after the write.
- The capability test's check, run alone, confirmed it: MPPT2 from 481 V to 369 V.

## In the code

- `InverterGlobalMppScan` (`src/sungrow_modbus/hybrid_inverter/registers.py`), polled every 600 s only so that
  `Capability.GLOBAL_MPP_SCAN` can be probed; granted only by a mode code (`GRANTED_ONLY_BY`).
- The button *Start global MPP scan* (`scripts/generate/tables/writes.py`, `BUTTONS`), gated by
  `GLOBAL_MPP_SCAN_CONTROL`: no firmware in `CONFIRMED_ON_FIRMWARE` yet, so a device gets it only where its own
  capability test watched a scan (`capability_test.unlock`).
- The capability test's *global MPP scan* check (`src/sungrow_modbus/capability_test/effects_scan.py`) writes 0xAA with
  at least 100 W of PV and confirms where a tracker's voltage leaves its own range by 30 V and 10 %; through a dongle,
  nothing seen is *could not tell*. Never restored (`NEVER_SNAPSHOTTED`).
