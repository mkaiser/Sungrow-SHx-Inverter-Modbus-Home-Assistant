---
id: T-334
title: Split history gaps
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-29T14:31:28Z'
updated_date: '2026-12-29T14:47:34Z'
field_updated_at:
  status: '2026-12-29T14:35:47.909Z'
  content: '2026-12-29T14:47:34.683Z'
labels:
  - integration
  - agent
  - legacy-ids
milestone: m-0
dependencies: []
priority: high
ordinal: 185000
workflow_history:
  - at: '2026-12-29T14:31:28Z'
    status: WIP
  - at: '2026-12-29T14:35:47Z'
    from: WIP
    status: Verify
requires:
  - "event: an owner whose two ids took turns (Dunker88, #836) joins the gap on a release with it"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Join the hours the YAML package's older id holds inside a gap of the living series, not only those before its first hour (#836).

Where the two ids took turns, split_history.py took only the older id's hours before the living series begins; the rest stayed out, and after the join was never offered again. Nothing is deleted by it.
- Fill each gap of the living series from the older one; hours both hold stay the living series'.
- Move the sums after each gap so a counter counts on through it.
- Offer it again to an owner who confirmed the repair in 1.0.12.
- The text of the repair names the periods.

Dunker88 (#836) offers to try it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-29 15:35 CET: built in split_history.py: gaps of 24 hours and more are filled from the older id, the sums after each gap move, and an hour left out as a misread is not offered again. Tested against a real recorder with synthetic values (tests/test_split_history.py), among them the owner's pattern and a join already confirmed in 1.0.12. scripts/helpers/influx_copy.py has the same limit (one cut-off per pair) and is not changed. Left: a release, then Dunker88 (#836) tries it.

2026-12-29 15:47 CET close: committed as df7e469, the full gate green; T-335 (Daily register runs ahead) as 6ded94c. Not pushed: 82f625d, dedaf1e, ce97f54, 9a228de, 6ded94c, df7e469 and this note; the push was asked, not answered. Proposed: 1.0.13 soon, because a repair confirmed on 1.0.12 joins only part of the history. Reply drafts for #836, #832, #824 and the twelve before them are in tmp/replies.md (gitignored), the maintainer posts them. Nothing else uncommitted from this session.
<!-- SECTION:NOTES:END -->
