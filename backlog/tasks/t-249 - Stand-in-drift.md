---
id: T-249
title: Stand-in drift
status: Ready
assignee: []
created_date: '2026-12-22T14:51:55Z'
updated_date: '2026-12-22T14:58:50Z'
field_updated_at:
  content: '2026-12-22T14:58:50.912Z'
labels:
  - diagnosis
  - agent
  - privacy
milestone: m-0
dependencies: []
priority: medium
ordinal: 111000
workflow_history:
  - at: '2026-12-22T14:51:56Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find why one SH6.0RS (adelin's, P070, through a WiNet-S) got different stand-ins for its own, its dongle's and its three packs' serials in two Home Assistant diagnostics downloads a day apart, and make one device keep one stand-in.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-22 16:10 CET: evidence. device-diagnosis/results/inverter/sh60rs-b000v001p070-1p-adelin-anon-52487650120-battery-sungrow-winet-lan.json (read 2026-12-21 08:15 UTC) and ...-anon-71313193521-... (2026-12-22 09:21 UTC) are one device: same firmware, battery firmware, owner's answers, reverse DNS label, and the second carries the first's capability-test run (2026-12-21 08:21 UTC) as run 0, so it is the same config entry. Every stand-in differs: the inverter's (device and mDNS 'inverter' TXT), the WiNet-S board's and all three SBS050 packs' (mDNS battery1-3). The committed first file is byte-identical to its attachment (cmp). stand_in (src/sungrow_modbus/document_privacy.py) is a bare sha256 of the serial, unchanged since d350da5 (2026-12-19); network_names._stand_ins and anonymised call it. Between the readings 0.1.86-0.1.88 and 1.0.0 were released; none of the commits since 2026-12-20 on document_sections, network_names, document_privacy, model, diagnosis_document, diagnostics or device_diagnosis obviously touch the hashing. Since the mDNS TXT serials changed as well, the input strings are the suspect, not one register read. Next: ask the owner which integration version each download came from; reproduce with a fixed serial through both versions' diagnostics path.

2026-12-22 16:30 CET: consequence: make gen counts adelin's one inverter twice in device-diagnosis/devices-wanted.md (51 inverters, 46 hybrids, 15 through a proxy, 24 capability tests, each one too many) and in doc/compatibility.md. Left as generated; it corrects itself once the stand-ins agree or the generator can tell.
<!-- SECTION:NOTES:END -->
