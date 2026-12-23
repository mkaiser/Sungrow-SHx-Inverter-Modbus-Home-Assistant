---
type: source
title: sh25t-b000v000p073-3p-ws-anon-05990242001-battery-sungrow-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh25t-b000v000p073-3p-ws-anon-05990242001-battery-sungrow-winet-lan.json
ingested: '2026-12-23'
created: '2026-12-23'
tags:
  - diagnosis
  - sh25t
  - pearl-h-b000-v000-p073
  - ws
  - winet
  - sbh
  - ihomemanager
---

# SH25T, B000.V000.P073, WS, an SBH250 under an iHomeManager, through a WiNet-S2

Read 2026-12-23 at 10:03:22 UTC by the integration's diagnosis (schema 34), read only, with this entry's polling held off
for the block read test; it carries a one-sample recording from 2026-12-22 22:06 UTC. Attached to issue #817 by s-wolfgang.
Source: `device-diagnosis/results/inverter/sh25t-b000v000p073-3p-ws-anon-05990242001-battery-sungrow-winet-lan.json`.
The second house on [P073](../entities/firmware-pearl-h-b000-v000-p073.md), and the first SH25T there.

| | |
| --- | --- |
| Installation | [WS](../entities/installation-ws.md) |
| Model | [SH25T](../entities/device-sh-t.md), type code `0x0E28`, 25 kW |
| Firmware | `PEARL-H_B000.V000.P073`, version 1 `PEARL-H_01011.01.47`, version 2 `PEARL-H_03011.01.47` |
| Communication module | WiNet-S2, `WINET-SV300.001.03.P036` (`.P032` in the recording the evening before); 6100 refused |
| Battery | [SBH](../entities/device-sbh-battery.md) `SBHBCU-S_22011.04.11` (`.04.10` the evening before), 5639 = 25.3 kWh; the owner says SBH250 |
| PV | 629 W on three trackers; MPPT4 answers 0 V |
| EMS | 13050 = 3 (External EMS), 13051 = 0xAA, 13080 = 945 |
| Export limit | **off** (13087 = 0x55), **1070 W** held, bounds 0-25000 W |
| [31211](../entities/register-31211.md), 13018 | 0x55, 0x55 |
| [32998](../entities/register-32998.md) | 43.47 kW, as on most SH-T |

- **Refused, as on P071 and the other P073**: 2629, 2613, 6227, 6596, 5741, 5744 and 6100.
- **Every holding block was refused in some rounds** (exception, not timeout) and answered in others, with this entry's own
  polling held off: the iHomeManager on the same network is the likely other client; not measured.
- The network has an AC22E-01 wallbox (mDNS); not read.

## Register 13074 (#817)

The owner set the export limit to 10600 W in Home Assistant and saw 1060 W. The recording the evening before holds
**1060**, and this reading **1070**, both with feed-in limitation **off**.

- **The register took the integration's write while 13087 was off.** On B001 it ignores writes while off
  ([register 13074](../entities/register-13074.md)); on P073 it stores them.
- **It stored the word as handed.** `number.SungrowExportLimitNumber` (`custom_components/sungrow_modbus/number.py`) ran
  the probe, which declines while the mode is off and the held limit is under the maximum (`export_scale.async_probe`);
  an undetermined probe then fell back to dividing by ten. 10600 W went out as word 1060, and the register holds 1060.
  Stored as handed, as every SH-T measured.
- So on a firmware that stores while off, the former divide-by-ten fallback set a tenth of what was asked. Now an
  unmeasured firmware is written as handed while the limitation is off, and P073 is in `WRITE_SCALE_ON_FIRMWARE` at 1
  (`src/sungrow_modbus/hybrid_inverter/export_scale.py`). This house's cap does nothing while the mode is off.
