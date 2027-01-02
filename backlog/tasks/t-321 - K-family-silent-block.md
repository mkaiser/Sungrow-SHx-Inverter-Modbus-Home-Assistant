---
id: T-321
title: K family silent block
status: Verify
assignee: []
created_date: '2026-12-28T07:12:13Z'
updated_date: '2027-01-02T08:34:22Z'
field_updated_at:
  status: '2026-12-29T07:43:19.201Z'
  content: '2027-01-02T08:34:22.522Z'
labels:
  - inverter
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 177000
workflow_history:
  - at: '2026-12-28T07:12:14Z'
    status: Ready
  - at: '2026-12-29T07:43:19Z'
    from: Event
    status: Verify
requires:
  - "event: an SH5K-V13 without a battery on 1.2.0b2 or later, with no silent-blocks repair"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give an SH5K-30 its readings and its battery back: one block it never answers empties the whole fast input component.

From the first K-family diagnosis (wiki source page sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-summary, #786, 2026-12-28), over the inverter's own LAN port with a second client polling beside. Read from the document, not reproduced on a device.
- 5720 for 27 (backup and meter phases) timed out 3 of 3 rounds; it is a block of the fast input component (hybrid_inverter/registers.py). Every fast input field is empty in the reading and in 1030 recorded polls, while the dump holds the trackers and the phase: the component is read whole, so the silent block fails the rest, and RefusalMemory (device.py) gives a component that never answered up as silent.
- 13020 (battery voltage) is a fast input field and one of the two the battery capability is asked of (PROBES, capabilities.py), so no battery is granted and the forced charge command, power and every battery entity are missing: the owner's question.
- 13200, 13250, 13265 and 13280 time out too, as on the firmware in ABSENT_ON_FIRMWARE; this machine's version 1 is LCD_SH5K-30_V01_V01_U, with no PEARL or SAPPHIRE prefix.
- 33047, 33048 and 5628 read 0xFFFF and decode to 655350 W and 6553500 W; 5635, 5636, 13087 and 31213 read 65535: fields without a sentinel.
Options to weigh: the 5720 block in a component of its own (as 13200 is), gated for the K family or by the device's answer; a silent block given up per block instead of per component; the K family in ABSENT_ON_FIRMWARE by its version-1 string or by family. The owner's dump and block read test are the test data. Whether forced charging can be written on a K is unknown: nothing was written.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 08:46 CET: read before building, nothing changed. The document's dump has 5720-5728 answering with 0xFFFF in every word and 5729-5746 never answering; none of the other 113 documents with a dump fails this block. Its block read test (through Home Assistant, 3 rounds, 2 attempts) gives all five blocks the outcome 'timed out', with 13010 for 26 intermittent, and the owner names a second poller on the same inverter (another Sungrow integration). block_test.EVIDENCE leaves a timeout out on purpose: from this end a silent inverter and a lost answer are the same event, so by the project's own rule this document is no ground for a change in layout.py or a component of its own. What would be: a block read test at the K with the other poller stopped, showing a refusal or a drop, or the same timeouts alone on the link. The maintainer decides whether to split 5720-5746 off on this document anyway (it costs the 113 answering devices nothing) or to wait for that run.

2026-12-28 08:52 CET: the maintainer decided: wait for a second reading; no split on this document.

2026-12-29 08:18 CET: the second reading the maintainer waited for has arrived: ScotchlineHome's extended test in #786 (2026-12-29 05:51 UTC, comment of 06:15 UTC), with the other poller switched off. 5720 for 27 still never answers (timed out in 3 of 3 rounds, 5720 alone too), as do 13200, 13250, 13265 and 13280; 13010 for 26, intermittent before, now answers every time and nothing is intermittent. So the timeout is the machine's, not the second client's. Not ingested yet (T-061 (Ingest new diagnoses)). Next: ingest it, then the maintainer decides on splitting 5720-5746 off.

2026-12-29 08:46 CET: fixed in the repository, on the second reading. 5720 to 5746 is a component of its own (backup_and_meter_phases); 5720, 13200 and 13250-13280 are in ABSENT_ON_FIRMWARE for LCD_SH5K-30_V01_V01_U, and an entity on a skipped component is not created; 33047, 33048, 5628, 5635 and 5636 decode 0xFFFF as no value. Shown on the owner's own words only (tests/test_k_family.py), not on a K. Next: after the release, an SH5K-30 owner's diagnosis with an extended test, which then also runs the battery's checks.

2026-12-29 08:57 CET: nothing committed yet. The full gate's last run is in /tmp/gate.log (make check); the run before it failed only on tests/test_plausibility.py, which pinned the documents with a broken charge counter and now names bigz2012's P073 reading too. Next, on exit 0: two commits with .agents/tools/commit.py. First T-061 (Ingest new diagnoses): both raw documents, bigz2012's wiki pages, the wanted list, the generated docs, tests/test_plausibility.py, and capabilities.py by --blob with /tmp/cap.py (HEAD plus the P073 lines only). Then this task: registers.py, layout.py, device.py, capabilities.py, block_test.py, coordinator.py, sensor_descriptions.py, generate_firmware_support.py, tests/test_capabilities.py, test_device.py, test_k_family.py, test_sungrow_diagnosis.py, the SH-K pages. git reset -q the intent-to-add files first. The push needs the maintainer's yes; bb1ba6d waits for it too. make pin-check fails on the worktree until the next release, because skipped_on_firmware is not in the published 1.0.12.

2026-12-29 09:02 CET: gate exit 0 (15,662 passed, 1 skipped); the ingest is 596e625 and this task's change is the commit with this note, neither pushed. Next: the maintainer's yes for the push, then the next release, then an SH5K-30 owner's extended test on it.

2026-12-29 09:50 CET: pushed (5327321), GitHub's checks green; not released, 1.0.12 is without it.

2026-12-30 17:25 CET: a second K model, Wayne's SH5K-V13 on LCD_SH5K-V13_V40 (sh5k-v13-1p-wayne-anon-159613-battery-none-direct-lan.json), read on 1.0.12 behind a Modbus proxy: 5720, 13200 and 13250-13280 time out as on the SH5K-30, so its version 1 joins ABSENT_ON_FIRMWARE; 109 of 262 values None, the owner's zeros, which the fix in 1.0.13b1 covers. Open: holding 33047, 33149, 33151, 33179 and 33207 timed out too, but behind a proxy one silence can take the next reads with it, so not yet evidence of absence; a reading on 1.0.13 settles it.

2027-01-01 09:12 CET: electric-node (#786, 1.1.0, SH5K-V13 without a battery) still gets the silent-blocks repair after every reload: fast_holding (33047), forced_charging (33207), discharge_weekday (33151) and discharge_weekend (33179) time out, all battery settings. The Home tab works again. Options: do not ask these blocks where there is no battery, or do not raise the repair for them.

2027-01-01 13:35 CET: fixed for an SH5K-V13 without a battery (electric-node's and Wayne's): 33047-33048 and 33149-33150 are components of their own, so EMS mode and the feed-in limit stay when the battery's settings never answer, and without a battery those blocks raise no silent-blocks repair (silent_blocks.BATTERY_ONLY). Not gated by firmware: two readings cannot tell the firmware from the missing battery. Simulated only. Proof also: electric-node's entry on 1.2.0b2 without the repair.

2027-01-02 10:00 CET: the SH5K-30 half proven: ScotchlineHome's reading on 1.2.0b3 (#844, sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3) grants the battery and reads the trackers (296.6 V, 375.7 V), the phase (241 V) and battery voltage (57.5 V), only 5720-5746 and the firmware blocks silent; by the owner, forced charge and discharge work. Open: the SH5K-V13 half, electric-node's entry on 1.2.0b2 without the repair. Its all-ones readings are T-388 (K family all-ones readings).
<!-- SECTION:NOTES:END -->
