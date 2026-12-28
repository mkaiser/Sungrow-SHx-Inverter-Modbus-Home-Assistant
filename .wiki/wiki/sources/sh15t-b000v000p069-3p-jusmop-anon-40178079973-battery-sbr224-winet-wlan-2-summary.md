---
type: source
title: sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-2.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-2.json
ingested: '2026-12-28'
created: '2026-12-28'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p069
  - jusmop
  - winet
  - sbr
---

# SH15T, B000.V000.P069, jusmop, second reading: a forced discharge misread as a scale finding

Read 2026-12-28 at 02:54:04 UTC by the integration's diagnosis (schema 34) on release 1.0.9 (by the owner), from Home
Assistant, with *skip completed tests* on; it carries two extended capability test runs (2026-12-24 08:00 UTC, the
[first reading](sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-summary.md)'s, and
2026-12-28 02:57 UTC) and 5725 recorded polls from 2026-12-24 to 2026-12-28. Posted in #786 by jusmop, who asks what
the *unexpected result* was. Source: `device-diagnosis/results/inverter/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-2.json`.

| | |
| --- | --- |
| Installation | [jusmop](../entities/installation-jusmop.md) |
| Model | [SH15T](../entities/device-sh-t.md), type code `0x0E25`, three-phase 3P4L |
| Firmware | [`PEARL-H_B000.V000.P069`](../entities/firmware-pearl-h-b000-v000-p069.md), version 1 `PEARL-H_01011.01.43` |
| Communication module | WiNet-S, `WINET-SV300.001.03.P032`, over WLAN by the owner; 6100 refused |
| Battery | [SBR224](../entities/device-sbr-battery.md), at 100 % |
| PV | 3367 W at the run on three trackers; MPPT4 0 V in 2985 daylight polls |
| Running state | 0x8100, Derating Running, in 5722 polls; 0x8200, Dispatch Running, in 3 |

## The unexpected result

The run of 2026-12-28 ended with outcome 4, *a scale finding*, from one check: the **forced discharge**, 1250 W
commanded, 10 W measured, 0 W before and after, with the battery at 100 %. That is a battery that did not move, not
one that acted on a hundredth of the command.

- The verdict is the release's, not the inverter's: on 1.0.9 a discharge that landed near a decade of the command was
  a finding however little it moved. On `main` a decade or a sign needs the battery to have moved by more than the
  house moves by itself (`EFFECT_FLOOR_W`, 200 W; `src/sungrow_modbus/capability_test/effects_bracket.py`), so
  10 W is *nothing moved*, which is asked again, and the check's revision rose from 5 to 7
  (`src/sungrow_modbus/capability_test/coverage.py`), which leaves this row out of every summary.
- The battery does discharge on command here: later in the same run the export check made export by discharging,
  asked for 4533 W, and the pack gave 4530 W.
- Nothing in the integration changes for this installation: forced charge and discharge are offered whatever this
  check says.

## The rest of the run

- **Feed-in ratio write: confirmed**, the first on P069. 13088 held 100 %, 99 % was written and read back, and 13074
  read 14850 W where it held 15000 W, through the dongle.
- [Global MPP scan](../entities/register-30230.md): could not tell, no tracker left its range in the 10 s after 0xAA,
  through a link that may answer from a cache.
- The export limit was not judged: PV exported 1457 W and a 4530 W discharge 1510 W, under the 1812 W a cap needs.
- 33209 refused its own word 1 with 0x04 again; the restart was not repeated.

## The daily import and export counters still stand at 0

13036 and 13045 read 0 with 38.9 kWh imported and 1930.1 kWh exported in all, and the owner's comment names the two
entities again. Over the four days *daily counters keep up with the totals* found the daily export standing still
while its total rose, and every other counter pair matched (see [the SH-T page](../entities/device-sh-t.md)).
