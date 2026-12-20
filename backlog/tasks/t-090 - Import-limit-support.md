---
id: T-090
title: Import limit support
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-20T15:58:28Z'
field_updated_at:
  content: '2026-12-20T15:58:28.589Z'
labels:
  - inverter
  - agent
  - firmware
milestone: m-4
dependencies: []
priority: medium
ordinal: 2000
requires:
  - "hands: a cluster with backup mode off measured (devices-wanted row 13; benji-beit offered a cluster on #786), or a lone inverter on untried firmware"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find which firmware and models support the site import limit.

*Unblocked by*: owners' diagnoses (devices-wanted, row 13): a cluster with backup mode off above all, an SH-T on P041 or P071, another SH-RS, a lone 01011.95.03.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**Which firmware and models support the site import limit (32998), and is only a cluster without it**

Asked for by the maintainer on 2026-11-24. Until it answers, the control is withheld when
[33500](../../.wiki/wiki/entities/register-33500.md) reads 0xAA (`doc/architecture.md`, *Decisions*).

## Questions

1. On which firmware, per model family, does 32998 cap a forced charge?
2. Is being in a cluster what stops it, or something else those two houses share?

## What is known

Watched under a forced charge; details in [register 32998](../../.wiki/wiki/entities/register-32998.md).

| Family | Firmware | Lone inverter | Cluster |
| --- | --- | --- | --- |
| SH-RT | P020 | holds: mkaiser (SH10RT) | none measured |
| SH-RT | P022 | holds: gerd (SH8.0RT-V112) | none measured |
| SH-RT | P023 | holds: bar12 (SH10RT-20), peter-sm (SH10RT-V112) | does not: fwitten (SH10RT-V112), five caps; ulfben (SH10RT-V112 master), one cap |
| SH-RT | 01011.95.03 | **none measured** | does not: swo14 (SH10RT-20), one cap, battery at 3.3 % against a 10 % floor |
| SH-RS | P066 | holds: icefest (SH6.0RS) | none measured |
| SH-RS | P065 | holds by the owner's meter: Jam3s97 (SH10RS), no forced charge known | none measured |
| SH-RS | P057, P059, P067, P068 | not measured | none measured |
| SH-T | P038 | holds: BiergitKraft (SH10T) | none measured |
| SH-T | P067 | holds: Mike Grant (SH15T) | none measured |
| SH-T | P041, P071 | not measured; a dump reads 43.47 kW (ra1k-0) | none measured |

So no firmware has both a lone inverter and a cluster measured except P023, where they differ, and
01011.95.03 has no lone inverter at all: there, firmware and cluster cannot be told apart.

## Candidates other than the cluster

Backup mode (13075, 0xAA at both failing houses) is ruled out at a lone SH10RT on P020: the cap held with it on
([the run](../../.wiki/wiki/sources/mkaiser-import-limit-backup-mode-2026-11-24-summary.md)). Not tried: P023, or a cluster with it off.

Others: the slave in Standby at 0 W throughout (no cluster with both running is measured); a setting fwitten and swo14 share;
the meter's place in a cluster; a site-level controller taking over the limit.

## Steps

1. At fwitten, with the maintainer's go (deferred 2026-11-24): one cap in daylight with the slave running, a new gate set beside
   `tmp/fwitten-t078/cluster_import_limit.py`; 13075 off as well if that fails, after asking the owner, whose backup it switches off.
2. Answers to row 13 of `device-diagnosis/devices-wanted.md`; every diagnosis since 2026-11-24 carries 33500 and 33501.
3. ulfben's cluster: established from their own posts. They offered (2026-11-07) to run a test with evcc off: a diagnosis
   with `--import-limit` there is a second measured cluster, if the maintainer wants to ask.
4. Write the answers in `register-32998.md` and its query; revise `WITHHELD_FROM` and `CONFIRMED_ON_FIRMWARE` by them.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- **2026-11-24**: written; nothing started. Next: step 1.

- **2026-11-24, 20:30**: steps 1, 2 and 4 done: 33500 read at fwitten, gerd and mkaiser, cable and WiNet-S (bar12 not
  reachable); 33499-33501 added to `src/sungrow_modbus/dump.py`; the dumps compared, which found backup mode;
  row 13 in `devices-wanted.md`. Next: step 3, waiting for the go; step 5's text is with the maintainer.

- **2026-11-24, 21:00**: backup mode tried at mkaiser, restored: not the cause there. Next: a second cluster (row 13 of
  `devices-wanted.md`), step 3 in daylight, step 5's question (text with the maintainer), bar12's 33500.

- **2026-11-24, 21:50**: 33501 read beside 33500 (one request, measured) and published in every reading; bar12 tried again,
  no answer. Next: the daylight cap at fwitten, bar12, and the answers to row 13. Uncommitted.

- **2026-11-24, 22:20**: step 3 (the daylight cap at fwitten) deferred by the maintainer.

- **2026-11-24, 22:24**: bar12 read (0x55, cable and WiNet-S); its tunnel profile was replaced. Step 1 is done.

- **2026-11-24, close**: everything above the open steps is done and pushed up to 4366e38; nothing uncommitted but this close.
  33500 is 0xAA at one cluster and 0x55 at mkaiser, gerd and bar12. Next: step 2, as diagnoses come in.

- **2026-11-24, 22:55**: ulfben's plant is a cluster too ([the source](../../.wiki/wiki/sources/github-ulfben-cluster-2026-11-24-summary.md)); the maintainer dropped I3.
  Three failures, three clusters. Next: step 2, or ulfben's offer.

2026-12-10: P038 (BiergitKraft) and P067 (Mike Grant) hold at lone SH-Ts; the table is updated.

2026-12-10: benji-beit offered a **second master/slave cluster** on #786 (2026-11-22, comment 7085937511): an SH5.0RT slave + SH10RT master, both P023 (SAPPHIRE-H_B001.V000.P023), each with an SBR battery. The maintainer replied they'd first try a VPN pair; no later reply on record. This is the best-fit missing cluster — asking benji-beit is the next step, ahead of the deferred fwitten daylight cap. Note: the master's backup output feeds critical loads, so a test on the master needs explicit owner leave; they offered the full test on the slave only. Also: firetribe's lone SH6.0RT-V112 on P023 has since held the cap **with backup mode on**, so switching fwitten's backup off is now a weak discriminator. SH-T row partly answered: P038 (BiergitKraft) and P067 (Mike Grant) hold at lone SH-Ts; P041/P071 still open.

2026-12-10 ~15:50 CET (session close): requires reworded; benji-beit's P023 cluster (#786) is the next step. No code or hardware this session; only the task and register-32998 knowledge reviewed.

2026-12-18 CET: ulfben's cluster master SH10RT-V112 on P023 (#786) ignored a 1330 W cap under the test's own forced charge (~1960 W import), over the cable with nothing else polling: the third cluster master where 32998 fails, all three with backup mode on; every single inverter tried obeys. Open: a cluster with backup mode off (devices-wanted row 13).

2026-12-18 CET (audit): fwitten's daylight cap dropped from what this waits on: a weak test since firetribe held the cap with backup mode on.

2026-12-20 16:58 CET: in the capability test a 'nothing happened' for the site import limit counts as settled (ledger.RANK, NO_EFFECT), so auto repeat does not measure it again at a cluster whose owner switches backup mode off, the case this task waits for: the owner clears the test history first, or the run is asked for with the run_capability_test action. Not changed; the check itself needs no split like the export limit's (T-199 (Export limit at clusters)), as it caps the forced charge the limit is for. benji-beit's cluster (#786) is still the next step.
<!-- SECTION:NOTES:END -->
