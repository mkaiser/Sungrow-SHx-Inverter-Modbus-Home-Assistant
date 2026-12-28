---
id: T-120
title: iHomeManager capability test
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-27T22:14:41Z'
field_updated_at:
  content: '2026-12-27T22:14:41.727Z'
labels:
  - ihomemanager
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 28000
requires:
  - "hands: an iHomeManager owner's run on 1.0.4 or later: both feed-in orders and the cap with the battery held (#815, devices-wanted, row 2)"
  - "hands: for start/stop: a unit that reads 0xCF"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Test the iHomeManager's limitations, forced charge and start/stop from its protocol V1.0.2.

The readbacks (the feed-in one in both orders), the feed-in cap (also with the battery held) and the forced charge and discharge are built, on by default, with auto repeat.

*Unblocked by*: an iHomeManager owner's run on 1.0.4 or later (asked of jellyneck84 in #815); start/stop waits for a unit that reads 0xCF there.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**The iHomeManager's capability test, from its protocol V1.0.2**

On T-118's engine. Unit 247, one connection a port. Table 4 of *Communication Protocol of iHomeManager* V1.0.2:

- 8024 energy management mode: 1 self-consumption, 4 VPP, 5 compulsory -- the house's whole EMS.
- 8025 charge 0xAA / discharge 0xBB / stop 0xCC; 8026 power, U32, 0.1 kW (compulsory mode).
- 8028 feed-in limitation, 8031 ratio 0.1 %. **The unit reads 0x55/0xAA where the document says 0/1**; on P015
  0xAA with 20 % cut two SH10RT-20 (evcc cross-reference).
- 8033 VPP heartbeat, s; what a lapse does is not documented.
- **8047 Start/Stop, 0xCF/0xCE: the whole system.**
- 8048-8050 charger mode, enable, grid draw (drives the wallbox).
- 8051 active power limitation 0xAA/0x55, 8052 ratio 0.1 % -- at the inverters' AC port; the stricter of 8031
  and 8052 wins (§3.1, note 2).

## Checks

1. Feed-in limitation readback: 8031 then 8028, in the encoding the unit read.
2. Feed-in limitation effect, only while exporting: export falls toward the ratio.
3. Active power limitation readback and effect (8051/8052), on the inverters' output.
4. Forced charge and discharge, consent off by default, SoC 20-90 %: 8024 -> 5, 8025, 8026; battery power
   follows in sign and size. **Restore 8024 first**, then 8025/8026. Record whether compulsory mode needs the
   8033 heartbeat.
5. Start/stop 8047, consent off by default: the whole system stops.

Never written: the charger 8048-8050 (interrupts a car; the wallbox has its own test), VPP mode 4.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-30: **check 2 built, and an options page**, the maintainer's decisions: `feed_in_limitation_effect`
  caps export at about half for 30 s while the house exports over 1 kW, judged by the size of 8157 (its sign
  undocumented; each run records it), only from the limitation off. The entry's options page
  (`options_flow.async_step_ihomemanager`) has both permissions, on until switched off, and the report's name,
  comment and address. Decided: **forced charge (check 4) waits for a recording**, then is built **off until
  switched on** for the first owner's run, and on by default once one run has been watched putting 8024-8026
  back (it overrides the whole EMS, 8025/8026 read live values outside compulsory mode on the one unit, and
  whether compulsory mode needs the 8033 heartbeat is unknown); start/stop (check 5) waits until a unit reads
  0xCF there.

- 2026-11-30: **checks 1 and 3's readbacks built, with auto repeat**, at the maintainer's request:
  `src/sungrow_modbus/ihomemanager/capability_test.py` (`feed_in_limitation_readback`,
  `active_power_limitation_readback`), on the documented engine and the entry's own runner
  (`device_diagnosis.py`, a `Kind` in `documented_capability_test.py`; mode select and *skip completed tests* on
  the entry). Each sets its ratio to 100 % first, switches the limitation on in the device's own encoding, reads
  both back, and restores the switch before the ratio. **Each writes only from a documented state with the
  limitation off**: both units read here hold 8051 = 0 and 8052 = 0x7FFF, so the active limitation is
  skipped there (a try: three and auto repeat stops asking), and a limitation that is on is a site's grid
  setting, never lifted. No option of its own: neither moves power, so the press of *Diagnosis: start* in an
  extended mode is the leave. Not built: the feed-in effect (check 2), forced charge (4), start/stop (5).

- 2026-11-28: planned; waits for T-118 and an iHomeManager recording (T-117). T-005 (iHomeManager in real HA) and T-042 (Second iHomeManager diagnosis) share the owner.

2026-12-10: a second unit (P023, 0.1.70) was read after dark by a plain run, so no check ran. Its 8028 = 0x55 and 8031 = 0 allow the feed-in checks; its 8051/8052 skip the active one, as on the first unit. 8157 is positive on import, so export should read negative.

2026-12-10 22:55 CET: started check 4 (forced charge) ahead of the recording, the maintainer's go: off by default, kept out of releases until a recording confirms what 8025/8026 hold.

