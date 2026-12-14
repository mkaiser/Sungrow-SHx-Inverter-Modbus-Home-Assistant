---
id: T-193
title: SG protocol V1.1.58
status: Done
assignee:
  - '@claude-t193'
created_date: '2026-12-14T09:26:27Z'
updated_date: '2026-12-14T10:01:57Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies: []
ordinal: 75000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Audit the SG map (src/sungrow_modbus/string_inverter/registers.py, from V1.1.53) against Sungrow's Communication Protocol of PV Grid-Connected String Inverters V1.1.58.

The maintainer's copy is local (Modbus_Register_Protokoll_SG_50_-110_V1.1.58_EN.pdf; never committed: Sungrow's). Read its change log V1.1.54 to V1.1.58, then the register tables and the type-code appendix against registers.py and DEVICE_TYPES. Each difference: add or correct the register (read only; writes wait for a watched write, firmware gating), or say why not. Then the version in README.md's Register documentation table, doc/architecture.md's Register sources, registers.py's docstring and document.py's SOURCE, and an ingest: a .wiki/raw/ note, its source page, the SG-RT entity and where-are-sungrows-documents (where the PDF was found).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-14 CET: audited against V1.1.58 and, found during the audit on Sungrow's info-support site, the Chinese V1.1.85 (2026-03-27). No register the map lacks except the export limit (holding 5010/5011/5015): T-197 (SG export limit read), with 5011's scale open (0.01 kW in V1.1.85 against the wiki's 866 W). 139 type codes added to MODELS and MPPT_COUNTS; 0x2C12 renamed SG100CX-JP after V1.1.85. Version named in README, architecture.md, registers.py, document.py's SOURCE; wiki: raw note, source summary, SG-RT, where-are-sungrows-documents, index, log.
<!-- SECTION:NOTES:END -->
