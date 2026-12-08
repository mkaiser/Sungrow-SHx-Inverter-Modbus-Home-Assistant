---
type: query
title: "What do the registers only V1.1.17 lists read?"
tags: [specification, hybrid, drm, ems, answered]
created: '2026-11-06'
query: "Do 31222, 13043 and 13080, which the hybrid map does not read but V1.1.17 lists, read anything worth an entity on the diagnoses already committed?"
results_count: 3
---

# What do the registers only V1.1.17 lists read?

**Answered from the diagnoses already on file, without a new one.** The hybrid
diagnosis's register dump reads all three
(`src/sungrow_modbus/dump.py`), so every inverter document in
`device-diagnosis/results/inverter/` holds their words. The registers are named
by [Sungrow's hybrid protocol V1.1.17](../sources/hybrid-protocol-v1-1-17-summary.md).

| Register | Document | What the diagnoses read | Entity? |
| --- | --- | --- | --- |
| holding **31222** | Feed-in limitation value, wide range, 0.01 kW | **Exactly a tenth of 13074 on all 46 diagnoses that read both** (13074 = 10000 W, 31222 = 1000) | no: the same limit in a finer unit, which only matters above 65.5 kW, where 13074's 16 bits in watts run out |
| input **13043** | DRM state, 1-9 is DRM0-DRM8, anything else invalid | **255 on 26 diagnoses, 0 on 22**; never 1-9 | no: no house uses a demand response enabling device, so it reads "invalid" everywhere |
| holding **13080** | External EMS heartbeat, 0-1000 s, "default 20 s" | **0 on 42 diagnoses**; 330 on an SH10RS (P059) and an SH15T (P071), both with EMS mode 0; **875, then 961** on an SH20T (P071) in EMS mode 3 with the meter detection off, in two diagnoses | **open**, below |

## 13080 is not what its name says

A heartbeat setting with a 20 s default would read 20, or 0 where unused.
Three things are read instead: a constant 330 on two houses in EMS mode 0, and a
number that moved from 875 to 961 between two diagnoses at the house with an
iHomeManager. Neither fits a fixed timeout, and the second fits something that
counts. The document gives no unit for a count, so what it is stays open; a
read of the register on the SH20T twice, a minute apart, would say whether it
counts seconds.

**It answers only in External EMS mode.** Over the 76 committed dumps that read it,
13080 is 0 in 67. Seven of the other nine are houses with 13050 at 3, External EMS,
reading between 303 and 998: Omar's SH10T on P041 (922, then 998), ra1k-0's SH20T on
P071 (875, 961, 982) and code-imstillalive's SH15T and SH25T on P067 (303, 549). The
remaining two read a constant 330 in EMS mode 0 (an SH10RS on P059, jm493's SH15T on
P071). Every value lies inside the documented 0-1000 s, and none of the mode-3 values
repeats, which fits a countdown sampled at random moments better than a setting.
Whether it counts down is still what the two reads a minute apart settle
(`device-diagnosis/results/inverter/`, holding key 13079).

**A lead, not evidence about 13080**: a Sungrow Logger 1000A's own "VPP
heartbeat" counts down. An owner's history of it (#786, 2026-12-07, a
screenshot) runs from about 300 s down and is topped up again while an external
EMS writes it, and drops to 0 when the writes stop; the owner reports the
inverters fall back to self-consumption at 0. That is a Logger register, not
the inverter's. An SH10T owner on [P038](../entities/firmware-pearl-h-b001-v001-p038.md)
reports the same fallback from "External EMS" with no Logger in the path
([BiergitKraft](../entities/installation-biergitkraft.md)), which a countdown on
13080 would explain. Whether 13080 is that countdown on the inverter is still
the open question; the two reads a minute apart would answer it.

Until then nothing in the integration reads or writes it; the document lists
it as read-write.
