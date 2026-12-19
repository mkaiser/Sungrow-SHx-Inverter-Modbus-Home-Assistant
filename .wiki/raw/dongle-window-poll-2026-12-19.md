# The forced-charging block through a WiNet-S, read from 33207: bar12, 2026-12-19

Read only, over a VPN, 12:18-12:20 CET, the stand-in matched on both paths. bar12: SH10RT-20 (`anon-81257679535`),
P023, WiNet-S `WINET-SV200.001.00.P040`, unit 1, both paths on 502. Every holding block the integration's poll reads,
read once over the cable and once through the dongle, by its first register and length:

| Block | Dongle against the cable |
| --- | --- |
| 33207 x13 | same: 65535, 85, 1, 13, 25, 13, 50, 59, then zeros |
| 33208 x12, the poll's block before | 85, 1, then zeros; the cable 85, 1, 13, 25, 13, 50, 59, then zeros |
| 33500 x2, 33151 x8, 33179 x9, 13002 x17, 13050 x51, 33047 x2, 33149 x2, 31211, 31213, 32998 | same |
| 5000 x6, the clock | one second later |

A new entry in a development Home Assistant (2026.12.2) at the WiNet-S, the component reading from 33207: window 1
13:25-13:50, target 59 %, both as times and number and as sensors; the schedule off, every day.

The register dumps of the repository's diagnoses: 33207 answers in all 61 that answer 33208, and neither answers in
the other 23.
