---
type: source
title: sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-2.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - sh10t
  - pearl-h-b001-v001-p041
  - omar
  - winet
  - proxy
  - plausibility
---

# SH10T, B001.V001.P041, Omar, third reading, with twelve days of readings checks

Read 2026-12-21 at 10:37 UTC, a diagnostics download (schema 33), read only, posted to issue #786. Source:
`device-diagnosis/results/inverter/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-2.json`.

The same inverter, firmware, SBH100 and WiNet-S2 (`WINET-SV300.001.03.P033`) as
[the second reading](sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-summary.md). **Every setting
reads as it did then.**

| Reading | Value |
| --- | --- |
| EMS mode (13050), running state (13000) | 3, `0x4000` |
| [13080](../entities/register-13080.md), the EMS heartbeat | 828, its first reading here |
| Load, meter, export; lifetime import and export | all 0 |
| Battery level, the pack's own | 0.0 %, 7.1 % with a minimum of 8 % |
| Lifetime charge / discharge, inverter | 115.0 / 103.4 kWh |
| Lifetime charge / discharge, battery | 115.1 / 110.1 kWh |

The inverter's discharge is 6.1 % under the battery's
([the comparison](../concepts/battery-energy-counters.md)).

## Readings checks, 2026-12-09 to 2026-12-21

17110 observations. **Matched**: battery, tracker and phase voltage times current (0.990, 0.973, 1.103), daily PV and
battery charge against power, lifetime against daily PV, lifetime counters never falling and containing each other,
daily counters keeping up, the battery level following its power, and ten midnight resets. **Could not tell**: the power
balance (no load is measured). **Not reached**: everything on the meter. Running states: `0x4000` in 17101
polls, `0x4001` (Emergency Charging Operation) in 9. MPPT3 and MPPT4 carry no string.

## Evaluated against the code

- **"Total consumed energy is empty" is intended.** The inverter has no meter here: under External EMS the load, meter and export
  read 0 together, so `Derived.grid_unmeasured` (`src/sungrow_modbus/hybrid_inverter/derived.py`) makes what is
  computed from them unavailable (`UNMEASURED_UNDER_EMS`). A total without import would be PV less battery losses, not the
  house's use. The iHomeManager's entry has the grid's counters, but no counter of the house's use.
- **`select.charger_mode` is no entity of the YAML package or of this integration.** The inverter's own
  charger block ([33539](../entities/register-33539.md) on) reads 0xFFFF here, so *Wallbox charge mode* is not created; on an
  [iHomeManager](../entities/device-ihomemanager.md) the mode is 8048, documented as writable and never written by us. It comes
  from another integration, https://github.com/Jam3s97/sungrow_ihomemanager/, the owner answered (#786, 2026-12-21).
- `battery_start_power` is listed as readable though 33149-33150 hold 0xFFFF: the integration of that day took any word for an answer (`src/sungrow_modbus/features.py`, `_dumped`).
