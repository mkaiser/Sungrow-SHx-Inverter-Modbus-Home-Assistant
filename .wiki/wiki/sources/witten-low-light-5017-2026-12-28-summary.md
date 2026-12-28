---
type: source
title: witten-low-light-5017-2026-12-28.md
source_path: raw/witten-low-light-5017-2026-12-28.md
ingested: '2026-12-28'
created: '2026-12-28'
tags:
  - fwitten
  - pv
  - firmware
  - register
---

# fwitten's pair at first light: 5017 against the tracker sum

[fwitten](../entities/installation-fwitten.md)'s two SH10RT-V112 on
[P023](../entities/firmware-sapphire-h-b001-v000-p023.md), each read at its own LAN port every 5 s from 08:52 CET
through the morning's ramp, read-only, with the library's own reads. Source: `raw/witten-low-light-5017-2026-12-28.md`.

| Fact | Evidence |
| --- | --- |
| **Below a tracker sum of about 100 W, [5017](../entities/register-5017.md) reads 0 W on every poll** | master: every poll from 08:52 to 09:16 with the sum at 34 to 92 W; slave: every poll to 09:16:45, the sum at 106 to 110 W |
| **From about 100 W to about 200 W it flickers**: one poll carries the real figure, the next 0 W | master: 49 of 117 polls at 0 W with the sum at 100 to 150 W, 3 of 49 at 150 to 200 W, the last at 09:37:11; slave: 64 of 123 at 100 to 150 W, the last at 09:22:05 (bands counted to 09:41) |
| **From 200 W up it never read 0 W** | 130 polls on the master and 194 on the slave at a sum of 200 to 500 W, to 09:41 |
| The smallest figure 5017 gave was 100 W on the master and 134 W on the slave | the recording |
| **Where 5017 answers it agrees with the tracker sum** within the current's 0.1 A step: 13 to 15 W apart on average, 83 W at most | 169 polls on the master, 192 on the slave, to 09:35 |
| The running state was 0x0040 throughout, and no read failed | 830 polls per inverter, to 10:02 |
| **13002 (daily PV) follows 5017's integral and leaves out what 5017 does not report**: it stepped to 0.1 kWh with 5017's integral at 0.104 kWh (master) and 0.100 kWh (slave), and to 0.2 kWh at 0.209 and 0.199 kWh, where the integral with the tracker sum in place of each 0 W stood at 0.129 and then 0.233 and 0.228 kWh | two steps of the counter on each inverter |
