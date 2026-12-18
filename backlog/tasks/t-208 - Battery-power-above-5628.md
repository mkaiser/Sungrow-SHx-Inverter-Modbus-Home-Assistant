---
id: T-208
title: Battery power above 5628
status: Decision
assignee: []
created_date: '2026-12-18T22:44:18Z'
labels:
  - integration
  - agent
milestone: m-1
dependencies: []
priority: low
ordinal: 88000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the battery power controls may go above register 5628 on an SH-RT, up to its datasheet's battery power.

ceiling() in src/sungrow_modbus/battery/power.py caps the charge, discharge and forced power at 5628 (BDC rated power), as the hybrid protocol says the range is. On every SH-RT diagnosis 5628 equals the AC rating, while the SH5.0-10RT datasheet V17 allows the battery more (.wiki/wiki/sources/sh-rt-v17-and-sh8-10rs-v2-datasheets-summary.md): SH5.0RT 7500 W charge and 6000 W discharge, SH6.0RT 9000 and 7200 W, SH8.0RT and SH10RT 10600 W each way, at most 30 A. It matters only where the pack can take it: an SBR192 (9720 W) on an SH6.0RT is held to 6000 W. No diagnosis has shown a battery charging above the AC rating.

Options: 1. keep 5628 until a reading shows more, and look for one first: PV charging above the AC rating on an SH5.0RT or SH6.0RT with a pack of 160 or more, read only (recommended: the protocol document names 5628, and a write above it is untested). 2. use the datasheet's figures per model now.
<!-- SECTION:DESCRIPTION:END -->
