---
type: source
title: sh10rt-20-b001v000p023-3p-bar12-anon-81257679535-battery-sbr096-winet-wlan-3.json
source_path: ../device-diagnosis/results/inverter/sh10rt-20-b001v000p023-3p-bar12-anon-81257679535-battery-sbr096-winet-wlan-3.json
ingested: '2026-12-18'
created: '2026-12-18'
tags:
  - diagnosis
  - sh10rt-20
  - sapphire-h-b001-v000-p023
  - bar12
  - winet
  - tls
  - capability-test
---

# SH10RT-20, B001.V000.P023, bar12, a WiNet-S over TLS 516, third reading

The first whole diagnosis of an inverter inside TLS on 516, read by the maintainer over a VPN in the
evening of 2026-12-18 with this tree's scripts (`--port 516`). Source:
`device-diagnosis/results/inverter/sh10rt-20-b001v000p023-3p-bar12-anon-81257679535-battery-sbr096-winet-wlan-3.json`.

| | |
| --- | --- |
| Installation | [bar12](../entities/installation-bar12.md) |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md) |
| Battery firmware | `SBRBCU-S_22011.01.27` |
| Communication module firmware | `WINET-SV200.001.00.P040` |
| Transport | a [WiNet-S](../entities/device-winet-s.md) on WiFi, port 516 inside TLS; 6100 refused |
| Answered | 175 of 260 fields; 34 of 39 blocks: 2613, 2629 and the three [history](../concepts/energy-history.md) blocks refused; no dropped connection |
| Moment | dark, Standby (0x1400), battery 0 %, the house importing 1040 W |

The battery pack at unit 2 answered inside TLS as well.

## Capability test

Forced startup only, over 516: the full test refuses an inverter in Standby. [Register 13017](../entities/register-13017.md)
**did as it was told**: 0xAA left standby after 123 s and was Running after 209 s; 0x55 put it back in
standby within 16 s. **The first writes and the first restore over TLS.** The cable confirmed the restore:
all 487 holding words of the dump as before the run but the clock's, 13017 at 0x55.

Not run: the full test over 516, which needs a running inverter.
