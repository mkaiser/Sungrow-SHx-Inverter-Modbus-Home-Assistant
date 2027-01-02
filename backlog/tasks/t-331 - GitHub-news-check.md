---
id: T-331
title: GitHub news check
status: Recurring
assignee: []
created_date: '2026-12-29T07:17:53Z'
updated_date: '2027-01-01T21:42:35Z'
field_updated_at:
  content: '2027-01-01T21:42:35.868Z'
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

Last checked **2027-01-02 11:45 UTC**.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-29 08:18 CET: created with the skill check-github, on the maintainer's request. First check covered 2026-12-28 12:00 to 2026-12-29 07:15 UTC: a second diagnosis by ScotchlineHome (#786, SH5K-30, an extended test) to ingest beside bigz2012's; #826 (Korsberg) confirmed on 1.0.11; #828 (josch88) lacks the wallbox controls on P023.

2026-12-29 09:38 CET: nothing new since 07:15 UTC: no issue, pull request, discussion or comment, and no open pull request.

2026-12-29 15:30 CET: from 08:37 to 14:24 UTC: #836 (Dunker88, new): the join of split history leaves out the hours that fall into a gap of the living series, confirmed in split_history.py; #832 (musialczyk): the daily import follows on 1.0.12, the daily export creeps up at night while its total stands and then stands still; #824 (jpwenzel): solved by the newest version. No pull request, no discussion. Drafts in tmp/replies.md.

2026-12-30 12:07 UTC: checked before beta 1.0.13b2. New diagnoses in #786 (tborne67 SH10RT P?, electric-node SH5K, drsamasrd 2x SH6.0RT master/slave, PVSonnenfreund 2x S1600S) for T-061 (Ingest new diagnoses); PVSonnenfreund's S1600S register overview in discussion #773 (credit as PVSonnenfreund); #838 a second owner with the same repair (T-341 (Site totals statistics)); #828 josch88's AC011E refuses 516 at its own address, so no wallbox entry and no managed test for P023 (T-003 (Finish wallbox control)), reply drafted. No fix reported failing.
2026-12-30 14:45 CET: from 12:07 to 13:37 UTC: #839 (apgrieger, new): SH25T with two SBR192 and an EB80T through a WiNet-S2 (units 2, 3, 4). 38.4 kWh matches no single model in battery/power.py, so the limit falls back to the BMS; one pack read; the EnergyBridge is looked for only at unit 3 (energybridge/device.py UNIT), the second pack's unit here. A new diagnostics download attached, for T-061 (Ingest new diagnoses). Reply drafted. No other issue, pull request, discussion or comment.

2026-12-30 14:55 CET: save. Check done to 13:37 UTC; uncommitted: this file. Waiting on the maintainer for three tasks from #839 (multi-stack model and power limit, second pack at unit 3/201, EnergyBridge beyond unit 3 and the EB80T map). Owed to the wiki: device-energybridge, an EB80T forwarded at unit 4 with the second SBR at unit 3 (#839); held back because log.md carries another session's uncommitted edits.

2026-12-31 11:24 CET: before 1.1.0: #840 (MG6RL support, new) and two MG6RL extended runs, agrow74's SH5K-30 with BYD, DaveR2408's and Rittek7's readings (ingested); the MG6RL's forced charge held 537 W under 700 W and read as confirmed, fixed in the bracket before the release. Rest is the maintainer's own replies.

2026-12-31 18:17 CET: from 10:21 to 17:13 UTC: #841 (PVSonnenfreund, S1600S limit registers, three runs; T-225 (S1600S microinverter support) and T-061 (Ingest new diagnoses)) and #842 (Christian-Seitz, SH10RT-20 setup reset on LAN; T-361 (Setup reset on LAN)) taken up by other sessions; #816 (s-wolfgang) the iHomeManager overrides 21202, 21211 holds, tries 21262 EMS/Network (T-260 (Charger mode through iHomeManager)); #828 (josch88) cannot find the inverter's wallbox test switch on 1.1.0 (a collapsed section, shown only where the entry reads its wallbox behind the dongle) and startup went from about 5 to 31 s, likely the new unit sweep's timeouts behind the WiNet-S (`src/sungrow_modbus/sweep.py`), asked for a debug log. Drafts in tmp/replies.md.

