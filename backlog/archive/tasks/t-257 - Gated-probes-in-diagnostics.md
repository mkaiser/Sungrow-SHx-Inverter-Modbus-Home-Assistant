---
id: T-257
title: Gated probes in diagnostics
status: Done
assignee:
  - '@claude'
created_date: '2026-12-24T12:07:30Z'
updated_date: '2026-12-29T08:49:49Z'
field_updated_at:
  status: '2026-12-29T08:49:49.016Z'
  assignee: '2026-12-24T12:28:27.843Z'
  content: '2026-12-29T08:49:49.016Z'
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
  - at: '2026-12-24T12:28:27Z'
    from: Ready
    status: WIP
  - at: '2026-12-24T12:46:53Z'
    from: WIP
    status: Verify
  - at: '2026-12-29T08:49:49Z'
    from: Verify
    status: Done
requires:
  - 'event: the reporter of #813 downloads the diagnostics on a release with it, and the polling carries on'
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Leave out the document's firmware probes at 13250 where the firmware is known not to answer them (ABSENT_ON_FIRMWARE: 51.05, 95.01), so Download diagnostics no longer interrupts polling behind a proxy.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-24 13:07 CET. Filed from #813 (Dunker88, SH10RT-V112 on 51.05 with 1.0.5, whose setup now works): each of two Download diagnostics ran the proxy into two 10 s timeouts and cost the next poll ('No register block answered', recovered 5 s later). Traced: document_probes.PROBES holds reg(13250) and async_probe_words (src/sungrow_modbus/diagnosis.py) asks it without looking at ABSENT_ON_FIRMWARE; FIRMWARE_STRINGS and dump.py's 13200/13250 blocks ask the same area, so check those too. The document should say the probe was left out and why, not 'no answer'. Also from the owner, not traced: three reads without an answer during setup, about 20 s each, evcc missed one read. The owner offers to test and to send a debug log.

2026-12-24 13:46 CET. The probes leave 13250 out on firmware in ABSENT_ON_FIRMWARE (document_probes.probes_without), so its absence in a document means it was not asked. The terminal diagnosis and the raw dump still ask it: an owner starts those on purpose, and a new reading would show if the firmware changed. Not traced: the three unanswered reads of about 20 s at setup the reporter saw.

2026-12-24 13:52 CET. Committed locally as 883156e. Not pushed. The first full gate had 2 failures (tests/test_energy_ceiling.py naming the old component), fixed; the full make check on the committed tree is running (/tmp/check-4.log, last line 'exit N'). Next: read it, then ask the maintainer about pushing and a release.

2026-12-24 14:21 CET. Full make check green on the committed tree (6c6d782, 14265 passed). Eight commits unpushed on main; the maintainer was asked to push and release them as 1.0.6, no answer yet. Release notes must say: the energy counters moved from the slowest to the medium polling group. Not run on a real inverter yet.

2026-12-24 15:51 CET. Pushed and tagged v1.0.6 (0d87b62) on the maintainer's go; the release run 51605660738 was still building at this note (it waits 11 min before the GitHub release). Next: gh run view 51605660738, make pin-check, then confirm the release to the maintainer.

2026-12-24 15:51 CET. 1.0.6 is out: PyPI and the GitHub release, pin-check green. Reply drafts in tmp/replies.md, not posted.

2026-12-29 09:50 CET: proven: the reporter of #813 checked 1.0.9 and 1.0.11 on 51.05 behind the proxy: four downloads of the diagnostics without a timeout or a gap in the polling, setup in 0.4 to 4.7 s, no unanswered reads. Archived.
<!-- SECTION:NOTES:END -->
