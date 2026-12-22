---
id: T-227
title: Empty wallbox diagnosis
status: Done
assignee:
  - '@claude'
created_date: '2026-12-21T07:20:43Z'
updated_date: '2026-12-22T07:44:55Z'
field_updated_at:
  status: '2026-12-22T07:44:55.944Z'
  assignee: '2026-12-21T07:55:03.199Z'
  content: '2026-12-22T07:44:55.944Z'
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
  - at: '2026-12-22T07:44:55Z'
    from: Verify
    status: Done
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

2026-12-22 08:44 CET: verified. Maximo101's AC22E-01 download on 0.1.87 (#786, comment 7929371173) read 178 input and 121 holding words, none unanswered, over TLS on 516 at unit 248 (.wiki/wiki/sources/ac22e01-maximo101-anon-93060401442-wallbox-tls-summary.md). The owner names the cause of the empty one: their own integration polled the wallbox beside this one. The error path itself was not hit in a real house; tests/test_diagnostics.py holds it.
<!-- SECTION:NOTES:END -->
