---
id: T-257
title: Gated probes in diagnostics
status: Ready
assignee: []
created_date: '2026-12-24T12:07:30Z'
labels:
  - diagnosis
  - agent
  - firmware
milestone: m-0
dependencies: []
priority: medium
ordinal: 117000
workflow_history:
  - at: '2026-12-24T12:07:30Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Leave out the document's firmware probes at 13250 where the firmware is known not to answer them (ABSENT_ON_FIRMWARE: 51.05, 95.01), so Download diagnostics no longer interrupts polling behind a proxy.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-24 13:07 CET. Filed from #813 (Dunker88, SH10RT-V112 on 51.05 with 1.0.5, whose setup now works): each of two Download diagnostics ran the proxy into two 10 s timeouts and cost the next poll ('No register block answered', recovered 5 s later). Traced: document_probes.PROBES holds reg(13250) and async_probe_words (src/sungrow_modbus/diagnosis.py) asks it without looking at ABSENT_ON_FIRMWARE; FIRMWARE_STRINGS and dump.py's 13200/13250 blocks ask the same area, so check those too. The document should say the probe was left out and why, not 'no answer'. Also from the owner, not traced: three reads without an answer during setup, about 20 s each, evcc missed one read. The owner offers to test and to send a debug log.
<!-- SECTION:NOTES:END -->
