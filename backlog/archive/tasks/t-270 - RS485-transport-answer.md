---
id: T-270
title: RS485 transport answer
status: Done
assignee: []
created_date: '2026-12-26T14:17:26Z'
updated_date: '2026-12-26T15:43:37Z'
field_updated_at:
  status: '2026-12-26T15:43:37.692Z'
  content: '2026-12-26T15:43:37.692Z'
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
  - at: '2026-12-26T15:43:37Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Offer the diagnosis's transport question an answer for the inverter's RS485 port (a Modbus RTU gateway or server), and name it in the document and its file name instead of direct-lan.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-26 15:20 CET: an SH15T owner reading through a Modbus server on the inverter's RS485 port found no dropdown entry that fits and answered unsure (#786, .wiki/wiki/sources/sh15t-3p-anonymous-anon-15095347842-battery-sbh100-meter-direct-lan-summary.md). 6100 answers over RS485 as over the LAN port, so the measured verdict reads direct-lan, as at oliver-graf and icefest. Where: src/sungrow_modbus/document_transport.py (TRANSPORT_CLAIMS, REPORTED_TRANSPORTS: a key, e.g. rs485, its sentence and file-name word), the diagnosis's menu and the integration's translated options, generate_compatibility.py's grouping, the committed file names (only for documents whose owner said RS485; none did yet). The measured word stays direct-lan, since the measurement cannot tell the two apart.

2026-12-26 16:45 CET: built. New transport key rs485 (document_transport.TRANSPORT_CLAIMS, REPORTED_TRANSPORTS: verdict 'direct to the inverter's RS485 port, through a Modbus gateway', table RS485, file-name word rs485), offered by the diagnosis's menu (probe_asking.TRANSPORT_MENU) and the integration's selector (strings.json, german_texts.json), named in generate_devices_wanted and reference.md, the run-diagnosis skill. It reads as direct, so it agrees with 6100 (tests/test_diagnosis_document_label.py). No committed document said RS485, so no file is renamed. Ships with 1.0.9: the script's menu needs the library's key.

2026-12-26 16:50 CET: uncommitted; running make quick + pytest (/tmp/quick271.log, /tmp/pytest271.log). On green: commit T-267 (Reset logged as error) with doc/integration_help.md and its task; T-270 (RS485 transport answer) with document_transport.py, probe_asking.py, strings.json, translations, german_texts.json, generate_devices_wanted.py, reference.md, run-diagnosis SKILL.md, text_translation_review.md, test_diagnosis_document_label.py, transport-detection.md, the archived task. Not pushed; c72e1b4 also waits for the push OK.
<!-- SECTION:NOTES:END -->
