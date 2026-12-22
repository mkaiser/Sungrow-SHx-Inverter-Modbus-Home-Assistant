---
type: source
title: sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-27.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-27.json
ingested: '2026-12-22'
created: '2026-12-22'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-b001-v000-p023
  - peter-sm
  - direct_lan
  - battery-power
  - import-limit
---

# SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-ninth reading

Read 2026-12-22 at 07:04 UTC by the integration on 0.1.87, schema 33, posted by Korsberg to issue #786 (comment 7940986865)
as a `.json.gz` with two screenshots of the integration's panel. Committed unpacked and unchanged as `-27`; posted without
`meter` in its name, see below. Source:
`device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-27.json`.

| | |
| --- | --- |
| Installation | [peter-sm](../entities/installation-peter-sm.md) |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), three phase |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md), versions 1 and 2 `.95.15`, as in the twenty-eighth reading |
| Battery | [SBR160](../entities/device-sbr-battery.md), firmware `SBRBCU-S_22011.01.30`, SoC 0 % |
| At the time | Standby (13000 = 8), dark, load 1558 W all from the grid |
| Other pollers | the owner: the YAML package, on another Home Assistant |

## What it shows

- **Three runs of the capability test this morning, at 06:57, 06:57 and 07:04 UTC, were all refused** (outcome 2): the inverter
  reported Standby. Nothing was written. The kept results are from the twelfth run of the evening before.
- **The battery power limits moved to the integration's ceiling.** Who wrote them is not recorded; the values fit the panel's
  sliders, though the owner's own automations change settings here too ([installation](../entities/installation-peter-sm.md)). The 20-day recording that the document
  carries shows [33047 and 33048](../entities/device-sh-rt.md) at 10000 W, both at 8100 W from 19:38 UTC on 2026-12-21,
  and 33047 at 7100 W at 19:39 and 8100 W again at 19:41. 8100 W is the most the integration offers there: the
  [SBR160](../entities/device-sbr-battery.md)'s datasheet current times the low end of its voltage range
  (`src/sungrow_modbus/battery/power.py`, `MODELS`). The owner expected 10000 W, the inverter's rating
  ("Shall be 10000w", `user_inputs.comment`).
- **The site import limit, [register 32998](../entities/register-32998.md), moved from 10.03 kW to 11.74 kW at 06:54 UTC**
  (recording), and the dump of 07:04 holds 1174. The owner's screenshot about a minute later shows the panel's *Import up to* at
  50,000 W with the slider at its end: the slider's top, 5000, which the register takes. The recording stops at 07:03, so the
  document does not show that write.
- **The meter probe (5741) got no answer this time**; the 25th and 26th answered 2319 and 2342, and the same document's readings
  hold the meter at 235.9 V. The label then left `meter` out, so the file came named without it. `label_for` now takes the poll's
  reading where the probe got no answer (`src/sungrow_modbus/document_label.py`, `_has_meter`), and the file is committed under
  the series' name. [A failed read is not a refusal](../concepts/failed-read-is-not-refusal.md).
- The entry's capabilities include `forced_charging_control` (`capability_test.conditions`), so it has *Forced charging target SoC
  1* and *2*, registers 33214 and 33219, which the owner's own `FC SOC1` and `FC SOC2`, added to their copy of the YAML package (no version of it has them), read at the protocol addresses 33213
  and 33218. The owner did not find them (#786).
