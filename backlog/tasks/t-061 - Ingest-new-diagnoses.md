---
id: T-061
title: Ingest new diagnoses
status: Recurring
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-03T14:21:16Z'
due_date: '2026-12-04'
labels:
  - diagnosis
  - agent
  - recurring
milestone: m-5
dependencies: []
ordinal: 1000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Ingest the diagnoses posted since the last check, daily after noon (skill ingest-diagnoses).

Every day after noon, read the general diagnosis thread
([#786](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786))
and any issue a diagnosis was posted to since the last check. Comments older than
the last check are done; read only what is newer. Ingest each new
diagnosis as `.wiki/schema/ingest.md` describes (raw file, source page, entity pages,
index, log), and name the contributor (without `@`) and the issue number in
the commit; a diagnosis signed `anonymous` stays unnamed. Then move the date
below on.

```bash
gh issue list -s all --search "updated:>=2026-12-03T14:17:00Z" -L 50
gh api 'repos/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/comments?since=2026-12-03T14:17:00Z&per_page=100' \
  -q '.[] | "\(.issue_url | split("/") | last) \(.user.login) \(.created_at)"'
```

Last checked **2026-12-03 14:17 UTC**: two read-only readings of Mike Grant's SH15T on P067 (#786) ingested, taken
after the owner set a forced-charging window and moved the discharge window in iSolarCloud: both land in the registers
the integration reads (evidence for T-155 (Forced-charging schedule gate)). Open for the maintainer to answer there: whether backup power staying up
during the stop was grid power, and the backup reserve (13100) that moved from 5 % to 60 % unmentioned. The owner left
the schedules set in case a later reading is wanted. Maximo101's **AC22E-01** is still not ingested: the 0.1.0a44
download carried `"diagnosis": null`; **Download diagnostics on a current version is worth asking that house for**.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-11-30 17:41 UTC: checked #786 since 2026-11-29 21:52 UTC; one download, already committed (anonymous SH15T through an iHomeManager); nothing ingested.

2026-12-01 13:12 UTC: checked issues and comments since 2026-11-30 17:41 UTC (backlog-housekeeping); nothing posted, nothing ingested.

2026-12-02 09:54 UTC: checked issues and comments since 2026-12-01 13:12 UTC; one download on #786, Mike Grant's SH15T, ingested.

2026-12-03 14:17 UTC: checked issues and comments since 2026-12-02 09:54 UTC; the maintainer's reply and Mike Grant's two read-only downloads on #786, both ingested.
<!-- SECTION:NOTES:END -->
