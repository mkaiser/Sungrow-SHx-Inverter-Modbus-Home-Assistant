---
id: T-342
title: Monthly grid import
status: Decision
assignee: []
created_date: '2026-12-30T07:53:26Z'
updated_date: '2027-01-01T08:52:07Z'
field_updated_at:
  content: '2027-01-01T08:52:07.231Z'
labels:
  - integration
  - person
milestone: m-1
dependencies: []
priority: low
ordinal: 193000
workflow_history:
  - at: '2026-12-30T07:53:26Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the integration adds monthly and yearly grid-import sensors and an import, feed-in and net cost calculation (#837).

The YAML package's monthly and yearly sensors cover PV generation and export only; import has no such registers to my knowledge, so the sensors would be derived. Home Assistant has both elsewhere: the Energy dashboard prices import and export per tariff, and utility_meter splits any counter by month and year. Options: (a) decline, with a reply pointing to those two; (b) derived import sensors only; (c) both. Reply draft to #837 owed.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 22:48 CET (issue review): #837 says there is no grid import sensor; there are two, daily_imported_energy and total_imported_energy, both with a state class. Recommended: (a), decline, with a reply naming them, the Energy dashboard's prices and the utility_meter helper. Draft in tmp/replies.md.

2027-01-01 09:52 CET: maintainer's decision: (a) decline. Recorded in doc/architecture.md (Decisions: no derived monthly or yearly counters, and no costs). The #837 reply is drafted in tmp/replies.md for the maintainer to post.
<!-- SECTION:NOTES:END -->
