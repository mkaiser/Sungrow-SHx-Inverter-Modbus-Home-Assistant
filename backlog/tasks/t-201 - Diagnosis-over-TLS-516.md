---
id: T-201
title: Diagnosis over TLS 516
status: Ready
assignee: []
created_date: '2026-12-18T14:47:42Z'
updated_date: '2026-12-18T19:30:27Z'
labels:
  - diagnosis
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 82000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let the standalone diagnosis read an inverter inside TLS on 516 where 502 found nothing, as the integration now does (T-189 (Inverter over TLS 516)): every connection it opens to an inverter is plain Modbus TCP today (probe.py, blocks.py, sungrow_capability_test.py, string_inverter_direct.py, sungrow_diagnosis.py's transport check), so a tls flag has to reach each, the capability test's restore path included. Until then it tells the owner to switch 502 on.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-18 20:28 CET (save): no code yet. Running, read-only: bar12's WiNet-S (.23, unit 1) over TLS 516, then 502, poll blocks and dump compared (.testdata/tls516/compare.py 192.168.178.23 anon-81257679535 with src/ on Python's path; log run.log, results 516.json and 502.json beside it, all untracked). So far: the inverter answers unit 1 on 516, 34 of 39 poll blocks ok, 5 refused; whether 502 refuses the same five is not yet known. The bar12 tunnel is up in the container (wireguard-tools installed by hand: the rebuilt container lacked it): take it down when the run ends (sudo ~/.claude/sungrow/vpn.sh down). Next: the comparison into .wiki/raw and the WiNet-S page, T-189 (Inverter over TLS 516) noted; then the tls flag through the diagnosis with simulator tests (a drop mid-restore included), a read-only diagnosis over 516 at bar12 and gerd; the capability test over 516 at bar12 only after the maintainer's go.

2026-12-18 20:31 CET: measured at bar12, read only: the inverter answers unit 1 inside TLS on 516 exactly as on 502 (34 of 39 poll blocks, the same five refused, the same 1070 dump addresses, no first-register rule; .wiki/raw/bar12-tls-516-inverter-2026-12-18.md). So the inverter's dump bands and block plan serve 516 as they are; only the link changes. Tunnel down. Next: the tls flag through the diagnosis with simulator tests (a drop mid-restore included), then a read-only diagnosis over 516 at bar12 and gerd; the capability test over 516 only after the maintainer's go.
<!-- SECTION:NOTES:END -->
