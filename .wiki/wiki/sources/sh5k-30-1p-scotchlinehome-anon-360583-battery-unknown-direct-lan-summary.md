---
type: source
title: sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan.json
ingested: '2026-12-28'
created: '2026-12-28'
tags:
  - diagnosis
  - sh5k-30
  - sh-k
  - scotchlinehome
  - direct-lan
---

# SH5K-30, ScotchlineHome, a third-party battery, over the inverter's LAN port: the first K-family reading

Read 2026-12-28 at 01:27:17 UTC by the integration's diagnosis (schema 34), from Home Assistant, read-only, with this
entry's polling held off for the block read test, and 1030 recorded polls from 2026-12-27 07:51 to 2026-12-28 01:01
UTC. Posted in #786 by ScotchlineHome, who asks whether forced charging and charging schedules can be controlled on
this machine. Source: `device-diagnosis/results/inverter/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan.json`. **The first reading of the K family.**

| | |
| --- | --- |
| Installation | [ScotchlineHome](../entities/installation-scotchlinehome.md) |
| Model | [SH5K-30](../entities/device-sh-k.md), type code `0x0D0C`, 5 kW, single phase |
| Firmware | version 1 (2582) `LCD_SH5K-30_V01_V01_U`, version 2 `MDSP_SH5K-30_V01_V01_R`; 13250 timed out, so no `B00x.V00x.P0xx` name |
| Transport | the inverter's LAN port, by the owner and by 6100, which answered |
| Other clients | another Home Assistant integration polls the same inverter, by the owner |
| Battery | five third-party modules, about 20 kWh, by the owner; 13023 = 99.0 %, 13024 SoH 100 %, the probe of 13020 read 57.5 V; 5639, 5083 and 5084 read 0xFFFF |
| Other generation | a second, non-Sungrow PV inverter on the same supply, by the owner |
| Running state | 13000 = 0x0040, Running, in 1021 of 1030 polls |
| EMS | 13050 = 0 (self-consumption), 13051 = 0xCC (stop), 13052 = 1000 W |
| Export limit | 13074 = 5012; 13087 reads 0xFFFF |

## What did not answer

Over its own LAN port, where a timeout is the inverter's and not a dongle's, with a second client polling beside:

- **5720 for 27 (the backup and meter-phase block) timed out** in 3 of 3 rounds; narrowed, 5720 alone timed out.
- **13200, 13250, 13265 and 13280 timed out** in 3 of 3 rounds, as on the old SH-RT versions in
  `ABSENT_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- 13010 for 26 answered in some rounds and inconsistently in others.
- The dump did not reach 14 of its bands, the 13xxx measurements and settings among them, and 5741 and 5744 gave no
  answer to the probes.

## Half the readings are missing, the battery among them

107 of the reading's 262 values are empty, every field of the fast input component among them: the tracker voltages
and currents, the phase voltage and current, total DC power, grid frequency, the meter's power, battery voltage and
battery current. The dump holds them: 5011 reads 247.4 V, 5013 309.1 V, 5019 238.6 V.

- **The recording never had them either**: its tracker, phase and battery products have no observation in 1030 polls.
- The fast input component reads 5720 for 27 as one of its blocks
  (`src/sungrow_modbus/hybrid_inverter/registers.py`), which this machine never answers. A component is read whole, so
  one block that times out fails the component's other blocks with it, and one that never answered is given up as
  silent (`RefusalMemory`, `src/sungrow_modbus/device.py`). Not reproduced on a device: read from the document.
- **So the integration sees no battery.** The battery capability is asked of 13020 and 13023
  (`PROBES`, `capabilities.py`), and 13020 is a fast input field, so with it empty the battery is not granted. That is
  why the owner's dashboard shows the EMS mode and no forced charge command, power or
  schedule: those are a battery's entities.
- [The second reading](sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2-summary.md) repeats the silence with no second client, and 5720 to 5746 is a component of its own since.

## 0xFFFF where the K family has nothing

33047 and 33048 (the battery's charge and discharge limits) read 655350 W and 5628 (BDC rated power) 6553500 W: the
word 0xFFFF, decoded as a value because those fields declare no sentinel. 5635, 5636, 13087 and 31213 read 65535 the
same way. The first five decode as no value since (`NAN_BEYOND_YAML`, `src/sungrow_modbus/hybrid_inverter/registers.py`); 13087 and 31213 stay raw codes.

## What it settles of the owner's question

- Registers 13050 to 13052 answer and hold plausible words (0, 0xCC, 1000 W), so the forced charge and discharge
  commands are there to be read. Nothing was written in this reading; [the second](sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2-summary.md) has the first writes.
- The forced-charging schedule (33208 on) answered its block read test, and the reading holds no value for any of its
  fields: no evidence that the K family has it.

## The counters

Daily against total matched for PV generation, import, export and direct consumption; the daily counters reset at
midnight; *daily counters keep up with the totals* matched over 646 moves.
