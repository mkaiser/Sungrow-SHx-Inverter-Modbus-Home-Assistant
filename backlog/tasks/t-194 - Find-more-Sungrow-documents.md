---
id: T-194
title: Find more Sungrow documents
status: Ready
assignee: []
created_date: '2026-12-14T09:26:27Z'
labels:
  - docs
  - agent
milestone: m-4
dependencies: []
ordinal: 76000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Search the internet for Sungrow protocol documents, manuals and datasheets newer than, or missing from, the wiki's where-are-sungrows-documents page, and save each to the manuals bind mount (tmp/manuals/, the host's ~/sungrow-manuals; never committed).

Wanted first: hybrid protocol V1.1.16 itself and anything past V1.1.17; SG past V1.1.58; iHomeManager past V1.0.2; Logger past AW0 1.0.2.9 and 1.0.2.7; any wallbox protocol (AC011E-01 V1.0.16 is named but not public); SBH/SBR battery and EnergyBridge (EB80S) point tables; WiNet-S/S2 documents. File names keep Sungrow's own (TI_yyyymmdd_...). Each find: a row in where-are-sungrows-documents (where, how read) and, for a register document, a follow-up task to audit the map against it. Note: tmp/manuals/ is empty in the container today; the maintainer's copies sit in ~/.claude/sungrow/manuals/ (the host's ~/.claude bind). First step: ask the maintainer whether to move them into the manuals mount.
<!-- SECTION:DESCRIPTION:END -->
