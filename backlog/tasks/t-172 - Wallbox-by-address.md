---
id: T-172
title: Wallbox by address
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-10T13:47:33Z'
updated_date: '2026-12-21T11:12:54Z'
field_updated_at:
  content: '2026-12-21T11:12:54.077Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 57000
requires:
  - "event: Omar points the wallbox entry at its LAN address on the next release"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let a wallbox be added and moved by its typed address, and name a dead link instead of blaming its serial.

Evidence: Omar, #786, 2026-12-09: the entry retried with "the wallbox serial did not read" over a dropping WLAN link, and typing the wallbox's LAN address found nothing, because the form asked only for an inverter and unit 247.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-10: built. The address form asks for a wallbox on 516 (first where 516 is typed, else where nothing else answered); Reconfigure moves a wallbox's entry where its serial answers; a typed address is kept (`host_typed`), so an announcement of the other interface does not move it back. Setup retries a lost serial read once, then fails with the link's own error and reads nothing else. Tests: tests/test_wallbox_by_address.py, tests/test_wallbox_entry.py. Live verification: Omar's wallbox, if port 516 answers at its LAN address.

2026-12-10 15:50 CET: committed as ffb0d0e, not pushed; gate green on this change alone (11539 passed). The maintainer answered Omar on #786 at 15:48 CET and announced the release. Next, once it is out: Omar types the wallbox's LAN address. If that fails, whether port 516 answers there at all is the question; the search already asked 516 and did not find it.

2026-12-21 CET: Omar reports the LAN address now turns up in the search now and then; the diagnosis was read at the WLAN's. Announcements of both addresses move the entry (T-234 (Wallbox address flipping)). The reply asks for the LAN address in Reconfigure.
<!-- SECTION:NOTES:END -->
