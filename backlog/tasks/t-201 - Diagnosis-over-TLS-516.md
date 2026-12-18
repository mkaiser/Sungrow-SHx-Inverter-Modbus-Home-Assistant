---
id: T-201
title: Diagnosis over TLS 516
status: Ready
assignee: []
created_date: '2026-12-18T14:47:42Z'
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
