# Sungrow's iHomeManager user manual, German, Ver14

What the German *iHomeManager* user manual (Ver14) says that bears on reading it or on what it
does to the inverter, read on 2026-12-19; mounting and safety only skimmed. Facts in this
project's words; the PDF stays outside the repository. It names no registers.

## Connections

- It reaches a WiNet-S2 or a charger by **Modbus TCP on port 516 with TLS**. When one goes
  offline, the manual has port 516 and its TLS switched on in that device's own web page.
- Or it reaches the inverters by RS485, which the manual allows only where a feed-in limit is
  mandated. RS485 and WiNet together are not supported.
- At most 7 devices: 5 inverters, 1 charger, 1 heat pump.
- Listed with it: SH5.0-10RT-20 and SH5-25T, SG5.0-20RT and SG5.0-20RT-P2, SBR096-256, SBH100-400,
  AC22E-01. The SH5.0-10RT without -20, the SH-RS and the AC011E-01 are not listed.
- It meters the grid connection itself, with CTs (GRID.CT), and a third party's inverter with a
  second set (PROD.CT).
- Its hotspot goes off after an hour without a client; three short presses of RST bring it back.
  Five reset the password, 30 s resets everything.

## What it does to the system

- Modes: self-consumption, time plan, backup, forced, VPP, AI.
- Self-consumption has two thresholds: the battery discharges only above a set purchase, and
  charges only above a set feed-in. Forced charging ignores the feed-in threshold, and goes first
  where it overlaps a discharge window.
- Time plan: outside its windows the battery does not discharge.
- Backup: charges at full power to the backup SoC (10 to 100 %) and may discharge down to it.
- Off-grid reserve: with its automatic recharge on, an emergency charge starts once the battery
  is about 2 % under the reserve (the German wording is ambiguous) and runs up to it.
- Limits at the grid connection, for purchase and feed-in; a fast feed-in mode, off by default.
- Storm protection charges to the upper SoC limit whatever the other settings say.

## Charger

- AC22E-01 only. Modes: PV surplus, fast, scheduled, custom.
- On PV surplus a three-phase charger is switched to **one phase between 1.38 and 4.14 kW** and
  back to three above 4.14 kW, where the car can do both; the power drops to 0 W for a moment.
- In custom mode it stops a charge started outside the window.

## Inverter status

With the battery faulty or missing and the PV voltage too high, a hybrid shows standby; without a
battery, grid-connected operation.
