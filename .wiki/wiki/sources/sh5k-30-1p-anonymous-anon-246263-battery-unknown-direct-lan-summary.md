---
type: source
title: sh5k-30-1p-anonymous-anon-246263-battery-unknown-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh5k-30-1p-anonymous-anon-246263-battery-unknown-direct-lan.json
ingested: '2026-12-31'
created: '2026-12-31'
tags:
  - diagnosis
  - sh5k-30
  - sh-k
  - direct-lan
  - capability-test
---

# SH5K-30 on version O, anonymous, with a BYD battery over its LAN port: the battery missed again

Home Assistant's diagnosis, read 2026-12-30 at 04:15 UTC (schema 35), with one capability-test run at 04:23 UTC.
Posted to #786 by agrow74 ("Extended Test sh5k-30-1p with BYD Battery"); the document says `anonymous`. It names
no library version, so it was made before 1.0.13b1. Source:
`device-diagnosis/results/inverter/sh5k-30-1p-anonymous-anon-246263-battery-unknown-direct-lan.json`
(the attachment's `(1)` dropped from the name).

| | |
| --- | --- |
| Model | [SH5K-30](../entities/device-sh-k.md), type code `0x0D0C`, single phase |
| Stand-in serial | `anon-246263` |
| Firmware | version 1 `LCD_SH5K-30_V01_V01_O`, version 2 `MDSP_SH5K-30_V01_V01_P`, version 3 `SDSP_SH5K-30_V01_V01_K`; the 13250 block does not answer |
| Transport | the inverter's own LAN port (owner: `direct_lan`, no proxy, no other poller); 6100 answered |
| Battery | BYD (owner); 13023-13025 read 21.1 %, SoH 93 %, 21 °C; the battery voltage probe read 53.2 V |
| Beside it | a Fronius and an Enphase inverter (owner) |

## What it shows

- **The same five blocks never answer as on [ScotchlineHome](../entities/installation-scotchlinehome.md)'s
  version U**: 5720 for 27, 13200, 13250, 13265 and 13280 timed out in 3 of 3 rounds, every neighbour
  answering, with no other client on the link. Version O joins `ABSENT_ON_FIRMWARE`
  (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **So the integration it ran on missed the battery**: 5720's silence emptied the fast input component,
  `battery_voltage` was None, and with it no battery was granted (*not available* in every battery feature, and
  the test's battery checks skipped as *this inverter has none*). This is what T-321 (K family silent block)
  fixed in 1.0.13b1 by reading 5720-5746 as a component of its own; its tests are on version U's words
  (`tests/test_k_family.py`).
- **33047 and 33048 read 655350 W**, 0xFFFF times ten, which 1.0.13b1 decodes as no value.
- **EMS modes 0, 3 and 4 taken**, 2 held; backup mode (13075) and load control (13011, 13002) took their own word.
- **A restart**: stopped after 4 s and running again after 104 s, 25 polls refused meanwhile, every setting kept.

## What it asks

A run on 1.1.0, which grants the battery here and then runs the forced charge and discharge on a K for the first
time.
