---
id: T-061
title: Ingest new diagnoses
status: Recurring
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-29T07:56:31Z'
field_updated_at:
  content: '2026-12-29T07:56:31.397Z'
due_date: '2026-12-31'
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
gh issue list -s all --search "updated:>=2026-12-29T07:15:00Z" -L 50
gh api 'repos/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/comments?since=2026-12-29T07:15:00Z&per_page=100' \
  -q '.[] | "\(.issue_url | split("/") | last) \(.user.login) \(.created_at)"'
```

Last checked **2026-12-30 15:57 UTC**: seven readings ingested, from #786 and #839. An anonymous SH10RT-V112 on SAPPHIRE-H 01011.95.01 through a WiNet-S, five capability-test runs: the EMS heartbeat, the site import limit and the global MPP scan watched, so 95.01 joins CONFIRMED_ON_FIRMWARE for the three and wanted items 13 and 16 name it; the discharge windows could not tell (nothing to stop), so not added. Wayne's SH5K-V13 behind a Modbus proxy, the second K model: 5720, 13200 and 13250-13280 time out, so LCD_SH5K-V13_V40 joins ABSENT_ON_FIRMWARE like the SH5K-30; its zeros are T-321 (K family silent block), fixed since 1.0.13b1. Stefan's two SH6.0RT-V112 (host and WR2) on the new 01011.51.08 behind a proxy: 13200 and 13250-13280 drop the connection, so 51.08 joins ABSENT_ON_FIRMWARE. PVSonnenfreund's two S1600S, the first microinverter documents (results/micro_inverter/): model and firmware answer, no SG or hybrid block. Adam Grieger's SH25T again (#839): two packs read as one, the EB80T at unit 4, already T-346 (Parallel stacks power limit), T-347 (Second battery pack), T-348 (EnergyBridge at any unit). The contributor list counts WR2 as a person of its own (no shared stand-in with Stefan). Drafts in tmp/replies.md. Before, 2026-12-29 07:45 UTC: two readings ingested, both from #786. bigz2012's SH10RS, updated to P073: the PV cut watched, so P073 joins PV_GENERATION_CUT_CONTROL and wanted item 8 drops it; its charge total still misses a wrap; a forced discharge judged off by a decade at full PV, T-332 (Discharge at full PV). ScotchlineHome's SH5K-30 again, without the second client: the same five blocks silent, so T-321 (K family silent block) is fixed on it; EMS modes taken, a restart in 182 s. Before, 2026-12-28 12:30 UTC: one reading ingested, from #786 and #832: Tobi's SH15T on P073 through a WiNet-S2 and a proxy. Daily import (13036) falls behind its total above 0 too, fixed in grid_day.py; auto repeat finds no end there, T-324 (Auto repeat without end). Before, 09:20 UTC: one reading ingested, from #786: the anonymous SH15T read on PEARL-H 01011.01.30 two days before, updated to P073, over RS485, with one capability-test run. Every block answers now, so the hang-up on 13250-13280 and 13200 is 01.30's own; the EMS heartbeat ended a charge after 37 to 40 s (EMS mode read at 0) and a 3720 W site import cap held, so P073 joins EMS_HEARTBEAT_CONTROL and SITE_IMPORT_LIMIT_CONTROL; 13088 stored 99 % and 13074 followed. Wanted items 13, 14, 16 and 20 name P073. No task filed; a reply draft for the owner. Before, 06:40 UTC: four readings ingested, all from #786. ScotchlineHome's SH5K-30 over its own LAN port, read-only, the first K: 5720 for 27, 13200 and 13250-13280 time out and the whole fast input component is empty in the reading, so no battery is granted and no forced-charge control shown (the owner's question); read from the document, not reproduced, filed T-321 (K family silent block). apgrieger's SH25T on P071 (reporter Adam Grieger) through a wired WiNet-S2 with two SBR192 and an EnergyBridge: the PV cut and the global MPP scan act, both already confirmed on P071; committed under the derived file name, not the uploaded one. jusmop's second reading of the SH15T on P069, on 1.0.9: outcome 4 from a forced discharge at 100 % that moved 10 W, judged a decade off, which main no longer judges (EFFECT_FLOOR_W), unreleased; the daily counters still at 0. brucesm's SH15T on PEARL-H 01011.01.31, a new firmware, from a diagnostics download posted by StepsInTime: the EMS heartbeat and the global MPP scan watched, so 01.31 joins CONFIRMED_ON_FIRMWARE for both; the firmware table takes version 1 from the reading where a download has no dump. Items 1 and 16 of the wanted list reworded; four drafts in tmp/replies.md. Before, 2026-12-27 17:00 UTC: five readings ingested, from #786, #815 and #831. An anonymous SH15T on P073 through a WiNet-S2, the first capability test on P073: the PV cut and the global MPP scan act and join CONFIRMED_ON_FIRMWARE; the EMS heartbeat did not end a charge within 66 s, the first such result, asked of the owner in tmp/replies.md. oligraf's SH25T on P071 over RS485, his third, in sunshine with a recording (the first gzipped download, committed decompressed; T-315 (Gzipped download ingest)): forced charge and discharge at once, export 1253 W under a 1250 W cap but not judged, 13088 written with 13074 following, a global MPP scan (P071 confirmed for it). The #815 iHomeManager's extended test, anonymous: 8031 refuses while 8028 is off and stores the write with 8028 on first; the cap's effect still unwatched, noted in T-120 (iHomeManager capability test). jpwenzel's SH10RT-V112 (reporter JP) on SAPPHIRE-H 01011.51.04, a new firmware, behind a Modbus proxy: 13200 and 13250-13280 time out, so 51.04 joins ABSENT_ON_FIRMWARE, and its watched heartbeat, site import limit, charge window and discharge windows join CONFIRMED_ON_FIRMWARE; its transport verdict *not determined* is the probe order behind a proxy, filed T-314 (Transport probe order). The #831 diagnostics download (anonymous SH15T on P069, read on 1.0.8 after dark): four trackers at 0 and no mppt3 capability, which is ZERO_MEANS_ABSENT at a setup after dark and no change of 1.0.9; fixed on main by T-271 (MPPT3 kept at night), unreleased. Its daily counters count, noted in T-229 (Stuck daily counters). #826's three new log lines (1.0.8 and 1.0.9) traced into T-275 (Pack timeout after reset). Items 2, 13, 14, 16 and 20 of the wanted list reworded. Before, 2026-12-26 14:00 UTC: an anonymous SH15T on PEARL-H 01011.01.30, the oldest PEARL-H read, over RS485 through a Modbus server, with two capability-test runs (#786, posted by DaveR2408). 13250-13280 and 13200 drop the connection there as on the old SH-RT versions, so 01.30 joins ABSENT_ON_FIRMWARE and the export limit writes on 2582 alone; its watched heartbeat, site import limit and global MPP scan put 01.30 in CONFIRMED_ON_FIRMWARE (the evidence test now also reads a document's version 1). Items 13, 14 and 16 of the wanted list narrowed. No transport answer fits RS485: filed T-270 (RS485 transport answer). Before, 10:30 UTC: bleughb's two SG5.0RS downloads ingested (#786). South's eight-day recording shows the output following every 5008 limit the owner's automation set, work state 0x8200 while limited; North's SG capability test, the first on an SG-RS, read back its write but its effect runs were overtaken by the same automation, so the engine now reads the written controls after the watch and calls such a run inconclusive (documented.py `_moved_meanwhile`). Item 9 of the wanted list narrowed. #826 and #827 confirmed fixed by both owners on 1.0.8; T-265 (Ride out session resets) done; tmodbus's own ERROR per reset filed as T-267 (Reset logged as error). Before, 2026-12-25 22:40 UTC: two readings ingested. peter-sm's thirty-second, signed anonymous (#826): every block answered with the polling held off, while the owner's log on 1.0.7 loses one read and the session every 6 to 16 minutes with nothing else polling, so not contention with a second client; filed T-265 (Ride out session resets). An anonymous SH10RT-V112 on P023 from a diagnostics download (#822): an SBR128's per-module cell extremes answer (#827, filed T-266 (Module cells by default)), 13074's maximum 18000 W with 13088 a share of it. The wanted list unchanged. Before, two on #786, ingested. mahagon's SH5.0RT-V112, the first capability test on 5 kW: 13074 times ten there too, and 13088 is a share of 13074's 6020 W maximum, not of the rating, so the *feed-in ratio write* check had judged a write that worked as none; corrected in writepath.py, item 20 of the wanted list narrowed to firmware other than P023. Peter-sm's thirty-first reading, signed anonymous: the first effects watched on `.95.15`, all as commanded; its log is contention again, its wish for a faster import counter was T-258 (Import energy interval). Before, 09:40 UTC: jusmop's SH15T on P069 through a WiNet-S, the first P069, ingested: daily import and export (13036, 13045) stand at 0 while their totals rise, which the owner reported, folded into T-229 (Stuck daily counters); the PV cut confirmed and 13074 1:1, both tables extended; the wanted list unchanged. Before, 2026-12-23 20:50 UTC: one comment, Korsberg's on #786: peter-sm's thirtieth reading, signed anonymous, ingested. Every block answered a lone client while the owner's polls timed out (contention with their second Home Assistant, asked in tmp/replies.md, as is the 10 W charge limit); the health dialog's *Diagnosis: stop* filed as T-253 (Idle buttons available); the wanted list unchanged. Before, 15:18 UTC: nothing new. Before, 11:00 UTC: four readings ingested -- Oliver Schlecht's SH8.0RT on 95.01 (#786) and an anonymous SH10RT-V112 on 51.05 (#813), gated off 13200 and 13250-13280 in 1.0.2; WS's SH25T on P073 (#817), whose 13074 stores 1:1, so 1.0.2 no longer divides by ten; a sixth iHomeManager (#815): 8031 holds the app's 60 % while 8028 reads off (question for the owner). The #813 diagnostics download failing on an entry in setup retry is fixed in 1.0.2. Before, 2026-12-22 15:15 UTC: adelin's second SH6.0RS reading ingested (the PV cut watched on P070, which joins CONFIRMED_ON_FIRMWARE; every stand-in changed for the same device, filed T-249 (Stand-in drift)); Maximo101's answer verifies T-238 (Wallbox under iHomeManager) steps 1 and 2; Korsberg's forced-charging days and omarr1000's second client answered in tmp/replies.md. Before, 07:15 UTC: Maximo101's four downloads (SH20T twice, the iHomeManager, the AC22E-01 read in full) and peter-sm's twenty-ninth reading ingested; T-227 (Empty wallbox diagnosis) verified and archived, evidence added to T-238 (Wallbox under iHomeManager), filed T-244 (iHomeManager connections per port); the code is right on the 8100 W ceiling and the 50 kW import slider, asked of the owners in tmp/replies.md. Before, 19:01 UTC: peter-sm's SH10RT-V112, the twenty-seventh and twenty-eighth readings (the first on `.95.15`), ingested;
filed T-241 (Forced charge while starting). Before, 14:57 UTC: its twenty-fifth and twenty-sixth readings ingested; filed T-236 (Settings changed mid-test)
and T-237 (Repeated runs counted). Before, 11:55 UTC: oligraf's extended test of an SH25T (P071, RS485) ingested; filed T-235 (Slow forced charge).
Before, 07:15 UTC: an anonymous SH20T on P073 under an
iHomeManager (two readings) ingested, and Maximo101's AC22E-01 download, which read nothing; filed T-226 (iHomeManager over
mDNS) and T-227 (Empty wallbox diagnosis). Before, 2026-12-18 13:20: ulfben's SH10RT-V112 cluster master (P023, SBR256, over the cable) with a
capability test, and nicklas-la's SG15RT download from 0.1.75 with its 13 kept runs, ingested from #786. At ulfben's the
site import limit and the export limit did nothing, forced charge and discharge obeyed: three cluster masters fail,
all with backup mode on; filed T-199 (Export limit at clusters). The SG15RT's power limitation obeyed on 2026-12-04
(627 -> 295 W), the first on any SG; the owner's 'finished almost immediately' was a 12 W run with nothing left open.
Also taken in: the SH-T has no LAN port (row 14 now asks for RS485), an SBR cell firmware claim, and #808's request
for 13080 writable (T-200 (Writable EMS heartbeat)). Before, 2026-12-14 07:23: KuzonCode's EnergyBridge.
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

2026-12-19 09:39 UTC: checked issues and comments since 2026-12-18 13:20 UTC; nothing posted (#786 changed only by the push that rewrote its body), nothing ingested. Discussion #809 (Firetribe, a second inverter on the meter's channel 2) is a question, answered as a draft for the maintainer.

2026-12-20 11:05 CET: checked #786 and new issues since 2026-12-19 09:39 UTC; no download, nothing to ingest. Firetribe and gert19590310 reported the Site picture's grid arrow pointing the wrong way, and Firetribe that the Site's Diagnosis does not name its inverters: both fixed in the dashboard, with the battery's arrows, which had the same fault. Reply drafted for the maintainer (tmp/replies.md).

2026-12-20 10:56 UTC: checked again at the session's close; only the maintainer's posts on #786 and #808 are new.

2026-12-21 08:25 CET: checked #786 and #808 since 2026-12-20 10:56 UTC. Three downloads on #786: two of one anonymous SH20T on P073 (ingested, the second as -2) and Maximo101's AC22E-01, which holds no reading (a wiki note, not a result). Firetribe confirms the Site picture's arrows and its diagnosis; fortem-advisory (#808) reports the 13080 heartbeat ending a 1000 W charge on an SH10RT-20, P023, 0.1.80, as measured. Nothing in the wanted list's hand-written rows is settled.

2026-12-21 08:45 CET: committed after a green gate (13285 passed), not pushed: the push rewrites the text of #786 (the coverage table changed). Open with the maintainer: script blueprints for the scenes in doc/scenes.md, and a scene for the import limit.

2026-12-21 10:45 CET: checked #786 since 08:25 CET; one diagnosis, adelin's SH6.0RS on P070 with three SBS050 (ingested). The import limit and the EMS heartbeat were watched, so P070 joins CONFIRMED_ON_FIRMWARE for both; T-229 (Stuck daily counters) filed. The owner's entity ids went to device-scoped ones: the option Entity IDs is the way back, reply drafted (tmp/replies.md).

2026-12-21 11:20 CET: checked #786 up to 09:15 UTC; one diagnosis, Korsberg's, peter-sm's SH10RT-V112 (ingested as -22, the twenty-fourth reading). Found in Stop since 07:00 local with three settings changed in the same minute: an owner's automation or a person, not the capability test, so nothing to change in the code. The import limit held a third time; nothing in the wanted list's hand-written rows is settled. The owner asks to switch the dashboard's lock off: `controls: admin` does it. Reply drafted (tmp/replies.md).

2026-12-21 11:40 CET: checked #786 up to 10:20 UTC; one diagnosis, oligraf's SH25T on P071 over RS485 (ingested as oliver-graf), the first SH-T without a module: no start thresholds, no energy history, 0x8100 its own word, SBH400 cells at unit 200, and the inverter's battery counters say 102 % came out. Wanted item 14 narrowed to the extended test. T-232 (Absent settings readable) filed. Reply drafted (tmp/replies.md).

2026-12-21 11:50 CET: the inverter's battery counters compared with the battery's own over 33 inverters (wiki: battery-energy-counters, committed df8bfd7): exact on the SH-RT, a few percent off on SH-T and SH-RS; the anonymous SH6.0RS on P068 is one wrap too high. The reply to oligraf in tmp/replies.md says so; the four replies wait for the maintainer to post. Open: brendan's and Maximo101's inverters count over three times the first of two batteries, unexplained.

2026-12-21 12:16 CET: checked #786 up to 11:08 UTC; three documents by omarr1000 ingested: Omar's SH10T (third) and AC22E-01 (second), and an anonymous iHomeManager on P014 (the fourth). Found T-234 (Wallbox address flipping), answered T-040 (Wallbox unit identity); select.charger_mode is asked of the owner. Reply drafted (tmp/replies.md).

2026-12-21 12:19 CET: the omarr1000 ingest is uncommitted while `make check` runs in the background (log /tmp/check-3.log, ends with 'exit N'); it commits by itself when green (message /tmp/msg3, paths /tmp/pg3). If red: fix, then commit those paths. Then ask the maintainer about the push. Resume: `tail -3 /tmp/check-3.log; git status --short; git log --oneline @{u}..HEAD`.

2026-12-21 12:49 CET: the omarr1000 ingest is committed (1ee86fb, gate green, 13516 passed). 13 commits wait unpushed, three of them from other sessions; the maintainer has been asked whether to build T-234 (Wallbox address flipping) and then push, no answer so far. Uncommitted: only this note. Resume: `git log --oneline @{u}..HEAD`.

2026-12-21 13:44 CET: 0.1.83 failed in CI (habluetooth 10 broke pytest-homeassistant's fixtures; requirements_dev.txt now takes its bluetooth extra); 0.1.84 is tagged and pushed (36c802e), its release run 50803405814 is under way. Next once green: make pin-check, sync.yml of the preview mirror, check the mirror's manifest pins 0.1.84. Not ingested yet: oligraf's extended test on #786 (comment 7910810321, 2026-12-21 11:39 UTC; copy in /tmp/ol/e.json): seven readbacks matched on a direct link, the PV cut worked, the forced charge did nothing (cause open), 33209 and the forced-charging window refused. tmp/replies.md holds one comment for omarr1000 and oligraf, to post once 0.1.84 is out. Owed: the habluetooth trap in doc/development.md, Pitfalls. Uncommitted: this note, those of T-228 (Battery modes as blueprints) and T-234 (Wallbox address flipping), the wiki note on Omar's wallbox. Resume: `gh run view 50803405814`.

2026-12-21 13:51 CET: 0.1.84 is out: PyPI (make pin-check green), the GitHub release, the preview mirror (manifest pins 0.1.84). Next: ingest oligraf's extended test; the maintainer posts tmp/replies.md.

2026-12-21 15:14 CET (close): 0.1.85 is out, with oligraf's extended test ingested; its reply is posted (#786, 13:30 UTC). **Next, not ingested yet:** Korsberg's new file, comment 7914829809 (2026-12-21 14:11 UTC), a further reading of peter-sm's SH10RT-V112; the owner confirms an automation of their own controls the battery and that the old YAML package runs beside the integration on another machine.

2026-12-21 15:35 CET: checked #786 up to 14:18 UTC; one diagnosis, Korsberg's, peter-sm's SH10RT-V112 (ingested as -23, the twenty-fifth reading): the changing settings are the owner's automations and the old YAML package polls the same port; the inverter runs again since 12:50 local; the battery charged at its limit while the state read Stop; no write lost the connection. Filed T-236 (Settings changed mid-test) and T-237 (Repeated runs counted). omarr1000: the wallbox looks fine on 0.1.85 so far, select.charger_mode is another integration's. Nothing in the wanted list's hand-written rows is settled. Reply drafted (tmp/replies.md).

2026-12-21 15:56 CET: the ingest of peter-sm's twenty-fifth reading is committed (9b0c5eb, gate green, 13593 passed). Three commits wait unpushed (40a2b4b, d3d27da, 9b0c5eb); the maintainer has been asked about the push, no answer so far. The reply to Korsberg and omarr1000 in tmp/replies.md waits for the maintainer to post. Uncommitted: this note and that of T-236 (Settings changed mid-test). Resume: `git log --oneline @{u}..HEAD`.

2026-12-21 CET: the three commits named above are now four with bbfadd2, unpushed. **Next, not ingested yet:** Korsberg's newer file, comment 7916269134 (2026-12-21 14:56 UTC, .json.gz; copy in /tmp/tmp.pw9cqgbHQJ/dl2/new.json), peter-sm's twenty-sixth reading, read 14:39 UTC: one more run (outcome 3, ended 14:53 UTC), no write lost, only the EMS mode restored, a restart without PV that took 530 s to Running, the longest here, and the import limit set to 10.03 kW at 14:13 UTC. It waits for the T-236 (Settings changed mid-test) decision, by the maintainer's order.

2026-12-21 17:10 CET: checked #786 up to 14:56 UTC; one diagnosis, Korsberg's, peter-sm's SH10RT-V112 (ingested as -24, the twenty-sixth reading): the ninth run repeated, the end hour left alone, a restart of 530 s (noted in T-079 (Night restart Standby)). Nothing in the wanted list's hand-written rows is settled. The reply in tmp/replies.md still fits both files.

2026-12-21 17:28 CET: both peter-sm readings of today are committed (9b0c5eb, 0de205b). Seven commits wait unpushed, up to fb009b1; the maintainer has been asked about the push, no answer so far. The reply in tmp/replies.md waits for the maintainer to post; offered for it, not added: asking omarr1000 for a read-only diagnosis of the wallbox and of the iHomeManager while a car charges (T-238 (Wallbox under iHomeManager)). Uncommitted: this note and that of T-238 (Wallbox under iHomeManager). Resume: `git log --oneline @{u}..HEAD`.

2026-12-21 20:56 CET: the earlier reply to Korsberg and omarr1000 is posted (#786, comment 7919920077, 17:59 CET). `tmp/replies.md` (gitignored) now holds the next one, shown to the maintainer, not posted: 0.1.86 is out, and omarr1000 is asked whether the notice of T-238 (Wallbox under iHomeManager) appears. #786 is read up to comment 7923231241 (19:00 UTC); two files of peter-sm's SH10RT-V112 are downloaded, not ingested: `.testdata/peter-27/c.json.gz` (17:04 UTC, automations paused; the test was refused, the inverter in Standby, battery empty) and `d.json.gz` (18:50 UTC, the first on firmware 01011.95.15; run 11 ran in the dark, all put back, many checks skipped, no restart since the inverter was in Starting). The 07:00 stop of that day has no known cause; the iSolarCloud event log is asked for. Unpushed: the status commit after the release.

2026-12-21 21:10 CET: both files ingested as -25 and -26, by the maintainer's go. No row of the wanted list is settled. Code: T-241 (Forced charge while starting) filed; the refusal in Standby and the 6100 probe without an answer (reported as not determined) are right as they are. For the owner, in the draft: a run in daylight, with the YAML package's Home Assistant stopped too (T-045 (33213 link drop)).

2026-12-21 21:26 CET: the ingest of -25 and -26 is committed (gate green, 13717 passed), not pushed. The draft in tmp/replies.md is updated (stop the YAML package's Home Assistant for the next test; the forced charge after the update says nothing yet), not posted.

2026-12-21 22:32 CET: #786 is read up to comment 7927008107 (21:22 UTC, the maintainer's answer to Korsberg: fixed in 0.1.87), #807 up to 7921076248. Ingested files' results are released with 0.1.87. Open: 95.15 has no valid forced charge; it needs peter-sm's extended test on 0.1.87 in daylight with some battery charge, automations paused and the YAML package's Home Assistant stopped (T-045 (33213 link drop)). A follow-up asking for it was proposed to the maintainer in chat, not posted. omarr1000 was not told of 0.1.86's wallbox notice, T-238 (Wallbox under iHomeManager).

2026-12-22 08:54 CET: #786 read up to comment 7940986865 (07:15 UTC); Maximo101's four downloads and peter-sm's twenty-ninth reading ingested (results, five source pages, pages updated, wanted-list counts, make gen), T-227 (Empty wallbox diagnosis) archived, T-244 (iHomeManager connections per port) filed. tests/test_energy_ceiling.py exempted every file named maximo101; narrowed to the SH10RS's stand-in anon-096514. Running: make check, log /tmp/check-786b.log (ends 'exit N'). Next when green: commit those paths with .agents/tools/commit.py (not backlog/config.yml, the CLI's own line), then ask the maintainer about the push (the wanted list changed). Draft replies in tmp/replies.md, not posted. Resume: tail -3 /tmp/check-786b.log; git status --short.

2026-12-22 09:2x CET: the ingest is committed (a108db9, gate green, 13857 passed); four commits wait unpushed (6bda6a5, bda906b, ffd4a11, a108db9), the maintainer asked about the push, no answer yet; the push rewrites #786's body (the wanted list changed). Uncommitted: backlog/config.yml (the CLI's backlog_data_version line), this note. Proposed to the maintainer, no answer yet: the panel's import and export limits as boxes instead of sliders, the forced-charging targets labelled 'Target SoC' instead of 'Up to', a line in doc/integration_options.md on the battery power ceiling and its override, a task for label_for dropping 'meter' on one unanswered 5741 probe. Draft replies in tmp/replies.md, not posted. Resume: git log --oneline @{u}..HEAD.

2026-12-22 10:1x CET: 0.1.88 released (fec3163, tag v0.1.88): PyPI (make pin-check green), GitHub pre-release, preview mirror pins 0.1.88 (fa0e8c0; the first sync ran before Validate finished and stayed on 0.1.87, a second run took it). Contents: panel grid limits typed, forced-charge targets 'Target SoC', label_for meter fallback, doc on the battery power ceiling. FC SOC1/2 are peter-sm's own YAML additions, in no version of the package (b9ee915, unpushed). The maintainer posts the #786 replies (tmp/replies.md, edited by them). Uncommitted: this note. Resume: git log --oneline @{u}..HEAD.

2026-12-22 10:29 CET (close): #786 read up to comment 7944355664 (08:58 UTC, the maintainer's reply). Since the last note: omarr1000's 12-hour report (comment 7944112113, the AC22E-01 still drops out) went into T-234 (Wallbox address flipping) and T-245 (Wallbox moves on proof), and the wiki's Omar page. The reply to omarr1000 is drafted in tmp/replies.md, not posted. Next: Korsberg's and Maximo101's answers to the posted reply; Omar's run with a typed address.

2026-12-23 12:19 CET: four readings ingested and committed (def0df5, not pushed; bba4aaf, bf710e5 also unpushed). Awaiting the maintainer on: A gate SAPPHIRE-H_01011.95.01 and .51.05 in ABSENT_ON_FIRMWARE (#813); B diagnostics.py _async_report HTTP 500 when entry.runtime_data is missing (#813); C the 13074 divide-by-ten fallback when the probe cannot answer (#817, SH25T P073 stores 1:1 with 13087 off; options: refuse / family fallback / skip SH-T while off); D reply to #815 (does export hold at 6 kW?), E reply to #816 (ev_charger_mode select; no raw-write service); PR #818 needs CI approval (fork), review favourable. No drafts written yet in tmp/replies.md. Uncommitted: backlog/SUMMARY.md (hook re-render).

2026-12-23 12:49 CET: proposed to the maintainer, awaiting a go: 13074 fix -- (1) feed-in limitation off: write the word 1:1 (B001 ignores writes while off, every firmware that stores while off is 1:1), (2) probe cannot answer with the mode on: use only a factor measured on this exact firmware, else refuse with a hint, (3) the stored factor already travels in every diagnosis, (4) later: test writing 13088 (ratio) as a scale-free route. Capability-test uptake: HA 46 tests/44 read-only, CLI 4/41; proposals: a local passed test unlocks the control on that inverter (resolve() reads only CONFIRMED_ON_FIRMWARE today), ask for the extended test in #786 (drop 'Read-only is enough', stale intro), dashboard hint of hidden controls, CLI asks instead of defaulting to no. Nothing implemented; no files changed since def0df5.

2026-12-23 13:19 CET: maintainer approved: 13074 fixes 1-4, ask for the extended test in #786/README/dashboard tab (rewrite stale intro), dashboard hint of hidden controls + #786 link after a run, terminal asks for the test. Awaiting answers: terminal prompt [Y/n] as leave with read-only when no TTY (hard rule 'writes only with leave'); local unlock design (watched-effect checks only, clean restore, own set keyed by kept_firmware, Repairs notice asking to send to #786, newest run decides); go for A (gate 95.01/51.05) and B (diagnostics 500). Proposed order: A+B, 13074 fixes 1-2, 13088 check, texts, dashboard hint, terminal prompt, local unlock; drafts for #813/#815/#816/#817; release after. Nothing implemented yet.

2026-12-23 14:19 CET: A (95.01, 51.05 in ABSENT_ON_FIRMWARE; per-entry citation test; device test parametrized) and B (diagnostics: not-loaded entry returns state/reason; _entry helper) done, uncommitted; wiki updated (firmware-gating, 95.01, 51.05, two source pages, log). make check running in background (log /tmp/check-ab.log; resume: tail it, then commit with commit.py: capabilities.py, diagnostics.py, tests/test_{capabilities,device,diagnostics}.py, .wiki/wiki, this task). Drafts for #813/#815/#816/#817 in tmp/replies.md. Next: 13074 fixes 1-2 (Result carries mode; WRITE_SCALE_ON_FIRMWARE table; mode off -> 1:1; else refuse; exception text hand-kept in strings.json + german_texts.json).

2026-12-23 14:51 CET: committed 883dbc2 (A+B) and b5a3dbc (13074 fallback, T-080 (P071 export-limit fallback) done). Fix 4 written, uncommitted: 'feed-in ratio write' check (writepath.py, probes FEED_IN_RATIO, restore order 13088->13074->13087, coverage, labels, features), tests in test_capability_test_writepath.py, doc/capability_tests.md, device-diagnosis/reference.md, devices-wanted item 20, wiki register-13074 + log. make check running (log /tmp/check-r.log); then commit those paths plus doc/firmware_support.md. Next: texts (#786 intro, README, dashboard tab ask for extended test), dashboard hidden-controls hint + #786 link, terminal prompt [Y/n], local unlock; release.

2026-12-23 15:21 CET. Ingest committed (def0df5). Reply drafts for #813, #815, #816, #817 in tmp/replies.md for the maintainer to post. PR #818 waits on the maintainer's CI approval and merge.

2026-12-23 21:05 UTC: run done and committed (not pushed): Korsberg's #786 comment, peter-sm's thirtieth reading, ingested; T-253 (Idle buttons available) filed; reply drafted in tmp/replies.md. Next check from 20:50 UTC.

2026-12-24 13:07 CET. #786 seen up to comment 8031475589 (11:36 UTC) in the backlog revision; not ingested. For the next run: peter-sm's new file (comment 8030451344, sh10rt-v112-b001v000p023-...-anon-914778), and the owner's log on 1.0.4, 8 timeouts between 09:17 and 11:30, two block kinds: the contention installation-peter-sm already describes. Filed from the thread: T-258 (Import energy interval), T-259 (Release before PyPI index).

2026-12-24 14:54 CET. Both files committed locally as 3950135 with the feed-in ratio check's fix, full make check green (14311 passed). Eleven commits unpushed on main; the maintainer was asked for the push and the 1.0.6 release, no answer yet. The push also rewrites the wanted list in #786's first post (item 20 narrowed). Release note: energy counters moved to the medium polling group. Then: skill release.

2026-12-24 15:51 CET. Pushed and tagged v1.0.6 (0d87b62) on the maintainer's go; the release run 51605660738 was still building at this note (it waits 11 min before the GitHub release). Next: gh run view 51605660738, make pin-check, then confirm the release to the maintainer.

2026-12-24 15:51 CET. 1.0.6 is out: PyPI and the GitHub release, pin-check green. Reply drafts in tmp/replies.md, not posted.

2026-12-25 23:56 CET: ingest of #826 and #822 committed locally, push awaits the maintainer's go (rewrites the diagnosis issue's coverage table). PR #823 reviewed: correct, tests pass, needs a rebase (conflicts in firmware-gating.md, log.md, firmware_support.md); review drafted in tmp/replies.md.

2026-12-26 11:45 CET: bleughb's SG5.0RS pair ingested and committed (2037b1d, not pushed; the push rewrites the diagnosis issue's body, item 9 narrowed). Drafts for bleughb, #826 closing and the tmodbus issue in tmp/replies.md, not posted. Uncommitted: none of this session's.

2026-12-26 15:30 CET: an anonymous SH15T on PEARL-H 01011.01.30 (#786) ingested, uncommitted: running make quick + pytest (/tmp/quick270.log, /tmp/pytest270.log); on green commit with python3 .agents/tools/commit.py -F /tmp/msg-sh15t.txt --blob .wiki/wiki/index.md /tmp/index-mine.md --append .wiki/wiki/log.md <entry> -- the diagnosis, its source and firmware pages, device-sh-t, firmware-gating, register-13080/30230/32998, devices-wanted, compatibility, firmware_support, capabilities.py, document_probes.py, tests (device, export_limit_entity, docs, import_limit_control, pv_generation_cut), T-061 (Ingest new diagnoses), T-270 (RS485 transport answer). Not mine: device-wallbox.md, wallbox_capability_test.py, test_wallbox_repairs.py, T-264 (Managed wallbox repair). main must not be tagged until the other session's updates land (1.0.9 pending).

2026-12-26 15:45 CET: committed (c72e1b4), not pushed: awaiting the maintainer's push OK; the push rewrites the diagnosis issue's body (items 13, 14, 16). Reply draft for DaveR2408 in tmp/replies.md, after 1.0.9.

2026-12-26 18:20 CET: session closed. Committed, not pushed (awaiting the maintainer's OK): c72e1b4, c687933, b08e279 on top of the other session's c71d662. 1.0.9 is not tagged; its note draft is tmp/release-1.0.9-note.md.

2026-12-26 18:52 CET: c72e1b4 pushed and released in 1.0.9; the diagnosis issue's body rewritten by the push. Reply draft for DaveR2408 in tmp/replies.md can go now.

2026-12-27 23:20 CET: checked issues and comments since 2026-12-26 14:00 UTC; five readings ingested (#786: an anonymous SH15T on P073, oligraf's third, jpwenzel's SH10RT-V112 on 51.04; #815: the iHomeManager's extended test; #831: the diagnostics download), #831 and #826 traced. Filed T-314 (Transport probe order) and T-315 (Gzipped download ingest); notes in T-275 (Pack timeout after reset), T-120 (iHomeManager capability test), T-235 (Slow forced charge), T-229 (Stuck daily counters); replies drafted in tmp/replies.md. Not committed, not pushed, by instruction: every file of this run is uncommitted.

2026-12-28 07:27 UTC: checked #786 since 2026-12-27 17:00 UTC; four readings ingested (commit fd654da), T-321 (K family silent block) filed, four drafts in tmp/replies.md; nothing pushed or posted.

2026-12-28 09:15 UTC: checked #786 and the issues since 2026-12-28 06:40 UTC; one download in #786 (an anonymous SH15T, the 01.30 machine updated to P073, over RS485), ingested; P073 added to EMS_HEARTBEAT_CONTROL and SITE_IMPORT_LIMIT_CONTROL.

2026-12-28 12:30 UTC: checked #786 and the issues since 2026-12-28 09:20 UTC; one download (Tobi's SH15T on P073, #786 and #832), ingested and traced: the daily counters in grid_day.py (T-229 (Stuck daily counters)), auto repeat's end filed as T-324 (Auto repeat without end).

2026-12-28 13:15 UTC: checked the issues since 2026-12-28 12:00 UTC; no new download.

2026-12-28 22:40 UTC: checked #786 and the issues since 2026-12-28 12:00 UTC; one download (ST's SH10RT, the first on P019, #835), ingested and traced: the containment check's margin from 10 % to 25 %. #816's answer noted in T-260 (Charger mode through iHomeManager); three drafts in tmp/replies.md.

2026-12-29 CET: #835 committed, not pushed.

2026-12-29 03:56 CET: issues checked up to 2026-12-29 01:39 UTC, one reading not ingested yet: bigz2012's SH10RS in #786 (comment 8169344480, a gist), now SUNSTONE-H_B000.V002.P073 with WiNet-S2 P036: the PV cut works there (10046 W, 68.5 W, 10027 W); the forced discharge gave 174 W for 1250 W beside about 10 kW of PV, by the owner at the inverter's AC rating. Next: ingest it after 1.0.12.

2026-12-29 08:18 CET: a second reading to ingest: ScotchlineHome's SH5K-30 in #786 (2026-12-29 06:15 UTC), an extended test on 1.0.11 with the other poller off; it settles what T-321 (K family silent block) waited for.

2026-12-29 08:57 CET: the two readings of 07:45 UTC are ingested in the worktree and not committed; how to commit them is in T-321 (K family silent block)'s last note. Reply drafts for both owners are in tmp/replies.md, not posted.
<!-- SECTION:NOTES:END -->
