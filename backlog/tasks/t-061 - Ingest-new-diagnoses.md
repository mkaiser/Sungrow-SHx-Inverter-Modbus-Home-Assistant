---
id: T-061
title: Ingest new diagnoses
status: Recurring
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-06T01:02:04Z'
due_date: '2026-12-07'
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
gh issue list -s all --search "updated:>=2026-12-05T20:24:00Z" -L 50
gh api 'repos/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/comments?since=2026-12-05T20:24:00Z&per_page=100' \
  -q '.[] | "\(.issue_url | split("/") | last) \(.user.login) \(.created_at)"'
```

Last checked **2026-12-05 20:24 UTC**: Omar's SH10T, a second read-only reading with three days of readings checks (#786),
ingested and evaluated: the controls' *unavailable* is one 0x04 from the busy WiNet-S on `fast_holding` taking every
control on it away (`entity.py` `available`), a query for the code; ask the owner what "the wallbox is not detected"
means. #800 (GalKar83: `async_get_device` removed in HA 2027.8) is a bug report, not a
diagnosis. Still open from nicklas-la's second SG15RT day: ask the owner whether a test run was started.
Maximo101's **AC22E-01** is still not ingested: the 0.1.0a44 download carried `"diagnosis": null`;
**Download diagnostics on a current version is worth asking that house for**.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-11-30 17:41 UTC: checked #786 since 2026-11-29 21:52 UTC; one download, already committed (anonymous SH15T through an iHomeManager); nothing ingested.

2026-12-01 13:12 UTC: checked issues and comments since 2026-11-30 17:41 UTC (backlog-housekeeping); nothing posted, nothing ingested.

2026-12-02 09:54 UTC: checked issues and comments since 2026-12-01 13:12 UTC; one download on #786, Mike Grant's SH15T, ingested.

2026-12-03 14:17 UTC: checked issues and comments since 2026-12-02 09:54 UTC; the maintainer's reply and Mike Grant's two read-only downloads on #786, both ingested.

2026-12-03 17:29 UTC: checked issues and comments since 2026-12-03 14:17 UTC; one download on #786, nicklas-la's SG15RT with a day's recording, ingested.

2026-12-04 22:29 UTC: checked issues and comments since 2026-12-03 17:29 UTC; two downloads on #786, nicklas-la's SG15RT recorded day and Mike Grant's capability test on 0.1.65, both ingested; the maintainer's two replies and the closed #797 were not diagnoses.

2026-12-05 20:24 UTC: checked issues and comments since 2026-12-04 22:29 UTC; one download on #786, Omar's SH10T read only, ingested; #800 is a bug report.

2026-12-06 01:02 UTC: checked issues since 2026-12-05 20:24 UTC; nothing new (#786 last updated 11:43 UTC, #800 07:17 UTC, both already seen).
<!-- SECTION:NOTES:END -->
