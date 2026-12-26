---
id: T-270
title: RS485 transport answer
status: Ready
assignee: []
created_date: '2026-12-26T14:17:26Z'
labels:
  - diagnosis
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 127000
workflow_history:
  - at: '2026-12-26T14:17:26Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Offer the diagnosis's transport question an answer for the inverter's RS485 port (a Modbus RTU gateway or server), and name it in the document and its file name instead of direct-lan.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-26 15:20 CET: an SH15T owner reading through a Modbus server on the inverter's RS485 port found no dropdown entry that fits and answered unsure (#786, .wiki/wiki/sources/sh15t-3p-anonymous-anon-15095347842-battery-sbh100-meter-direct-lan-summary.md). 6100 answers over RS485 as over the LAN port, so the measured verdict reads direct-lan, as at oliver-graf and icefest. Where: src/sungrow_modbus/document_transport.py (TRANSPORT_CLAIMS, REPORTED_TRANSPORTS: a key, e.g. rs485, its sentence and file-name word), the diagnosis's menu and the integration's translated options, generate_compatibility.py's grouping, the committed file names (only for documents whose owner said RS485; none did yet). The measured word stays direct-lan, since the measurement cannot tell the two apart.
<!-- SECTION:NOTES:END -->
