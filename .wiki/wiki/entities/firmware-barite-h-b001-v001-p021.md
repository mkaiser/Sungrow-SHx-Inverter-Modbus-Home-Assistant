---
type: entity
title: BARITE-H_B001.V001.P021
created: '2026-12-31'
tags:
  - firmware
  - barite-h-b001-v001-p021
---

# BARITE-H_B001.V001.P021

[MG](device-mg.md) firmware, version 1 `BARITE-H_01011.01.21`, version 2 `BARITE-H_03011.01.21`, read on two
MG6RL, anonymous, a cluster's master and slave, each through a [WiNet-S2](device-winet-s.md)
([read only](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-summary.md),
[first run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2-summary.md),
[second run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3-summary.md),
[as master](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4-summary.md), [three runs on 1.2.0b3](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-5-summary.md), [the slave](../sources/mg6rl-1p-anonymous-anon-618028-battery-none-winet-lan-summary.md)).

- **The global MPP scan works** ([30230](register-30230.md)): tracker 2 from 297 V to 137 V after 0xAA. In
  `CONFIRMED_ON_FIRMWARE[GLOBAL_MPP_SCAN_CONTROL]` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`) **by version 1**:
  the integration's own read of 13250 is empty through both dongles (`inverter_firmware_version` None in all five
  readings), so the B001 string is the diagnosis's alone and would never match at runtime.
- **The [EMS heartbeat](register-13080.md) works**: the charge ended 42 to 44 s after 40 s was written, in
  `EMS_HEARTBEAT_CONTROL` by version 1; forced charge, forced discharge and the charge ceiling did as told ([the fifth
  reading](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-5-summary.md)).
- **33209 and 33180 refuse writes while their schedules are off** (33208 and 33179 = 85): T-392 (Disabled schedule
  refuses hours).
- **The export limit holds**: 1250 W held export from 2703 W to 1250 W, 2330 W after.
- **[13074](register-13074.md) stores a written word as handed**: the held 6000 W written back was accepted.
- **EMS modes 2, 3 and 4 are taken**; backup mode (13075), load control (13011, 13002) and the weekend discharge
  switch (33179) take their own word.
- **Through the dongle**: 2613, 2629, 6227 and 6596 refuse, 6100 refuses, and 33208 reads 0 alone and 85 in a block, with eight more on both dongles ([the comparison](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4-summary.md)).
