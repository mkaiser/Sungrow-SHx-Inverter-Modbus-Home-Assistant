---
type: source
title: sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan.json
ingested: '2026-12-22'
created: '2026-12-22'
tags:
  - diagnosis
  - sh20t
  - pearl-h-b000-v000-p073
  - maximo101
  - winet
  - sbr224
  - ihomemanager
---

# SH20T, B000.V000.P073, Maximo101, through a WiNet-S

Read 2026-12-21 at 22:43:07 UTC by a Home Assistant diagnostics download on 0.1.87 (schema 34), posted by Maximo101 to issue
#786 (comment 7929371173). The download is hand-trimmed (its `custom_components` key is missing, so it is not valid JSON as
posted); its `data.diagnosis` section is committed unchanged, with no register dump or block read test, as a download has none.
Source: `device-diagnosis/results/inverter/sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan.json`.

**The same machine as the two anonymous readings of 2026-12-21** (stand-in `anon-50230006211`,
[the first](sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module-summary.md)), now signed, at
[Maximo101](../entities/installation-maximo101.md).

| | |
| --- | --- |
| Model | [SH20T](../entities/device-sh-t.md), firmware [`PEARL-H_B000.V000.P073`](../entities/firmware-pearl-h-b000-v000-p073.md), WiNet-S `WINET-SV300.001.03.P036` |
| Battery | two [SBR224](../entities/device-sbr-battery.md) (the owner), `SBRBCU-S_22011.01.30`, 23 % |
| Owner's answers | WiNet-S on LAN; other pollers "Sungrow EMS (disabled for this test)" |
| At the time | 7276 W of PV, 8102 W out, the battery discharging 1081 W |

- **An external EMS still commanded the battery**: EMS mode 3 (13050), a forced discharge (13051 = 0xBB) of 1080 W, and the
  battery delivering 1081 W. The [heartbeat 13080](../entities/register-13080.md) read 995, where the anonymous readings had
  850 and 839: someone wrote it within the last seconds. The owner's "disabled" did not reach these registers; the
  [iHomeManager](../entities/device-ihomemanager.md) beside it is the one EMS this house has.
- Settings as in the anonymous readings: 33047 30000 W, 33048 20000 W, export limit 20000 W, [32998](../entities/register-32998.md)
  43.47 kW, forced charging on (33208 = 0xAA) with target 100 %, SoC 5-100 %.
- Read only, polled by Home Assistant throughout; the plausibility checks found nothing yet (no meter power, eight observations).
- The [second reading](sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan-2-summary.md), 6 s later.
