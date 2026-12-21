---
id: T-227
title: Empty wallbox diagnosis
status: Ready
assignee: []
created_date: '2026-12-21T07:20:43Z'
updated_date: '2026-12-21T07:20:58Z'
field_updated_at:
  content: '2026-12-21T07:20:58.082Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 92000
workflow_history:
  - at: '2026-12-21T07:20:43Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A wallbox diagnosis that read nothing says so instead of handing over an empty document.

Evidence: .wiki/wiki/sources/maximo101-ac22e01-empty-download-2026-12-21-summary.md. One word answered, the serial's first, which the document masks: dump.answered counted it before the mask, so NoLink was not raised (wallbox_builder, custom_components/sungrow_modbus/device_diagnosis.py).

Plan: judge the masked dump there. Keep network_names and the plausibility in the download beside the error, since both were useful here. Hold the entry's polling off for the download's read (WallboxDiagnosisRunner.async_read_document has no async_paused, the button's run has), and try once more after a pause when the link was lost. Test: a wallbox that answers 21201 and then times out.
<!-- SECTION:DESCRIPTION:END -->
