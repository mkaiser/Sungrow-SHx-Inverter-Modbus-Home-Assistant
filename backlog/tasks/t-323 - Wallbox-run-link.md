---
id: T-323
title: Wallbox run link
status: Ready
assignee: []
created_date: '2026-12-28T12:21:53Z'
updated_date: '2026-12-28T12:34:25Z'
field_updated_at:
  content: '2026-12-28T12:34:25.311Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A run on a wallbox entry of its own asks core for plain TCP on the wallbox's TLS port and is refused: on 1.0.10 every wallbox capability test, managed test and wallbox repair fails before its first read or write. From T-294 (Restore under closed link): write_owner built the link from the entry's tls key, which a wallbox entry does not have. Found at gerd's on 2026-12-28, confirming his wallbox repair. Released in 1.0.10; needs 1.0.11.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 13:45 CET: fixed. links.link_of is the one place setup and the runs take the link from; tests/test_wallbox_entry.py goes through core's own async_get_unit and fails on 1.0.10's code with the error the repair gave. Gate exit 0, 15320 passed, 1 skipped. Not proven on a real wallbox: with the release, gerd's repair is confirmed again (T-084 (Clean migration at gerd)).
<!-- SECTION:NOTES:END -->
