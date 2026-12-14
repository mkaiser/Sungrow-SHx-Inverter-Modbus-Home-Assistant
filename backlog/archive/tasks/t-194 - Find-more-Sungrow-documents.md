---
id: T-194
title: Find more Sungrow documents
status: Done
assignee: []
created_date: '2026-12-14T09:26:27Z'
updated_date: '2026-12-14T10:46:14Z'
labels:
  - docs
  - agent
milestone: m-4
dependencies: []
ordinal: 76000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Search the internet for Sungrow protocol documents, manuals and datasheets newer than, or missing from, the wiki's where-are-sungrows-documents page, and save each to the maintainer's common documents folder, ~/.claude/sungrow/manuals/ (the host's ~/.claude bind; never committed, never a copy in the repository).

Wanted first: hybrid protocol V1.1.16 itself and anything past V1.1.17; SG past V1.1.58; iHomeManager past V1.0.2; Logger past AW0 1.0.2.9 and 1.0.2.7; any wallbox protocol (AC011E-01 V1.0.16 is named but not public); SBH/SBR battery and EnergyBridge (EB80S) point tables; WiNet-S/S2 documents. File names keep Sungrow's own (TI_yyyymmdd_...). Each find: a row in where-are-sungrows-documents (where, how read) and, for a register document, a follow-up task to audit the map against it. Also wanted locally, though already read: hybrid V1.1.4 (#795), SG V1.1.2, the Logger 1.0.2.5 PDF.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-14 10:50 CET: the maintainer chose ~/.claude/sungrow/manuals/ as the one documents folder. The five wallbox PDFs moved there from tmp/wallbox-sources/ (cmp-verified); the tmp/manuals/ bind left .devcontainer/devcontainer.json; the wiki page and log name the new folder. Next: the search.

2026-12-14 11:35 CET: searched (hybrid, SG, iHM, Logger, wallbox, SBH/SBR, EnergyBridge, WiNet-S): no newer register document is public, so no audit task. Saved to ~/.claude/sungrow/manuals/: WiNet-S/S2 safety manual Ver11-202506, iHomeManager datasheet V5, SH8.0-10RS manual Ver14, SH5-25T manual Ver17, Combined Energy's integration guide V2.2. Wiki: where-are-sungrows-documents (rows, searches that found nothing), device-winet-s (port matrix, certificates), log. Left for the maintainer: support.sungrowpower.com lists the hybrid protocol as Ver11, updated 2026-11-05; the portal renders only in a browser (its API was not to be called by script). Open it, and if its cover is past V1.1.17, save it to the manuals folder; an agent then adds its row and an audit task. Then Done.

2026-12-14 CET: the maintainer read the portal's hybrid protocol: V1.1.17, identical to the copy held (cmp); the version-less download deleted. Naming rule (cover's TI_<date>_<title>_<version>_<lang>) in where-are-sungrows-documents and T-195 (Sungrow documents check).
<!-- SECTION:NOTES:END -->
