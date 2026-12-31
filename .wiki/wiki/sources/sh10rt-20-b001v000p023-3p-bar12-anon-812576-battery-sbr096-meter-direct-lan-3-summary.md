---
type: source
title: sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-3.json
source_path: ../device-diagnosis/results/inverter/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-3.json
ingested: '2026-12-31'
created: '2026-12-31'
tags:
  - diagnosis
  - sh10rt-20
  - sapphire-h-b001-v000-p023
  - bar12
  - direct_lan
  - capability-test
---

# SH10RT-20, B001.V000.P023, bar12, the inverter's own LAN port, third reading

The `data.diagnosis` section of a diagnostics download from bar12's Home Assistant on
2026-12-31, committed unchanged under its `label_for` name: an extended *Diagnosis: start* on
1.1.0b1, every *Allowed tests* switch on, the clock's included, on the inverter's LAN port
(192.168.22.33:502). Schema 35. The update to 1.1 had discarded the kept results, so this is one
run. Source: `device-diagnosis/results/inverter/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-3.json`;
the session's notes are `raw/hardware-session-2026-12-31.md`.

| | |
| --- | --- |
| Installation | [bar12](../entities/installation-bar12.md) |
| Firmware | [P023](../entities/firmware-sapphire-h-b001-v000-p023.md), versions 1 and 2 `SAPPHIRE-H_01011.95.14` and `SAPPHIRE-H_03011.95.14` |
| Transport | direct LAN |

| Claim | Evidence | Status |
| --- | --- | --- |
| **The clock can be set on P023** | the clock moved 59 s of 60 s and ran on for 12 s from there | did as it was told; P023 added to `CONFIRMED_ON_FIRMWARE[CLOCK_CONTROL]` |
| Forced charge at 1250 W, global MPP scan, forced-charging window, site import limit, EMS heartbeat | 1249 W; MPPT2 312 V to 535 V after 0xAA; the EMS charge ended by itself between 38 and 40 s with 40 s written | did as told, already confirmed on P023 |
| 13058 (protocol 13057) refuses 101 %; the battery powers take 4960 W over 4860 W, the start powers 1010 W over 1000 W | exception 0x04; stored and read back | as on P022 at [gerd](sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-5-summary.md) |
| Stop and restart | stopped after 2.0 s, running after 188 s, settings survived | did as told |
| Restore | five words, each at the first attempt; 43 already at their original | complete |
| 40 checks waiting | battery near its 5 % floor, PV exporting 0 W in the morning | waiting |
