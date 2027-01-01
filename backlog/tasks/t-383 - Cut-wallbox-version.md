---
id: T-383
title: Cut wallbox version
status: Ready
assignee: []
created_date: '2027-01-01T21:24:48Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 223000
workflow_history:
  - at: '2027-01-01T21:24:48Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Read the wallbox's firmware text whole: version_string (src/sungrow_modbus/wallbox/registers.py, input 21226) asks for ten registers, twenty characters, and josch's AC011E-01 (#828) has one more: the app shows AC011K-AE-25_V1.7.186, the entity and the diagnosis AC011K-AE-25_V1.7.18.

The next known field starts at 21241 (a second version text on the AC22E-01, doc/wallbox_registers.md), so fifteen registers are free for it. Over TLS a read of 18 from 21226 already answers (dump.WALLBOX_TLS_BANDS); on the AC22E-01 21236-21240 read 0, so its text stays as it is. To change: the field's length, the dongle's dump bands (21226 x15, then 21241 x40, so the text is read in one request), the register's rows in doc/wallbox_registers.md and the wiki's wallbox page. Whether the sixth digit is at 21236 is shown only by a reading through josch's dongle on a release that has it. Source: .wiki/wiki/sources/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan-summary.md.
<!-- SECTION:DESCRIPTION:END -->
