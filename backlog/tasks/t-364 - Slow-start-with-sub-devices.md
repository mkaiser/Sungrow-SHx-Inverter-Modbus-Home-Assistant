---
id: T-364
title: Slow start with sub-devices
status: Verify
assignee: []
created_date: '2026-12-31T22:52:19Z'
updated_date: '2027-01-01T21:32:20Z'
field_updated_at:
  status: '2027-01-01T15:59:26.243Z'
  content: '2027-01-01T21:32:20.367Z'
labels:
  - integration
  - person
milestone: m-0
dependencies: []
priority: high
ordinal: 213000
workflow_history:
  - at: '2026-12-31T22:52:20Z'
    status: Event
  - at: '2027-01-01T15:59:26Z'
    from: Event
    status: Verify
requires:
  - 'event: josch88 reports the start time on 1.2.0b1 or later (#828)'
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Discussion #828 (josch88): starting took about 5 s, and 31 s on 1.1.0. Cause found by test: silent_units.skipped forgave every unit a device kind may be at once the entry had one of that kind, and T-349 (Dongle unit sweep) widened that to units 2 to 10, so each empty unit behind a dongle was asked twice, with its timeout, at every start. Now only for a device that was not found on the units that answer (silent_units.missed). Done when: josch88 reports the start time on 1.2.0b1 or later.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 00:06 CET (save): 1.2.0b1 is prepared and committed (983e2bd; gate green with 16316 passed, hassfest clean, wheel built), not tagged and not pushed: 13 commits wait for the maintainer's go, 2f195c9 of them another session's. The fix is 9de4dc8; shown in tests/test_silent_units.py, which fails on the old code, not at josch88's house. The reply for #828 is drafted, to post once the beta is out.

2027-01-01 02:12 CET (save): pushed with v1.2.0b1 on the maintainer's go, CI on main green; release run 53064216508 is 'waiting ' (the pypi approval is the maintainer's). Next: once it is published, the maintainer posts the reply in tmp/replies.md, then the owner's answer.

2027-01-01 22:32 CET: josch88's diagnosis ingested, on 1.1.0, three devices behind the WiNet-S (units 1, 2, 3). The revised #828 reply asks for the second start's time on 1.2.0b2.
<!-- SECTION:NOTES:END -->
