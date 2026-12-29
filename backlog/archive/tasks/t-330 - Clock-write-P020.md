---
id: T-330
title: Clock write P020
status: Done
assignee: []
created_date: '2026-12-28T22:26:25Z'
updated_date: '2026-12-29T00:15:53Z'
field_updated_at:
  content: '2026-12-29T00:13:43.382Z'
  status: '2026-12-29T00:15:53.566Z'
labels:
  - capability-test
  - agent-live
  - firmware
milestone: m-0
dependencies: []
priority: medium
ordinal: 182000
workflow_history:
  - at: '2026-12-28T22:26:25Z'
    status: Ready
  - at: '2026-12-29T00:15:53Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Watch the inverter's clock (5000-5005) being set on the maintainer's SH10RT (P020) and record the result. On a pass: a raw note in .wiki/raw/ whose name says inverter-clock, the wiki pages, P020 in CONFIRMED_ON_FIRMWARE[CLOCK_CONTROL] with WATCHED_IN_RAW_NOTES in tests/test_pv_generation_cut.py, make gen, the gate.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 23:26 CET: the maintainer gave leave for the clock check alone on their SH10RT. Read-only over the LAN port: the clock is 1.1 s behind and runs steadily, the capability is detected. Rehearsed: the midnight guard refused the write. Running: a background job of this session waits until 2026-12-29 01:10 CET, then runs tmp/clock-2026-12-29/run.py (log: run.log beside it; gitignored). If the session died before, nothing was written; run it again with python tmp/clock-2026-12-29/run.py after 01:00 CET. If snapshot.json is left there, the clock may be a minute off: restore by its offset first. Next: record the result, then ask about pushing edaf61b, 23afb0a, c8b124d, 1d5a4b0.

2026-12-29 00:26 CET: the clock check still waits for 01:10 CET in this session's background job. Seven commits (edaf61b to 59966fc) wait for the maintainer's push, to be asked after its result.

2026-12-29 01:02 CET: the clock check still waits for 01:10 CET in this session's background job (log: tmp/clock-2026-12-29/run.log); no tunnel is up. Nine commits (edaf61b to T-040 (Wallbox unit identity)) wait for the maintainer's push, to be asked after its result.

2026-12-29 01:20 CET: passed. The check ran at 01:10:27 CET: set 60 s ahead, moved 59.4 s, ran on for 12 s, back at its offset within 0.2 s; no snapshot left. P020 is in CONFIRMED_ON_FIRMWARE[CLOCK_CONTROL]; note .wiki/raw/mkaiser-inverter-clock-2026-12-29.md. Other firmware is named as awaiting the test only while the clock's permission is on. Not tried: other firmware, a WiNet-S, the button itself in Home Assistant.
<!-- SECTION:NOTES:END -->
