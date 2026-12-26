---
type: source
title: sg5-0rs-1p-bleughb-anon-91627862515-2.json
source_path: ../device-diagnosis/results/string_inverter/sg5-0rs-1p-bleughb-anon-91627862515-2.json
ingested: '2026-12-26'
created: '2026-12-26'
tags: [diagnosis, string-inverter, sg5-0rs, bleughb, winet_wlan, capability-test]
---

# SG5.0RS, bleughb, "North", a WiNet-S on WiFi, second reading, with the SG capability test

Read 2026-12-26 at 03:51 UTC by the integration (schema 34), from a Home Assistant diagnostics download posted to issue #786:
the `data.diagnosis` section, committed unchanged. The same machine as the
[first reading](sg5-0rs-1p-bleughb-anon-91627862515-summary.md). Source:
`device-diagnosis/results/string_inverter/sg5-0rs-1p-bleughb-anon-91627862515-2.json`.

| | |
| --- | --- |
| Model | [SG5.0RS](../entities/device-sg-rs.md), type code `0x2606`, single phase |
| Stand-in serial | `anon-91627862515` |
| ARM / DSP firmware | `ARM_SUNSTONE-S_V11_V01_A` / `MDSP_SUNSTONE-S_V11_V01_A` |
| Transport (owner) | a WiNet-S on WiFi, port 502, unit 1; a DTSU666 read by another poller |
| At the time | 1334 W, power limitation on at 26.0 %, work state 0x8200 (dispatch run) |

## The SG capability test

**The first SG capability test on an SG-RS**, two runs with leave for the power limitation checks only:

- **Readback matched** twice: 5008 written 900 and read 900, the switch already on.
- **The effect** was *nothing measurable happened* (11.2 % written, 1119 W before, 1353 W after) and then *could not tell*
  (12.5 %, 1250 W before, 1073 W after). Neither is evidence: the owner's automation writes 5008 too, 23.0 % in the snapshot
  and 26.0 % four minutes later, and on the pair the output follows every setting it makes
  ([the recording](bleughb-sg-limit-recording-2026-12-26-summary.md)).
- The setting was put back to 23.0 % both times; start and stop not consented to.
