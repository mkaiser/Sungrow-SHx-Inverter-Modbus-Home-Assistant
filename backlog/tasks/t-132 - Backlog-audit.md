---
id: T-132
title: Backlog audit
status: Recurring
assignee: []
created_date: '2026-11-30T15:53:00Z'
updated_date: '2026-12-18T22:18:42Z'
due_date: '2027-01-18'
labels:
  - tooling
  - agent
  - recurring
milestone: m-5
dependencies: []
ordinal: 38000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Audit every task not updated since the last audit, monthly (skill copier-agent-workflow-backlog-housekeeping, audit mode).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-18 CET: full audit of all open tasks, at the maintainer's request. Nothing applied: the maintainer settles the rows. Task: verdict | evidence | priority (kept or changed).

- T-043 (DHCP discovery seen): close | Omar's SH10T was set up by dhcp (set_up_by in both his diagnoses) | low
- T-159 (Busy-dongle availability): close | released in 0.1.68; Omar on #786, 2026-12-09: the unavailable status is gone since 0.1.68 | high
- T-164 (Translate state texts): close | the 0.1.69 release notes name the changed state values | medium
- T-165 (SG download runs): close | nicklas-la's sixth document carries 13 kept runs | medium
- T-166 (SG-RT-P2 models): close | kev-wegn's SG15RT-P2 set up and its diagnosis ingested | medium
- T-167 (Forced discharge at reserve): close | Mike Grant's sixth document: runs at the 20 % and 60 % floors note it and judge nothing | medium
- T-068 (Legacy branch and pointer): merge into T-047 (Merge into main) | its first step, renaming today's main, has to come before the new main exists, so the dependency points the wrong way; one piece of work | high
- T-173 (Address without port): merge into T-170 (iHomeManager by address) | one test proves both: an iHomeManager added by its address | medium
- T-191 (EnergyBridge currents): merge into T-187 (EnergyBridge meter device) | same device, same owner, same look | medium
- T-030 (T-series energy counters): rewrite, Ready | 14 more SH-T documents are here: at jm493 the total export equals the total output too, at Mike Grant, FullHD23 and the anonymous SH20T they differ; ra1k-0's later ones read 0 | medium
- T-112 (Unit 2 lost answer): rewrite, Ready | bar12, gerd, KuzonCode and the anonymous SH20T: a pack at unit 2 behind a WiNet-S refuses 5000; older readings say no answer, to be explained first | medium
- T-120 (iHomeManager capability test): rewrite, Ready | kev-wegn's six-hour recording is in: 8025/8026 stood still in self-consumption, which the forced charge check waited for; 8031 refused while 8028 is off | medium
- T-031 (SG per-string words): rewrite, Decision | the recording and one obeyed limit (SG15RT, 2026-12-04) are in; open is whether 5007/5008 become a control on that firmware; dependency on T-119 (SG capability test) dropped | medium
- T-119 (SG capability test): rewrite | the limitation check has passed; left: start/stop, never run, and a second firmware | medium
- T-026 (13074 scale on P071): rewrite | wants a second watched run on P071; s-hamann offered one on #786 (2026-12-13); the direct link goes, the T series has no LAN port | medium
- T-081 (Included cards upkeep): rewrite, Ready | Monday 2026-12-14 opened nothing, as it should; new card releases of 2026-12-18 are seven days old on 12-25, so the first pull request is due Monday 12-28; the dashboard link, release-note line and note to the author are not built | medium
- T-005 (iHomeManager in real HA): rewrite | kev-wegn runs the entry in Home Assistant (26 h); left: how many connections a unit takes, where the protocol says one per port | medium to low
- T-033 (SG MPPT counts): rewrite | SG15RT-P2 measured in daylight too | low
- T-041 (First Logger diagnosis): rewrite | code-imstillalive reads two inverters through a Logger and is active on #786: the best lead; blocks T-121 (Logger capability test) | medium
- T-047 (Merge into main): rewrite | moving the branch links is its own work, not an event; add dependency on T-050 (Migration at production scale) | high
- T-063 (Forced startup on SH-T): rewrite | an SH-T on P038 is confirmed; only P071, P067 and P041 are left | medium
- T-090 (Import limit support): rewrite | ulfben's cluster is measured; drop the go: for fwitten's daylight cap, which its own log calls weak; wanted: a cluster with backup mode off | medium
- T-168 (Battery discharge ceiling): rewrite | the discharge bound is confirmed (Mike Grant); left: one look at the charging maximum at an SBH | high to low
- T-177 (Influx guide tested): rewrite | T-058 (Renames outside HA)'s export is released, so the dependency goes; waits on hands: InfluxDB access | high to medium
- T-003 (Finish wallbox control): rewrite | T-040 (Wallbox unit identity) asks for a second wallbox, this one for a standalone one: not the same; depends on the new events Standalone wallbox and Car at gerd's | medium
- T-020 (Standalone wallbox inference): rewrite | depends on the new event Standalone wallbox, not T-040 (Wallbox unit identity) | medium
- T-060 (evcc drives Sungrow): rewrite | depends on the new event Car at gerd's; the battery half stays the maintainer's own SH10RT | medium
- T-116 (Short surplus charging): rewrite | depends on the new event Car at gerd's | medium
- T-057 (Site-wide sensors): rewrite | depends on the new event Cluster in daylight | medium
- T-176 (Site diagnosis button): rewrite | depends on the new event Cluster in daylight | medium
- T-048 (HACS catalog submission): rewrite | depends on T-047 (Merge into main) and the new event First stable release | medium
- T-051 (YAML docs pointer): rewrite | depends on the new event First stable release | medium
- T-052 (Preview users handover): rewrite | archives the mirror at the release: add the new event First stable release | high
- T-156 (Upstream description and topics): rewrite, not Ready | happens at the merge: dependency on T-047 (Merge into main) | low
- T-157 (Preview description and topics): rewrite, not Ready | happens at the merge: dependency on T-047 (Merge into main) | low
- T-121 (Logger capability test): rewrite | needs a Logger read first: dependency on T-041 (First Logger diagnosis) | medium to low
- T-188 (Issue templates from diagnoses): keep | nothing started; it alone holds T-047 (Merge into main) | medium to high
- T-199 (Export limit at clusters): keep | the maintainer's decision; three masters measured, no new evidence | medium
- T-058 (Renames outside HA): keep | 0.1.72 is out: the maintainer can say whether the repair appeared | high
- T-200 (Writable EMS heartbeat): keep, milestone Decision to Future | decided and built, another session's uncommitted work | low
- T-201 (Diagnosis over TLS 516): keep, go: needed | built; left is the full capability test over 516 at bar12, which waits on the maintainer's go (another session's file) | medium
- T-196 (Ingest the manuals folder): keep | Ready; another session is on it | medium
- T-189 (Inverter over TLS 516): keep | the config flow at a house with 502 off is still unseen | high to medium
- T-050 (Migration at production scale): keep | waits on a copy of the maintainer's instance | high
- T-053 (Retire YAML package): keep | dependencies right | high
- T-004 (Writable wallbox settings): keep | follows T-003 (Finish wallbox control) | medium
- T-028 (Fault words in fault): keep | no fault seen yet | low
- T-029 (Meter phase reads): keep | every dongle refuses 5741-5746; no affected owner's reading | medium to low
- T-034 (PV cut coverage): keep, retitle to PV cut coverage | eight firmwares are confirmed, not four; P057, P059, P068, P073 and P041 left | medium
- T-038 (SBH module arrays): keep | no SBH document held | low
- T-039 (Wallbox signed registers): keep | nothing seen | low
- T-040 (Wallbox unit identity): keep | Omar's wallbox is on schema 29, before the stand-ins | low
- T-044 (Restore through WiNet-S): keep | no such run yet | high
- T-045 (33213 link drop): keep | no such run yet | medium
- T-046 (Battery power fallback): keep | no document refuses 5214 | medium to low
- T-056 (Energy dashboard help): keep | no meterless house read | low
- T-064 (Start threshold maximum): keep | nothing seen | low
- T-067 (Config flow badge): keep | dependency right | low
- T-072 (Daily import at night): keep | #797 is closed until it happens again; no overnight RS reading | low
- T-079 (Night restart Standby): keep | no night run at peter-sm since 0.1.69 | medium
- T-080 (P071 export-limit fallback): keep | dependency right | medium
- T-084 (Clean migration at gerd): keep | waits on gerd's consent | high to medium
- T-093 (EMHASS battery planning): keep | dependency right, nobody has asked | low
- T-160 (Midnight clock staleness): keep | no midnight on a fixed version with the clocks agreeing; kev-wegn's differ by an hour for real | medium
- T-162 (Undetermined export readback): keep | BiergitKraft has not posted since 0.1.68 | high to medium
- T-169 (Midnight import threshold): keep | Mike Grant's later document holds no midnight | medium
- T-170 (iHomeManager by address): keep | Jellyneck was asked on #786 (2026-12-11) and did not say | medium
- T-172 (Wallbox by address): keep | Omar has not answered since the release | medium
- T-175 (Refused blocks polled): keep | GalKar83 has not reported on 0.1.72 | medium
- T-186 (Load under external EMS): keep | kev-wegn was asked on #786 (2026-12-14) | medium
- T-187 (EnergyBridge meter device): keep | KuzonCode will set it up soon (#806, 2026-12-15) | medium
- T-192 (Channel 2 house load): keep | same owner as T-187 (EnergyBridge meter device) | medium
- T-197 (SG export limit read): keep | no answer to devices-wanted row 15 | medium
- T-061 (Ingest new diagnoses): keep | due 2026-12-19
- T-062 (llmwiki upstream check): keep | due 2027-01-13
- T-127 (Code review round): keep | due 2026-12-26
- T-128 (Doc review round): keep | due 2026-12-26
- T-129 (Memory sweep): keep | due 2026-12-30
- T-130 (Method and tool updates): keep | due 2027-01-29
- T-131 (Wiki cleanup): keep | due 2027-01-15
- T-132 (Backlog audit): keep | this run; next 2027-01-18 once settled
- T-195 (Sungrow documents check): keep | due 2027-03-15

New event tasks proposed, each a need several tasks share: Standalone wallbox, Car at gerd's, Cluster in daylight, First stable release (after T-047 (Merge into main)).
No cycles. New work not in the backlog: pull request #807 (burakkavak) gives the YAML package's Battery power a nan_value; the integration has it already.

2026-12-18 22:28 CET (save): audit rows above written, none applied; the maintainer was asked whether to apply all but those on T-196 (Ingest the manuals folder), T-200 (Writable EMS heartbeat) and T-201 (Diagnosis over TLS 516), other sessions' uncommitted files. Also asked: whether the ids repair of T-058 (Renames outside HA) appeared, a draft reply to s-hamann for T-026 (13074 scale on P071), a task for #807. Next: on the go, apply, create the four event tasks, derive.py, check.py, move due_date to 2027-01-18, commit. Owed to the wiki once log.md is free of another session's edits: a pack at unit 2 behind a WiNet-S refuses 5000 (bar12, gerd, KuzonCode, the anonymous SH20T), and 8025/8026 stood still in self-consumption over kev-wegn's recording. Uncommitted: this file.

2026-12-18 22:49 CET (save): the maintainer's go: apply all rows but those on T-196 (Ingest the manuals folder), T-200 (Writable EMS heartbeat) and T-201 (Diagnosis over TLS 516), create the four event tasks, commit locally; no task for #807. Not applied yet; it comes after the commits of T-030 (T-series energy counters), T-081 (Included cards upkeep), T-112 (Unit 2 lost answer) and T-120 (iHomeManager capability test), whose rows follow their outcome. Uncommitted: the notes of these tasks and T-130 (Method and tool updates).

2026-12-18 CET (audit): applied: all rows but those on T-196 (Ingest the manuals folder), T-200 (Writable EMS heartbeat) and T-201 (Diagnosis over TLS 516). T-030 (T-series energy counters) and T-112 (Unit 2 lost answer) were settled by the work and archived; T-120 (iHomeManager capability test) and T-081 (Included cards upkeep) wait on an owner and on Renovate. Next audit 2027-01-18.

2026-12-18 23:18 CET (save): the audit is committed as f828950, not pushed. Open with the maintainer: T-031 (SG per-string words), whether the SG15RT's power limitation becomes a control on its watched firmware. Uncommitted: this note and those of T-081 (Included cards upkeep) and T-120 (iHomeManager capability test).
<!-- SECTION:NOTES:END -->
