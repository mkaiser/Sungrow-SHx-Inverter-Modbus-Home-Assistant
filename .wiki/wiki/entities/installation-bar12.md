---
type: entity
title: Installation bar12
tags: [installation, bar12]
created: '2026-10-29'
---

# Installation bar12

One [SH10RT-20](device-sh-rt.md) with an [SBR096](device-sbr-battery.md), reached two ways: a
cable in the inverter's own LAN port, and a [WiNet-S](device-winet-s.md) on WiFi (on Ethernet too,
earlier). Read on [P020](firmware-sapphire-h-b001-v000-p020.md) and on
[P023](firmware-sapphire-h-b001-v000-p023.md). [Register 13074](register-13074.md) writes times ten. After dark with the battery empty it waits in
Standby; [register 13017](register-13017.md) and a forced charge each wake it, and
[register 32998](register-32998.md) capped a forced charge over the cable and through the dongle
([forced startup](../sources/bar12-forced-startup-2026-11-07-summary.md),
[the import limit](../sources/bar12-import-limit-2026-11-07-summary.md)).

## Diagnoses

- [SH10RT-20, B001.V000.P020, bar12, a WiNet-S on Ethernet](../sources/sh10rt-20-b001v000p020-3p-bar12-anon-812576-battery-sbr096-winet-lan-summary.md)
- [SH10RT-20, B001.V000.P020, bar12, a WiNet-S on WiFi](../sources/sh10rt-20-b001v000p020-3p-bar12-anon-812576-battery-sbr096-winet-wlan-summary.md)
- [SH10RT-20, B001.V000.P023, bar12, the inverter's own LAN port](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-summary.md)
- [SH10RT-20, B001.V000.P023, bar12, the inverter's own LAN port, second reading](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-2-summary.md)
- [SH10RT-20, B001.V000.P023, bar12, a WiNet-S on WiFi, second reading](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-winet-wlan-2-summary.md)
- [SH10RT-20, B001.V000.P023, bar12, a WiNet-S over TLS 516, third reading](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-winet-wlan-3-summary.md)
- [SH10RT-20, B001.V000.P023, bar12, a WiNet-S on WiFi](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-winet-wlan-summary.md)
- [The WiNet-S's TLS certificate](../sources/bar12-tls-certificate-2026-11-06-summary.md), 2026-11-06, the same as gerd's
- [The heartbeat check on P023](../sources/bar12-ems-heartbeat-2026-12-18-summary.md), 2026-12-18, 13080 ended the charge
- [The inverter over TLS 516 and over 502](../sources/bar12-tls-516-inverter-2026-12-18-summary.md), 2026-12-18, the same answers
- [The poll's blocks through the dongle](../sources/dongle-window-poll-2026-12-19-summary.md), 2026-12-19, the charge window right from 33207
- [The full capability test over TLS 516](../sources/bar12-tls-516-capability-test-2026-12-19-summary.md), 2026-12-19, every check that could run did as told; the restore zeroed a switched-off charge window the dongle had hidden
- [The restore through the dongle](../sources/bar12-restore-through-dongle-2026-12-19-summary.md), 2026-12-19, the test at 35 % battery, every holding word back over the cable
- [Connections at once](../sources/bar12-winet-connections-2026-12-19-summary.md), 2026-12-19, the WiNet-S served three, 502 and 516 together
- [A search that missed the LAN port](../sources/bar12-search-misses-2026-12-19-summary.md), 2026-12-19, and the WiNet-S's Espressif prefix
- [The search of 0.1.77](../sources/bar12-search-0-1-77-2026-12-19-summary.md), 2026-12-19, LAN port and WiNet-S both listed
- [A silent unit with and without a proxy](../sources/silent-unit-proxy-and-dongle-2026-12-20-summary.md), 2026-12-20, read only: neither path loses the question after one
- [Third LAN-port reading, on 1.1.0b1](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-3-summary.md), 2026-12-31, an extended run with the clock: it can be set on P023
- [Single reads against the dump's blocks](../sources/dongle-read-framing-2026-12-31-summary.md), 2026-12-31, nine holding words read 0 alone through the WiNet-S
