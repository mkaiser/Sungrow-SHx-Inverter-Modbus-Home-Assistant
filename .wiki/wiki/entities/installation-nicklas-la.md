---
type: entity
title: Installation nicklas-la
tags: [installation, nicklas-la]
created: '2026-11-28'
---

# Installation nicklas-la

A three-phase [SG15RT](device-sg-rt.md) string inverter with no battery, read through its
[WiNet-S](device-winet-s.md) from Home Assistant's diagnosis entry on 2026-11-27, at night with
the panels under snow.

- **The SG read block answers through the dongle** as on the SG10RT, and the power limitation
  (holding 5007 / 5008) reads switched on at 110.0 %.
- Every tracker and the meter block read 0 at night. **The owner reports four strings on two
  MPPTs** ([#786, 2026-11-28](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7244214127)),
  which is the 2 `MPPT_COUNTS` gives the SG15RT (`src/sungrow_modbus/string_inverter/registers.py`); a
  daylight reading would still show the third tracker answering 0.
- The owner found only the read-only diagnosis in Home Assistant, not the recording (same comment).

## Diagnoses

- [SG15RT, anon-40465845536, at night](../sources/sg15rt-3p-nicklas-la-anon-40465845536-summary.md)
