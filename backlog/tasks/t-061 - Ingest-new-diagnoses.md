---
id: T-061
title: Ingest new diagnoses
status: Ready
assignee: []
created_date: '2026-11-30T15:30:00Z'
due_date: '2026-11-30'
labels:
  - diagnosis
  - agent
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
gh issue list -s all --search "updated:>=2026-11-29T21:52:00Z" -L 50
gh api 'repos/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/comments?since=2026-11-29T21:52:00Z&per_page=100' \
  -q '.[] | "\(.issue_url | split("/") | last) \(.user.login) \(.created_at)"'
```

Last checked **2026-11-29 21:52 UTC**: Firetribe's third cable reading, Omar's SH10T and AC22E-01, and an anonymous
SH15T read through an iHomeManager (#786) are ingested; Omar's iHomeManager download carried `"diagnosis": null`.
nicklas-la's SG15RT has four strings on two MPPTs.
Maximo101's
**AC22E-01** was not ingested: the 0.1.0a44 download carried `"diagnosis": null`. Since 0.1.0a45 a wallbox entry's download
reads the wallbox on the spot, so **Download diagnostics on a current version is worth asking that house for**.
<!-- SECTION:DESCRIPTION:END -->
