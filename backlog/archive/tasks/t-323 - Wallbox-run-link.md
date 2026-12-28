---
id: T-323
title: Wallbox run link
status: Done
assignee: []
created_date: '2026-12-28T12:21:53Z'
updated_date: '2026-12-28T16:19:06Z'
field_updated_at:
  content: '2026-12-28T16:19:06.162Z'
  status: '2026-12-28T16:19:06.162Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 178000
workflow_history:
  - at: '2026-12-28T12:21:53Z'
    status: Ready
  - at: '2026-12-28T16:19:06Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A run on a wallbox entry of its own asks core for plain TCP on the wallbox's TLS port and is refused: on 1.0.10 every wallbox capability test, managed test and wallbox repair fails before its first read or write. From T-294 (Restore under closed link): write_owner built the link from the entry's tls key, which a wallbox entry does not have. Found at gerd's on 2026-12-28, confirming his wallbox repair. Released in 1.0.10; needs 1.0.11.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 13:36 CET: fixed. links.link_of is the one place setup and the runs take the link from; tests/test_wallbox_entry.py goes through core's own async_get_unit and fails on 1.0.10's code with the error the repair gave. Gate exit 0, 15320 passed, 1 skipped. Not proven on a real wallbox: with the release, gerd's repair is confirmed again (T-084 (Clean migration at gerd)).

2026-12-28 13:38 CET: committed as 186064d, not pushed. Next: the maintainer decides on 1.0.11 (with T-229 (Stuck daily counters), and whether T-324 (Auto repeat without end) goes in); skill release, every push and tag asked.

2026-12-28 13:44 CET: the maintainer: 1.0.11 also takes T-324 (Auto repeat without end) and T-325 (Auto repeat switch), the switch on by default; and before the release, check issues and pull requests again for new entries.

2026-12-28 14:21 CET: issues and pull requests checked up to 13:15 UTC: no new entry, only the maintainer's own replies (#786, #813, #815, #816), which promise 1.0.11 for about 15:15 CET. Next: commit T-324 (Auto repeat without end) and T-325 (Auto repeat switch), show the commits and the release note (/tmp/release-1.0.11.txt), ask before push and tag.

2026-12-28 14:43 CET: 1.0.11 pushed and tagged with the maintainer's yes (313600f, gate exit 0, hassfest clean). Release run 52306460489 stops at the pypi review, link given to the maintainer. Next: once approved, make pin-check and the GitHub release; then the wallbox repair at gerd's, with the maintainer's leave (T-084 (Clean migration at gerd)).

2026-12-28 15:06 CET: 1.0.11 is on PyPI and GitHub, pin-check and CI green. Left: gerd's wallbox repair confirmed on 1.0.11, with the maintainer's leave.

2026-12-28 17:19 CET: proven on a real wallbox: gerd's installation updated to 1.0.11 and restarted, no entity lost or unavailable, the wallbox repair confirmed once, closed, no wallbox setting changed. It ran the link that failed on 1.0.10; a full wallbox capability test on 1.0.11 has not been run there.
<!-- SECTION:NOTES:END -->
