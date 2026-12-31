---
type: source
title: sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-5.json
source_path: ../device-diagnosis/results/inverter/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-5.json
ingested: '2026-12-31'
created: '2026-12-31'
tags:
  - diagnosis
  - sh80rt-v112
  - sapphire-h-b001-v000-p022
  - gerd
  - direct_lan
  - capability-test
---

# SH8.0RT-V112, B001.V000.P022, gerd, the inverter's own LAN port, fifth reading

The `data.diagnosis` section of a diagnostics download from gerd's Home Assistant on
2026-12-31, committed unchanged under its `label_for` name: an extended *Diagnosis: start* on
1.1.0b1, every *Allowed tests* switch on, the clock's included, through the Modbus proxy on his
host. Schema 35. The update to 1.1 had discarded the kept results, so this is one run.
Source: `device-diagnosis/results/inverter/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-5.json`;
the session's notes are `raw/hardware-session-2026-12-31.md`.

| | |
| --- | --- |
| Installation | [gerd](../entities/installation-gerd.md) |
| Firmware | [P022](../entities/firmware-sapphire-h-b001-v000-p022.md), WiNet-S `WINET-SV200.001.00.P043`, battery `SBRBCU-S_22011.01.30` |
| Transport | direct LAN through a Modbus proxy |

| Claim | Evidence | Status |
| --- | --- | --- |
| **The clock can be set on P022** | the clock moved 59 s of 60 s and ran on for 12 s from there | did as it was told; P022 added to `CONFIRMED_ON_FIRMWARE[CLOCK_CONTROL]` |
| Forced charge, global MPP scan, forced-charging window, site import limit, EMS heartbeat | MPPT1 551 V to 258 V after 0xAA; the EMS charge ended by itself between 41 and 43 s with 40 s written | did as told, already confirmed on P022 |
| 13058 (protocol 13057) refuses 101 %; the battery powers take 4960 W over 4860 W, the start powers 1010 W over 1000 W | exception 0x04; stored and read back | as on P023 at [bar12](sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-3-summary.md) |
| Stop and restart | running after 181 s, settings survived | did as told |
| Restore | six words, each at the first attempt | complete |
| 40 checks waiting | battery near its floor, no export on a winter morning | waiting |