2026-12-31 22:15 CET: the skill now also reviews every open issue and gives each an open task. State of the 14 open: waiting on the reporter #833 (T-362 (Clock test confirmation)), #834 (T-363 (Legacy ids confirmation)), #831 (T-271 (MPPT3 kept at night)), #815 (T-326 (Interactive diagnosis)), #806 (T-187 (EnergyBridge meter device)), #816 (T-260 (Charger mode through iHomeManager)), #839 (T-346 (Parallel stacks power limit), T-347 (Second battery pack), T-348 (EnergyBridge at any unit), T-349 (Dongle unit sweep)); waiting on upstream #826 (T-267 (Reset logged as error)); waiting on us #842 (T-361 (Setup reset on LAN)), #841 (T-225 (S1600S microinverter support)), #840 (T-358 (MG6RL schedule map), T-028 (Fault words in fault)); the maintainer's decision #838 (T-341 (Site totals statistics)), #837 (T-342 (Monthly grid import)); #786 is the diagnosis thread (T-061 (Ingest new diagnoses)).

2027-01-01 13:00 CET: one new diagnosis on #786 (bigz2012, SH10RS with two SBR224, the second stack at unit 3, for T-347 (Second battery pack)), handed to T-061 (Ingest new diagnoses) with the two MG6RL files; discussion #794: nejc002 answered AlleSchonWeg on evcc beside the integration. No new issue, no pull request. #837 and #838 are decided and wait for the maintainer's reply.

2027-01-01 16:59 CET: before 1.2.0b2, 12:00 to 15:55 UTC: #816 (s-wolfgang): Eco Charging regulated wrongly until the wallbox entry was disabled, filed as T-378 (Wallbox entry disturbs iHomeManager), reply drafted. #786 (Anderas00001): one diagnosis, for T-061 (Ingest new diagnoses). No report that a fix did not hold, no new issue, no pull request.

2027-01-01 19:54 CET: 15:55 to 18:53 UTC, at the housekeeping after 1.2.0b2: one comment, a second diagnosis from Anderas00001 on #786, for T-061 (Ingest new diagnoses). No new issue, pull request or discussion, no report on 1.2.0b2 yet; all 14 open issues have a task. The drafts in tmp/replies.md are not posted yet.

2027-01-01 22:12 CET (save): seen outside a full check, not looked into yet: #843 (elektrinis, 2027-01-01 20:29 UTC; a warm inverter, about 100 W from the grid at night, the run/stop option gone since the YAML package, no diagnostics attached) and the same person's comment in #444 asking how to shut the inverter down. #843 has no task yet. The maintainer was advised to release 1.2.0 in three to five days, after a good report from a WiNet-S house, with a 1.2.0b3 carrying the new send link first; no decision yet.

2027-01-01 22:32 CET: every thread behind the drafts in tmp/replies.md read again and the drafts revised on the maintainer's word, each with its task. New: #794 (AlleSchonWeg, evcc's first start, T-385 (Evcc guide first start)), #843 (elektrinis, T-384 (Night draw reads zero)) with #444, and #840's points nobody had answered. Corrected: #832's draft said the self-test would pass again; it reads the inverter's own counter and will not, T-386 (Handled counter still fails).

2027-01-01 22:42 CET (save): the revised drafts in tmp/replies.md (gitignored; #794, #816, #826, #828, #831, #832, #836 to #843, #444, wlcrs/tmodbus) wait for the maintainer to post. Open with the maintainer: T-384 (Night draw reads zero), unknown instead of 0, recommended yes; whether T-383 (Cut wallbox version) goes into the next beta; the release itself.

2027-01-02 12:55 CET: checked to 11:45 UTC, before the 1.2.0 release. New: #845 (drsamasrd, two SH6.0RT readings of Stefan's house on 1.1.0, extended runs), both stamped simulated because the integration reaches the inverters through a Modbus proxy on 127.0.0.1 (simulated.why's loopback sign, T-295 (Simulator runs from HA)): no behavioural checks, nothing unlocked; for T-061 (Ingest new diagnoses), and the loopback rule is the maintainer's to revisit. #839 and #786 comments already ingested and drafted. No other news.
<!-- SECTION:NOTES:END -->
