---
id: T-189
title: Inverter over TLS 516
status: Verify
assignee: []
created_date: '2026-12-13T20:11:18Z'
updated_date: '2026-12-18T22:17:00Z'
labels:
  - diagnosis
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 71000
requires:
  - "hands: a house whose WiNet-S has 502 off sets the integration up over 516"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
See the integration set up over TLS on 516 at a house whose WiNet-S has port 502 off.

A WiNet-S2 can come with port 502 off and only 516 (Modbus inside TLS) on: s-hamann's SH20T did (#786, .wiki/wiki/sources/sh20t-b000v000p071-3p-anonymous-anon-313924-battery-sbh100-winet-lan-summary.md). The diagnosis and the integration read an inverter over plain TCP only; the owner had to turn 502 on. The wallbox is already read over TLS on 516 (unit 248; src/sungrow_modbus/dump.py WALLBOX_TLS_BANDS, .wiki/wiki/entities/device-winet-s.md, Port 516: one Sungrow certificate on every unit, so verifying it gains nothing). Wanted: the diagnosis and the config flow try 516 with TLS for the inverter (unit 1) where 502 does not answer, and say so. Open: whether the inverter answers at unit 1 on 516 at all, and which registers TLS's first-register rule refuses there; needs a reading from a house with 516 on (s-hamann could switch 502 off for a run).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-18 CET: the integration reads an inverter inside TLS on 516: links.link_params for every kind, the entry's tls honoured (__init__._link_params), the config flow probes an inverter over TLS on 516 after the wallbox (typed address, other-ports fallback, the network search where no wallbox and no plain port answered), and an inverter endpoint's tls follows its port so moves and Reconfigure carry it. Tests: tests/test_address_alone.py, tests/test_config_flow_search.py. The standalone diagnosis now says where the inverter is and to switch 502 on; reading it there is T-201 (Diagnosis over TLS 516). Docs: doc/architecture.md, the WiNet-S wiki page. Unverified: whether a WiNet-S's inverter answers unit 1 on 516 for every block the integration polls. Next: a house with 502 off sets it up.

2026-12-18 20:31 CET: the open question is answered at bar12 (SH10RT-20, WiNet-S, read only): unit 1 on 516 answers every block the integration polls that 502 answers, and refuses the same five (.wiki/raw/bar12-tls-516-inverter-2026-12-18.md). Still unverified: the config flow itself at a house with 502 off, and writes over 516.

2026-12-18 21:15 CET: writes over 516 work at bar12: 13017 written and restored inside TLS, confirmed over the cable (T-201 (Diagnosis over TLS 516)). Still unverified: the config flow at a house with 502 off.
<!-- SECTION:NOTES:END -->
