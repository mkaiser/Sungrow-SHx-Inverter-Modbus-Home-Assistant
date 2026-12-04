---
id: T-061
title: Ingest new diagnoses
status: Recurring
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-04T22:29:43Z'
due_date: '2026-12-05'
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
gh issue list -s all --search "updated:>=2026-12-04T22:29:00Z" -L 50
gh api 'repos/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/comments?since=2026-12-04T22:29:00Z&per_page=100' \
  -q '.[] | "\(.issue_url | split("/") | last) \(.user.login) \(.created_at)"'
```

Last checked **2026-12-04 22:29 UTC**: nicklas-la's second recorded SG15RT day (0.1.65, #786) ingested as `-3`
and `.wiki/raw/nicklas-la-sg15rt-recording-2026-12-04.md`: peak 8.5 % of rating, over 600 W for four hours, yet no
test result in the download although 0.1.65 has the half-output rule: ask the owner whether a run was started. Mike Grant's capability test on 0.1.65 (#786) ingested as `-lan-4`: outcome 5 on 33210,
33209 refused by 0x10 too (T-155 (Forced-charging schedule gate)). Maximo101's **AC22E-01** is still not ingested: the
0.1.0a44 download carried `"diagnosis": null`; **Download diagnostics on a current version is worth asking that house for**.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-11-30 17:41 UTC: checked #786 since 2026-11-29 21:52 UTC; one download, already committed (anonymous SH15T through an iHomeManager); nothing ingested.

2026-12-01 13:12 UTC: checked issues and comments since 2026-11-30 17:41 UTC (backlog-housekeeping); nothing posted, nothing ingested.

2026-12-02 09:54 UTC: checked issues and comments since 2026-12-01 13:12 UTC; one download on #786, Mike Grant's SH15T, ingested.

2026-12-03 14:17 UTC: checked issues and comments since 2026-12-02 09:54 UTC; the maintainer's reply and Mike Grant's two read-only downloads on #786, both ingested.

2026-12-03 17:29 UTC: checked issues and comments since 2026-12-03 14:17 UTC; one download on #786, nicklas-la's SG15RT with a day's recording, ingested.

2026-12-04 22:29 UTC: checked issues and comments since 2026-12-03 17:29 UTC; two downloads on #786, nicklas-la's SG15RT recorded day and Mike Grant's capability test on 0.1.65, both ingested; the maintainer's two replies and the closed #797 were not diagnoses.
<!-- SECTION:NOTES:END -->
