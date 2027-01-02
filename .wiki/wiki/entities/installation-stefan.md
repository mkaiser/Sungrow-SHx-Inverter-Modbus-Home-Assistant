---
type: entity
title: Installation Stefan
tags: [installation, stefan, master-slave]
created: '2026-12-30'
---

# Installation Stefan

Two [SH6.0RT-V112](device-sh-rt.md) on [01011.51.08](firmware-sapphire-h-01011-51-08.md) as host and client, the
host with an [SBR128](device-sbr-battery.md) and the meter, each read over its own LAN port behind a Modbus proxy.
Posted in #786. The proxy runs on the Home Assistant machine, so the integration reaches both inverters at
127.0.0.1: up to 1.2.0 that stamped every capability test from Home Assistant as a simulator's, and the two extended
runs in #845 (1.1.0) tested nothing (`src/sungrow_modbus/simulated.py` no longer counts a loopback host).

## Diagnoses

- [The host](../sources/sh60rt-v112-3p-stefan-anon-722345-battery-sbr128-meter-direct-lan-summary.md)
- [The client (WR2)](../sources/sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan-summary.md)
- [The host (WR1), an extended run stamped simulated](../sources/sh60rt-v112-3p-wr1-anon-722345-battery-sbr128-meter-direct-lan-summary.md)
- [The client (WR2), second reading, stamped simulated](../sources/sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan-2-summary.md)
