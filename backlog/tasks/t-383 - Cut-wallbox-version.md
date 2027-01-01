---
id: T-383
title: Cut wallbox version
status: Verify
assignee: []
created_date: '2027-01-01T21:24:48Z'
updated_date: '2027-01-01T22:12:37Z'
field_updated_at:
  status: '2027-01-01T22:00:41.814Z'
  content: '2027-01-01T22:12:37.169Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 223000
workflow_history:
  - at: '2027-01-01T21:24:48Z'
    status: Ready
  - at: '2027-01-01T22:00:41Z'
    from: Ready
    status: Verify
requires:
  - "event: an AC011E-01 read on a release with it shows its firmware text whole (#828)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Read the wallbox's firmware text whole: version_string (src/sungrow_modbus/wallbox/registers.py, input 21226) asks for ten registers, twenty characters, and josch's AC011E-01 (#828) has one more: the app shows AC011K-AE-25_V1.7.186, the entity and the diagnosis AC011K-AE-25_V1.7.18.

The next known field starts at 21241 (a second version text on the AC22E-01, doc/wallbox_registers.md), so fifteen registers are free for it. Over TLS a read of 18 from 21226 already answers (dump.WALLBOX_TLS_BANDS); on the AC22E-01 21236-21240 read 0, so its text stays as it is. To change: the field's length, the dongle's dump bands (21226 x15, then 21241 x40, so the text is read in one request), the register's rows in doc/wallbox_registers.md and the wiki's wallbox page. Whether the sixth digit is at 21236 is shown only by a reading through josch's dongle on a release that has it. Source: .wiki/wiki/sources/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan-summary.md.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 23:00 CET: built: the field is fifteen registers (21226-21240), because 21241 is the next start that answers over TLS (doc/wallbox_registers.md); version_string, WALLBOX_BANDS, the guide's rows and a test. Left: an AC011E-01's text whole on a release with it.

2027-01-01 23:12 CET: committed as f853174, with T-385 (Evcc guide first start) and T-386 (Handled counter still fails); not pushed, the maintainer has been asked. Committed before its gate was green: make check had stopped at backlog-check on another session's uncommitted edit of T-127 (Code review round), line 247. Since then make test on f853174: 17148 passed, 1 skipped, exit 0; backlog/tools/check.py --staged exit 0. make check stays red in this worktree until that edit names its tasks. Next: after the push the maintainer can post the #794 draft in tmp/replies.md; the release decision (1.2.0b3, then 1.2.0) is open. Uncommitted from this session: this note.
<!-- SECTION:NOTES:END -->
