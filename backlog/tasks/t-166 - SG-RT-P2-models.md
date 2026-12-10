---
id: T-166
title: SG-RT-P2 models
status: Ready
assignee: []
created_date: '2026-12-10T07:51:26Z'
labels:
  - inverter
  - agent
milestone: m-0
dependencies: []
ordinal: 51000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Name the SG-RT-P2 string inverters, so their setup is no longer refused as unrecognized.

Evidence: kev-wegn's SG15RT-P2 (#786) answers type code 0x2445 and setup refuses it (unrecognized_inverter); Sungrow's SG protocol V1.1.53, Appendix 5, lists it. The table is in .wiki/wiki/entities/device-sg-rt.md: 13 P2 codes, and four plain RT codes missing here too (SG17RT 0x2436, SG22RT 0x2438, SG23RT 0x243B, SG25RT 0x2439), each with 2 MPPTs.

Where: MODELS and MPPT_COUNTS in src/sungrow_modbus/string_inverter/registers.py, with the document named as their source; then make gen. Test: 0x2445 is a string inverter named SG15RT-P2, and every model has a tracker count. That the P2 answers the same registers is the document's word; kev-wegn offers a diagnosis.
<!-- SECTION:DESCRIPTION:END -->
