---
id: T-061
title: Ingest new diagnoses
status: Recurring
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-14T07:26:38Z'
due_date: '2026-12-15'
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
gh issue list -s all --search "updated:>=2026-12-13T20:04:00Z" -L 50
gh api 'repos/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/comments?since=2026-12-13T20:04:00Z&per_page=100' \
  -q '.[] | "\(.issue_url | split("/") | last) \(.user.login) \(.created_at)"'
```

Last checked **2026-12-14 07:23 UTC**: KuzonCode's SH10RS (P073, SBH300, read only) with the first EnergyBridge reading, ingested from #786: every mapped EB80S field holds; filed T-191 (EnergyBridge currents) and T-192 (Channel 2 house load), the inverter's load negative with an AC-coupled array on meter channel 2. Before, 2026-12-13 20:04: Mike Grant's sixth SH15T reading (45 runs on auto repeat) and an anonymous SH20T (P071, SBH100,
read only; s-hamann) ingested from #786. P067's export cap is watched now (1225 W and 1251 W under 1250 W); the rest confirms what was
known, no code change. Filed T-189 (Inverter over TLS 516), from the SH20T owner's WiNet-S2 with only 516 on, and T-190 (Timed rapid
charge) from #808, a feature request. s-hamann offers a capability test: worth a reply.
Still open: Daniel J's extended test; nicklas-la's test runs; a cable read of kev-wegn's SG15RT-P2 or a run while the house
exports; what answers at Omar's wallbox's LAN address; Maximo101's AC22E-01 needs a download on a current version.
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

2026-12-10 07:45 UTC: checked since 2026-12-08 12:44 UTC; on #786 Mike Grant's fifth reading and nicklas-la's two SG15RT downloads ingested; kev-wegn's SG15RT-P2 (0x2445) and Omar's wallbox screenshots recorded; five tasks filed, named in the description; replies drafted for the maintainer.

2026-12-10 20:02 UTC: checked since 2026-12-10 07:45 UTC; on #786 the maintainer's reply, nicklas-la's answer (snow on the panels, later) and one download, Daniel J's iHomeManager on P023, ingested; T-174 (iHomeManager protocol label) filed, T-042 (Second iHomeManager diagnosis) archived.

2026-12-11 22:12 UTC: checked since 2026-12-10 20:02 UTC; on #786 the maintainer's question, Daniel J's answer and his replaced attachment (a second reading, ingested as -2), GalKar83's report of WiNet-S refusal warnings (traced, T-175 (Refused blocks polled) filed). The wanted list's generated count now counts iHomeManagers. Replies drafted for the maintainer.

2026-12-13 22:43 CET: checked #786 and new issues since 20:04 UTC; nothing new. Release 0.1.74 follows.

2026-12-14 CET: KuzonCode's EnergyBridge diagnosis ingested; T-191 (EnergyBridge currents) and T-192 (Channel 2 house load) filed.
<!-- SECTION:NOTES:END -->
