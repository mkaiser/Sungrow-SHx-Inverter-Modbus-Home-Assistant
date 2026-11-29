---
type: source
title: unknown-1p-anonymous-anon-22355753531-battery-sbh150-direct-lan.json
source_path: ../device-diagnosis/results/inverter/unknown-1p-anonymous-anon-22355753531-battery-sbh150-direct-lan.json
ingested: '2026-11-29'
created: '2026-11-29'
tags:
  - diagnosis
  - sh15t
  - anonymous
  - ihomemanager
  - diagnostics-download
---

# An SH15T read through an iHomeManager, anonymous

Read 2026-11-17 at 22:30 UTC by integration 0.1.0a43 (schema 28) and posted to issue #786 on 2026-11-29 as a Home
Assistant **diagnostics download**: the committed file is its `data.diagnosis` section, unchanged, named by
`sungrow_modbus.diagnosis_document.label_for`. A download carries no register dump and no block read test. Source:
`device-diagnosis/results/inverter/unknown-1p-anonymous-anon-22355753531-battery-sbh150-direct-lan.json`.

| | |
| --- | --- |
| Installation | anonymous |
| Model (owner) | an [SH15T](../entities/device-sh-t.md) with an [SBH150](../entities/device-sbh-battery.md), no wallbox |
| Model (read) | none: 5000 reads 0xFFFF, so the label says `unknown` and the output type `1p` (5002 read 0) |
| Stand-in serial | `anon-22355753531` |
| Firmware | none read: the firmware block (13250) did not answer, every version is null |
| Transport (owner) | `unsure`, through a Modbus proxy; the comment: "connected with [IHomemanager](../entities/device-ihomemanager.md)" |
| Transport (measured) | "direct": [6100](../entities/register-6100.md) answered, with 0xFFFF |
| Other pollers (owner) | none, only this Home Assistant |

## Through an iHomeManager, the inverter is half there

The inverter's units answered through the iHomeManager, but its identity and most live values did not:

- **Blank**: 5000 (device type) 0xFFFF, MPPT4 voltage 0xFFFF, the meter's phase A voltage 0xFFFF and current 0x7FFF,
  6100 0xFFFF, 13018 0xFFFF; the active power limitation 0xFFFF, the battery's SoH 0xFFFF, and the PV lifetime
  total an all-ones 429496729.5 kWh.
- **Zero at 23:30**: every phase and MPPT voltage, battery voltage, level and temperature, inverter temperature,
  load. Zero phase voltages on a grid-tied inverter are not a reading ([zero means absent](../concepts/zero-means-absent.md)).
- **Right**: 5001 nominal power 150 (15 kW), battery capacity 1520 (15.2 kWh, an SBH150), grid frequency 50.01 Hz.
- **The pack at unit 2 answered fully**: three modules fitted, 212.3 V, cells 3.2107 to 3.2162 V, SoH 98 %.
- Settings read plausibly: max SoC 100 %, min SoC 10 %, backup reserve 25 %, forced command 204 (stop), battery
  limits 30000 W and 8910 W.

**Did not answer:** the clock, the history blocks (direct consumption, export from PV, PV generation), the three
firmware blocks, meter channel 2 and the sub-controller firmware.

One reading, at night, from an alpha; the plausibility checks saw 45 observations and none had the flow to judge.
What it narrows is on [the iHomeManager page](../entities/device-ihomemanager.md).
