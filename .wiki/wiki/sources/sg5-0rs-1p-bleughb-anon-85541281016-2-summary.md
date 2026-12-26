---
type: source
title: sg5-0rs-1p-bleughb-anon-85541281016-2.json
source_path: ../device-diagnosis/results/string_inverter/sg5-0rs-1p-bleughb-anon-85541281016-2.json
ingested: '2026-12-26'
created: '2026-12-26'
tags: [diagnosis, string-inverter, sg5-0rs, bleughb, winet_wlan]
---

# SG5.0RS, bleughb, "South", a WiNet-S on WiFi, second reading

Read 2026-12-26 at 03:55 UTC by the integration (schema 34), from a Home Assistant diagnostics download posted to issue #786:
the `data.diagnosis` section, committed unchanged. The same machine as the
[first reading](sg5-0rs-1p-bleughb-anon-85541281016-summary.md). Source:
`device-diagnosis/results/string_inverter/sg5-0rs-1p-bleughb-anon-85541281016-2.json`.

| | |
| --- | --- |
| Model | [SG5.0RS](../entities/device-sg-rs.md), type code `0x2606`, single phase |
| Stand-in serial | `anon-85541281016` |
| ARM / DSP firmware | `ARM_SUNSTONE-S_V11_V01_A` / `MDSP_SUNSTONE-S_V11_V01_A` |
| Transport (owner) | a WiNet-S on WiFi, port 502, unit 1; a DTSU666 read by another poller |
| At the time | 2999 W, power limitation on at 38.0 %, work state 0x8200 (dispatch run) |

## What it shows

- The download's recording, eight days of 15-minute dumps, shows the output following every power limitation the owner's
  automation set that morning, with work state 0x8200 while limited
  ([the recording](bleughb-sg-limit-recording-2026-12-26-summary.md)). This reading's own 2999 W at 38.0 % does not
  follow it: taken while the setting moved.
- No capability test.