2026-12-10: check 4 written as FORCED_CHARGE_TABLE (src/sungrow_modbus/ihomemanager/capability_test.py), which nothing runs: the integration loads TABLE, and tests/test_ihomemanager_capability_test.py holds it to that. Only from 8024 = 1 and 8025 = stop, 20-90 %, the battery allowing 1 kW and moving under half of what is asked (2 kW at most); power and command read back before the mode, the mode back first; 60 s watched, then 60 s after the restore. Checked against a fake and over Modbus on the simulator; no real unit. Next, once a recording is in: if 8025/8026 stand still in self-consumption, add the consent (off by default), its options text, NEEDS and the table to Kind; if they move, decide how their originals are judged back, since the restore would report code 5.

2026-12-18 22:49 CET (save): 8025/8026 stood at stop and 0 for six hours in kev-wegn's recording, so the forced charge and discharge are in TABLE behind a consent that is off by default (capability_test_ihm_forced), with auto repeat's needs, texts, docs and the device-ihomemanager wiki page. Last full run of its test file: 33 passed, 1 failed on the test's own assertion, since fixed, not yet rerun on its own. Left after it: an owner's run, and start/stop for a unit reading 0xCF.

2026-12-18 23:18 CET (save): committed as e5f0d1f, gate green (12327 passed), not pushed; the worktree named above is gone. Next: the release after 0.1.75, then an owner's run with the forced charge switched on.

2026-12-21 CET: a P014 unit ran it once (2026-12-11, outcome 3): 8031 refused with 0x04 while 8028 off, as on P023; no export, and no documented state for 8051/8052.

2026-12-23 23:35 CET: #815: checked the user's attached protocol PDF; V1.0.2 under a V1.0.1 cover, registers identical to the map, no code change. Reply draft in tmp/replies.md (unposted). Wiki device-ihomemanager + log.md written, uncommitted. Next: owner's sunny-day grid power to tell whether 8028 reports the app's limit.

2026-12-24 00:10 CET (#815): built and gate running: engine Check.setup/ready (setup writes, settle, ready gate, writes chosen from the ready sample; cap put back before the setup). New checks feed_in_limitation_readback_switch_first and feed_in_limitation_effect_battery (pause a charging battery, else discharge load+2 kW, max 5 kW, via 8024=5; needs feed-in AND forced consent). Effect writes switch first; ratios restore before switches; EMS rank -2. DEFAULT_CAPABILITY_TEST_IHM_FORCED now True (maintainer). Tests in tests/test_ihomemanager_capability_test.py. Uncommitted; next: gate result, commit, release so jellyneck84 can run it from the dashboard.

2026-12-24 00:09 CET (save): first make check red on 3 ruff lines, fixed; make check rerunning (log /tmp/makecheck-815.log). Still uncommitted: documented.py, ihomemanager/capability_test.py, labels.py, const.py, documented_capability_test.py, strings.json, german_texts.json, translations, doc/integration_options.md, doc/text_translation_review.md, the test file, wiki device-ihomemanager + log. Next: gate result, commit with the maintainer's OK.

2026-12-24 00:21 CET (close): committed d768292, released 1.0.4 (c3aca3f, tag v1.0.4, pushed with leave). Reply to jellyneck84 drafted in tmp/replies.md, not posted. Next: his Extended run's download; read which 8031 order the unit takes, and whether compulsory+stop pauses a charging battery.

2026-12-24 13:07 CET. #815: the owner was asked on 2026-12-24 00:20 CET for an extended run on 1.0.4; no answer yet.

2026-12-27 23:15 CET (T-061 (Ingest new diagnoses) run): the run asked of jellyneck84 in #815 arrived and is ingested (wiki source `ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503-2-summary`). On P023: 8031 refused 1000 with 8028 at 0x55 (0x04), then with 8028 written to 0xAA first it stored 1000 and read it back; both restored, nothing left changed. The effect checks and the forced charge and discharge were not tried (import 1.1 kW, battery at 10 %). So the switch-first order is confirmed on hardware; the cap's effect and the forced checks still need a day with export or a battery between 20 and 90 %. Reply drafted in tmp/replies.md. Uncommitted: this note.

2026-12-28 14:25 CET (#815): owner replies the cap acts at 60 % of PV kWp. 8029 reads 7.3 kW = 60 % of ~12.2 kWp, not of 8145's 10 kW, so the app's absolute cap is 7.3 kW (owner's kWp asked; the summaries' "held at 6 kW" is the assumption to fix once answered). Natural check: past-summer export plateau at ~7.3 kW with 8028 = 0x55. Reply drafted in tmp/replies.md. Open: whether the integration should show 8029 and stop presenting 8028 as the app's limitation.
2026-12-28 14:40 CET (#815): correction to 14:25: 8029 is not ratio x kWp: 4.9 kW (P014) and 15.0 kW (maximo101) beside 8031 = 0 %, 7.3 kW beside 60 % here (wiki device-ihomemanager, log). Proof plan, read-only: owner changes 60 -> 70 % in the app, diagnosis before/after, and gives kWp; 8029 moving = derived cap, staying = separate setting. Enforcement with 8028 off: export plateau in summer history. No Modbus write to 8029 (not in V1.0.2). Reply draft rewritten in tmp/replies.md. Uncommitted: this note, wiki device-ihomemanager + log.md.
<!-- SECTION:NOTES:END -->
