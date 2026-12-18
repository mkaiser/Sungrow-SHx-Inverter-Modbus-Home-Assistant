---
type: query
title: "What do the registers only V1.1.17 lists read?"
tags: [specification, hybrid, drm, ems, answered]
created: '2026-11-06'
query: "Do 31222, 13043 and 13080, which the hybrid map does not read but V1.1.17 lists, read anything worth an entity on the diagnoses already committed?"
results_count: 4
---

# What do the registers only V1.1.17 lists read?

**Answered from the diagnoses already on file, without a new one.** The hybrid
diagnosis's register dump reads all three
(`src/sungrow_modbus/dump.py`), so every inverter document in
`device-diagnosis/results/inverter/` holds their words. The registers are named
by [Sungrow's hybrid protocol V1.1.17](../sources/hybrid-protocol-v1-1-17-summary.md).

| Register | Document | What the diagnoses read | Entity? |
| --- | --- | --- | --- |
| holding **31222** | Feed-in limitation value, wide range, 0.01 kW | **Exactly a tenth of 13074 on all 82 diagnoses whose dump reads both** (13074 = 10000 W, 31222 = 1000) | no: the same limit in a finer unit, which only matters above 65.5 kW, where 13074's 16 bits in watts run out |
| input **13043** | DRM state, 1-9 is DRM0-DRM8, anything else invalid | **255 on 46 diagnoses, 0 on 38**; never 1-9 | no: no house uses a demand response enabling device, so it reads "invalid" everywhere |
| holding **13080** | External EMS heartbeat, 0-1000 s, "default 20 s" | **0 on 71 of 82 diagnoses**; 303 to 998 on the eight with EMS mode 3, 330 or 599 on three with EMS mode 0 | **yes**: the seconds left before External EMS falls back, below |

## 13080 is the External EMS countdown

**Answered by a test on the maintainer's SH10RT** ([register 13080](../entities/register-13080.md),
[the test](../sources/mkaiser-ems-heartbeat-2026-12-08-summary.md)): entering EMS mode 3 starts it
at 20 s, a written word restarts it, it counts down once a second, and at 0 the inverter puts 13050
back to 0 itself. In other modes it reads 0. The integration reads it as a diagnostic sensor.

That is what the diagnoses show. Over the 82 committed dumps that read it, 13080 is 0 in 71. Eight
of the other eleven are houses with 13050 at 3, External EMS, reading between 303 and 998: Omar's
SH10T on P041 (922, then 998), ra1k-0's SH20T on P071 (875, 961, 982), code-imstillalive's
SH15T and SH25T on P067 (303, 549) and an anonymous SH10RT-20 on P023 (957), each the countdown
sampled at a random moment after an external EMS set it. The remaining three read 330 (an SH10RS on
P059, jm493's SH15T on P071) and 599 (KuzonCode's SH10RS on P073) in EMS mode 0, which the test,
where mode 0 held nothing, does not explain
(`device-diagnosis/results/inverter/`, holding key 13079).

A Sungrow Logger 1000A has its own "VPP heartbeat", a register of the Logger's that counts down the
same way (#786, 2026-12-07, a screenshot), and an SH10T owner on
[P038](../entities/firmware-pearl-h-b001-v001-p038.md) reports the fallback from External EMS with
no Logger in the path ([BiergitKraft](../entities/installation-biergitkraft.md)), which this
countdown running out explains.
