---
id: T-061
title: Ingest new diagnoses
status: Recurring
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-01T13:18:00Z'
due_date: '2026-12-02'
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
gh issue list -s all --search "updated:>=2026-12-01T13:12:00Z" -L 50
gh api 'repos/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/comments?since=2026-12-01T13:12:00Z&per_page=100' \
  -q '.[] | "\(.issue_url | split("/") | last) \(.user.login) \(.created_at)"'
```

Last checked **2026-12-01 13:12 UTC**: nothing new to ingest. the one download on #786 is the anonymous SH15T
through an iHomeManager already committed, byte for byte; it stays unnamed. Its poster reports that not all of its
tests succeeded over several runs: the maintainer's to answer. nicklas-la's SG15RT has four strings on two MPPTs.
Maximo101's **AC22E-01** is not ingested: the 0.1.0a44 download carried `"diagnosis": null`. Since 0.1.0a45 a wallbox
entry's download reads the wallbox on the spot, so **Download diagnostics on a current version is worth asking that
house for**.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-11-30 17:41 UTC: checked #786 since 2026-11-29 21:52 UTC; one download, already committed (anonymous SH15T through an iHomeManager); nothing ingested.

2026-12-01 13:12 UTC: checked issues and comments since 2026-11-30 17:41 UTC (backlog-housekeeping); nothing posted, nothing ingested.
<!-- SECTION:NOTES:END -->
