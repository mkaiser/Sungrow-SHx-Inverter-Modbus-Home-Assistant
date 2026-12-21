---
type: entity
title: PEARL-H_B001.V001.P038
tags: [firmware, pearl-h-b001-v001-p038]
created: '2026-11-09'
---

# PEARL-H_B001.V001.P038

[SH-T](device-sh-t.md) firmware in the B001 numbering, read on an SH10T at
[BiergitKraft](installation-biergitkraft.md), only through a [WiNet-S](device-winet-s.md)2
(`WINET-SV300.001.03.P031`). Version 1 / 2 `PEARL-H_01011.01.42` / `PEARL-H_03011.01.42`; ARM
and DSP `*_PEARL-H_V11_V01_A`. Two readings ([first](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-summary.md), [second](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-2-summary.md)).

- [Register 31211](register-31211.md) answers 0x55, as on P067 and P071, and **the PV cut acts**:
  1344 W, 1 W, 1338 W through the dongle.
- **Confirmed** (`CONFIRMED_ON_FIRMWARE`) by the second reading's capability test, each by the
  behavioural leg through a WiNet-S2: the PV cut, forced startup (out of Standby 52 s after 0xAA,
  back 12 s after 0x55), the [site import limit](register-32998.md) (a 1190 W cap took import from
  1787 W to 1021 W) and the discharge windows (549.5 W, 0 W, 628 W). The forced charge did as told
  too (1250 W for 1250 W).
- **The forced discharge did not act** through the dongle: the battery kept charging 2299 W
  under a 1250 W command ([open](../queries/does-p038-ignore-a-forced-discharge.md)).
- [Register 33209](register-33209.md) refused a write of 1 with 0x04 in all 27 attempts, as on
  every SH-T firmware tried; the forced-charging window stays read-only.
- **33149-33150 (battery start power) answered** in every round of the block read test, through
  the dongle, but with `0xFFFF`, as on every SH-T, one without a dongle included: they are not there
  ([P071](firmware-pearl-h-b000-v000-p071.md), [the reading](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-summary.md)).
- [Register 13074](register-13074.md)'s write scale: **unmeasured**. The house holds 0 W, where the
  probe has no word to ask with; leg B's "wrong slope" is the run's own division by ten. The B001
  in the name is not evidence of the SH-RT's B001 behaviour; the T's numbering is its own.
- 13018 (PV power limitation) answers, 0x55.

## Diagnoses

- [SH10T, B001.V001.P038, BiergitKraft, a WiNet-S2 on Ethernet, SBH100](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-summary.md)
- [SH10T, B001.V001.P038, BiergitKraft, second reading, 40 capability test runs](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-2-summary.md)
