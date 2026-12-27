---
type: entity
title: Installation JP
tags: [installation, jp]
created: '2026-12-27'
---

# Installation JP

An [SH10RT-V112](device-sh-rt.md) on [`SAPPHIRE-H_01011.51.04`](firmware-sapphire-h-01011-51-04.md) with a four-module
[SBR128](device-sbr-battery.md), read through a Modbus proxy that Home Assistant and evcc share. The owner answered
`winet_lan`; the reading behaves as the inverter's own LAN port does (6100 and 5741 answer, nothing is refused). Posted in
#786 by [jpwenzel](https://github.com/jpwenzel).

- The four firmware and channel-2 blocks (13200, 13250, 13265, 13280) never answer; everything else does.
- **The first capability test on a `51.0x` firmware**: the EMS heartbeat, the site import limit, the forced-charging
  window and the discharge windows all did as told, after dark.
- Feed-in limitation is off at 10000 W, bounds 0-10000 W; backup mode off.
- Still to measure here: the export cap on PV and the global MPP scan, which need daylight.

## Diagnoses

- [SH10RT-V112 on 01011.51.04, JP, behind a Modbus proxy](../sources/sh10rt-v112-3p-jp-anon-03502042584-battery-sbr128-meter-winet-lan-summary.md)
