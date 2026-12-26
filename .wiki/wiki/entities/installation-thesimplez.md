---
type: entity
title: Installation TheSimpleZ
tags: [installation, thesimplez]
created: '2026-12-25'
---

# Installation TheSimpleZ

An [SH10RT-V112](device-sh-rt.md) on [`SAPPHIRE-H_01011.71.21`](firmware-sapphire-h-01011-71-21.md) with a four-module
[SBR128](device-sbr-battery.md), read over the inverter's own LAN port through a Modbus proxy that Home Assistant and evcc
share. Reported by [TheSimpleZ](https://github.com/TheSimpleZ).

- The four firmware and channel-2 blocks (13200, 13250, 13265, 13280) never answer; everything else does.
- Feed-in limitation is on at 10000 W, bounds 0-10000 W; backup mode on.

## Diagnoses

- [SH10RT-V112 on 01011.71.21, TheSimpleZ, the inverter's own LAN port through a proxy](../sources/sh10rt-v112-3p-thesimplez-anon-55803554530-battery-sbr128-meter-direct-lan-summary.md)
