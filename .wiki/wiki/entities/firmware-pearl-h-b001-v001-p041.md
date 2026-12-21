---
type: entity
title: PEARL-H_B001.V001.P041
tags: [firmware, pearl-h-b001-v001-p041]
created: '2026-11-29'
---

# PEARL-H_B001.V001.P041

[SH-T](device-sh-t.md) firmware in the B001 numbering, read on an SH10T at [Omar](installation-omar.md), only
through a [WiNet-S](device-winet-s.md)2 (`WINET-SV300.001.03.P033`) behind a Modbus proxy. Version 1 / 2
`PEARL-H_01011.01.45` / `PEARL-H_03011.01.45`; ARM and DSP `*_PEARL-H_V11_V01_A`, as on
[P038](firmware-pearl-h-b001-v001-p038.md). Three readings ([the first](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan-summary.md), [the second](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-summary.md), [the third](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-2-summary.md)).

- **[13074](register-13074.md) stores a written word as handed**: the held 8200 W written back was accepted, where
  ten times it is above the 10000 W maximum. The probe's acceptance, through a dongle; the limit's effect was not
  watched.
- **The battery's live ceiling is enforced** on [33047, 33048](register-33047-and-33048.md) and
  [13052](register-13052.md): 1550 W refused with 0x04 over a 1450 W maximum. On SH-RT P022 and P023 the same step
  is stored.
- The forced charge (1250 W to 13052), the forced-charging days ([33209](register-33209.md)) and EMS modes 0 and 2
  were refused with 0x04, through a dongle that also refused reads intermittently: a busy WiNet-S, or the firmware,
  is not separable here.
- 33149-33150 (battery start power) did not answer, so the start thresholds were not tested.
- Read with nothing of this entry polling, every holding block answered in every round
  ([the second reading](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-summary.md)): the intermittent 0x04 to reads is the busy dongle.

## Diagnoses

- [SH10T, B001.V001.P041, Omar, through a WiNet-S2 behind a Modbus proxy](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan-summary.md)
- [SH10T, B001.V001.P041, Omar, second reading, with three days of readings checks](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-summary.md)
- [SH10T, B001.V001.P041, Omar, third reading, with twelve days of readings checks](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-2-summary.md)
