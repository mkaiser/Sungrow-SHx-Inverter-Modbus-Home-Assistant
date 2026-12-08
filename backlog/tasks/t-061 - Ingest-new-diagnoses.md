---
id: T-061
title: Ingest new diagnoses
status: Recurring
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-08T17:28:48Z'
due_date: '2026-12-09'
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
gh issue list -s all --search "updated:>=2026-12-08T12:44:00Z" -L 50
gh api 'repos/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/comments?since=2026-12-08T12:44:00Z&per_page=100' \
  -q '.[] | "\(.issue_url | split("/") | last) \(.user.login) \(.created_at)"'
```

Last checked **2026-12-08 12:44 UTC**: BiergitKraft's SH10T, a second reading with 40 capability test runs (#786),
ingested and evaluated: the PV cut, forced startup, the site import limit and the discharge windows confirmed on
`PEARL-H_B001.V001.P038`; its outcome 4 is the run's own division by ten on 13074 (T-162 (Undetermined export
readback)); its 0x04 on the forced-charging schedule came from 0.1.65's ungated controls. Its "External EMS falls
back" and code-imstillalive's Logger VPP-heartbeat countdown are a lead for T-035 (Register 13080 meaning). Tsopic's
anonymous SH10RT on P023 came as PR #803, merged. #801 (last_reset) is a bug report on the YAML package, its PR
#804 deferred. Still open: nicklas-la's test run; Maximo101's AC22E-01 needs a download on a current version.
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

2026-12-08 12:44 UTC: checked since 2026-12-05 20:24 UTC; BiergitKraft's SH10T second reading ingested (four controls confirmed on P038, T-162 (Undetermined export readback) filed); #803 merged; replies drafted for the maintainer.

2026-12-08 17:40 UTC: #786 replies posted by the maintainer. #802 closed with reply (DeviceInfo fix, 95.03 export-limit write, two test fixes taken, 0.1.68); its rebase comment's 95.07 report ingested (b45f522). #805 to be closed with reply (blueprints belong to evcc/EMHASS). #804 deferred (YAML package).
<!-- SECTION:NOTES:END -->
