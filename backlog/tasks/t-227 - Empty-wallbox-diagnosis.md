---
id: T-227
title: Empty wallbox diagnosis
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-21T07:20:43Z'
updated_date: '2026-12-21T08:15:50Z'
field_updated_at:
  status: '2026-12-21T08:15:50.955Z'
  assignee: '2026-12-21T07:55:03.199Z'
  content: '2026-12-21T08:15:50.955Z'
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
  - at: '2026-12-21T07:55:03Z'
    from: Ready
    status: WIP
  - at: '2026-12-21T08:15:50Z'
    from: WIP
    status: Verify
requires:
  - "event: Maximo101, or another wallbox beside an iHomeManager, runs the diagnosis on a released version"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A wallbox diagnosis that read nothing says so instead of handing over an empty document.

Evidence: .wiki/wiki/sources/maximo101-ac22e01-empty-download-2026-12-21-summary.md. One word answered, the serial's first, which the document masks: dump.answered counted it before the mask, so NoLink was not raised (wallbox_builder, custom_components/sungrow_modbus/device_diagnosis.py).

Plan: judge the masked dump there. Keep network_names and the plausibility in the download beside the error, since both were useful here. Hold the entry's polling off for the download's read (WallboxDiagnosisRunner.async_read_document has no async_paused, the button's run has), and try once more after a pause when the link was lost. Test: a wallbox that answers 21201 and then times out.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 09:17 CET: built. Answered words are counted after the mask; the download holds the polling off while it reads, and an error comes with the kept checks and the network records. The second try after a pause was left out: a lost link needs about 90 s of quiet, longer than a download should take, so the error says to try Diagnosis: start again. Test: tests/test_diagnostics.py. Full gate green. Committed, not pushed. The reply to Maximo101 is drafted in tmp/replies.md.
<!-- SECTION:NOTES:END -->
