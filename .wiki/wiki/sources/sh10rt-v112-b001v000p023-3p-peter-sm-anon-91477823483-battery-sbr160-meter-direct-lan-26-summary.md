---
type: source
title: sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-26.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-26.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-b001-v000-p023
  - peter-sm
  - direct_lan
  - capability-test
  - firmware-update
---

# SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-eighth reading, after a firmware update

Read 2026-12-21 at 18:50 UTC by the integration, schema 33, with a capability test that ended at 18:56 UTC, posted by Korsberg to issue #786
(comment 7923231241, "New Inverter FW") as a `.json.gz`. Committed unpacked and unchanged as `-26`. Source:
`device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-26.json`.

| | |
| --- | --- |
| Installation | [peter-sm](../entities/installation-peter-sm.md) |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), type code `0x0E0F`, three phase |
| Stand-in serial | `anon-91477823483` |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md), version 1 `SAPPHIRE-H_01011.95.15`, version 2 `SAPPHIRE-H_03011.95.15` |
| Battery | [SBR160](../entities/device-sbr-battery.md) at unit 200, five modules, firmware `SBRBCU-S_22011.01.30` |
| Transport (measured) | not determined: 6100 gave no answer to the probe, though the dump of the same reading holds it. The owner reports the inverter's LAN port |
| At the time | Derating Running, dark, load 537 W, import 555 W, SoC 0.1 % (the pack's own: 0.1 %) |

## What the update changed

- **The version strings went from `.95.14` to `.95.15`; the package name stayed `B001.V000.P023`**, so P023 now names two builds. The first
  `.95.15` in the corpus. The owner lists 04011.01.01 and 22011.01.30 beside them, the second the battery's, unchanged.
- **Holding 31248-31252 now answer: 1000, 750, 500, 250, 600.** They read 65535 before the update and on every other SH-RT dump that covers them. The
  same five values stand in 31235-31239, before and after. They look like half of a [second voltage curve](../entities/register-31230-to-31252.md),
  which the SH-T has in full; its switch and voltages still read 65535.
- Every other holding word is as before but the clock and 5038, and no input register began or stopped answering. So the registers show no new
  function to use. Sungrow publishes no notes for this build that a web search on 2026-12-21 could find.
- **The kept test runs did not start again**: the document still folds the runs from `.95.14`. The integration tells firmware apart by the ARM and
  DSP strings (`firmware_of`, `custom_components/sungrow_modbus/capability_test.py`), which one family never changes
  ([firmware gating](../concepts/firmware-gating.md)).

## The recording: the update

Standby until 18:38 UTC, then Key stop, Initial standby at 18:43 with the battery level unavailable, Standby on the new version at 18:46, Starting
at 18:49. The reading began two minutes later.

## The twelfth run, minutes after the update

Outcome 3, everything restored. It started on Derating Running and found the inverter in **Starting** at its end, so it left the restart out. What
it measured about the battery is therefore no evidence about the firmware:

- **A forced charge of 1250 W moved nothing**, though the command was held (13050 read 2, 13051 read 170). The [EMS
  heartbeat](../entities/register-13080.md) check saw no charge in 67 s either. On `.95.14` a forced charge acted here
  ([twenty-fourth reading](sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-22-summary.md)). The run counts "nothing measurable happened" as an answer and does not ask again.
- **The write of [33213](../queries/does-writing-33213-drop-the-link-at-peter-sm.md) lost the connection**, a fifteenth time, and so did 13050's
  EMS mode 4, which had been taken in the two runs before.
- [13074](../entities/register-13074.md) was refused three times with 0x04 when handed its own 9200: it multiplies, as on `.95.14`. Seven of seven
  readbacks matched. The bounds are as before: 13058 refuses 101 %, 33047, 33048 and 13052 store 8200 W, 33149 and 33150 store 1010 W.
- PV, discharge and export checks were left out: dark, and the pack empty.
