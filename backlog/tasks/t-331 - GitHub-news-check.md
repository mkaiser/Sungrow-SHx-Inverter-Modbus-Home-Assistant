---
id: T-331
title: GitHub news check
status: Recurring
assignee: []
created_date: '2026-12-29T07:17:53Z'
updated_date: '2026-12-30T12:08:17Z'
field_updated_at:
  content: '2026-12-30T12:08:17.548Z'
labels:
  - tooling
  - agent
  - recurring
milestone: m-5
dependencies: []
ordinal: 182000
workflow_history:
  - at: '2026-12-29T07:17:53Z'
    status: Ready
requires:
  - 'event: the maintainer asks, or a release is next'
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Read what is new in the issues, pull requests and discussions, and report what needs the maintainer (skill check-github): when the maintainer asks, and before a release.

Last checked **2026-12-30 12:07 UTC**.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-29 08:18 CET: created with the skill check-github, on the maintainer's request. First check covered 2026-12-28 12:00 to 2026-12-29 07:15 UTC: a second diagnosis by ScotchlineHome (#786, SH5K-30, an extended test) to ingest beside bigz2012's; #826 (Korsberg) confirmed on 1.0.11; #828 (josch88) lacks the wallbox controls on P023.

2026-12-29 09:38 CET: nothing new since 07:15 UTC: no issue, pull request, discussion or comment, and no open pull request.

2026-12-29 15:30 CET: from 08:37 to 14:24 UTC: #836 (Dunker88, new): the join of split history leaves out the hours that fall into a gap of the living series, confirmed in split_history.py; #832 (musialczyk): the daily import follows on 1.0.12, the daily export creeps up at night while its total stands and then stands still; #824 (jpwenzel): solved by the newest version. No pull request, no discussion. Drafts in tmp/replies.md.

2026-12-30 12:07 UTC: checked before beta 1.0.13b2. New diagnoses in #786 (tborne67 SH10RT P?, electric-node SH5K, drsamasrd 2x SH6.0RT master/slave, PVSonnenfreund 2x S1600S) for T-061 (Ingest new diagnoses); PVSonnenfreund's S1600S register overview in discussion #773 (credit as PVSonnenfreund); #838 a second owner with the same repair (T-341 (Site totals statistics)); #828 josch88's AC011E refuses 516 at its own address, so no wallbox entry and no managed test for P023 (T-003 (Finish wallbox control)), reply drafted. No fix reported failing.
<!-- SECTION:NOTES:END -->
