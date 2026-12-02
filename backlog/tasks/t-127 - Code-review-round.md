---
id: T-127
title: Code review round
status: Recurring
assignee: []
created_date: '2026-11-30T15:53:00Z'
updated_date: '2026-12-02T16:39:52Z'
due_date: '2026-12-16'
labels:
  - tooling
  - agent
  - recurring
milestone: m-5
dependencies: []
ordinal: 33000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Review the code unit with the oldest Last executed in `backlog/recurring/review-code.md`, every 2 weeks (skill copier-agent-workflow-review-code).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-11-30 CET: unit Hybrid inverter map reviewed (all 12 files). Fixed: resolve() carried a dead absence filter (the family table could only remove what a probe found, which resolve keeps), so it and the unused device_type_code parameter are gone, and the docstrings no longer claim the model decides anything; MG dropped from MPPT3's absence (MG7.5RL and up have three), which doc/compatibility.md published wrongly, and its intro no longer says the family 'rules out' features. Stale comments fixed: 13074's write scale by firmware (export_scale, registers), the discharge schedule 'read only' and its house count, mode 162's source, PV power limitation's diagnosis count. No ONE-SHOT markers, no literal addresses, every cited diagnosis file exists. Tests: targeted 241 passed; full make check pending. Uncommitted: the commit was refused by the auto-mode classifier, left for the maintainer.

2026-11-30 21:21 CET: committed as 4426710 after the maintainer's go; make check green (10568 passed). Also found test_pv_generation_cut.py calling the old resolve() signature, fixed in that commit. Next round: the oldest unit left, Capability test: running it.

2026-11-30 23:35 CET: unit Capability test: running it reviewed (all 8 files). Fixed: the upper-bound and window 2 checks read a lost readback as a finding (NO_EFFECT, which the ledger keeps as established), now INCONCLUSIVE; the restart's settings_survived compared every component but fast_holding from its pre-stop cache, now re-reads each snapshotted component; preflight's own-word write to an out-of-bounds control now goes through _touch like every other write (13074 counts as moved); writepath._word no longer duplicates base._write_word. Comments: DISCHARGE_SOC_FLOOR named 13058 for the min SoC (13059), restore_order's docstring described the SoC pair it does not order, a misplaced attribute docstring and a broken comment in base.py, a reference to a nonexistent T-032. Filed T-134 (Restore order: SoC pair). No ONE-SHOT markers, no dead code found. Tests: 3 new, 440 capability tests passed; make check running. Next round: Capability test: judging it.

2026-12-01 06:41 CET: unit Capability test: judging it reviewed (all 8 files). Fixed: the forced startup check read a lost 0xAA write, or a wake watched through lost reads, as NO_EFFECT (established), now INCONCLUSIVE (or REFUSED over a cable); the documented engine's start/stop read a stop watched through lost samples as NO_EFFECT, and its writes and the import limit's probe words took a busy answer (0x06) for a refusal. Revisions raised so houses measure again: forced startup 2, window 2 encoding 2, upper bounds 3 (the last two for the previous round's fix too). plausibility's history years now come from registers.HISTORY_FIRST_YEAR/HISTORY_YEARS instead of a second literal range, and SocDirection uses MAX_FAILURES; _import_limit_words writes through _write_word. Filed T-135 (One restore shield); the ledger wipe on an unknown transport is T-110 (Unknown-transport runs), already open. Tests: 6 new, 631 capability tests passed; make check next. Next round: Other devices.

2026-12-01 07:24 CET: units Other devices, Library core, Integration: setup and flows, Integration: entities reviewed (read by reviewer agents, each finding checked against the code here). Fixed: the managed wallbox test skipped its restore when the first write landed and lost its answer (gated on answered writes; now on touched, driver too); busy (0x06) no refusal in the standalone wallbox test and the SG coordinator; iHomeManager sample's unavailable markers now None; 3P3L legacy-id claim follows serves(); options flow keeps add-devices through the other-inverter question; device removal on an unloaded entry refuses; WiFi module via_device_id; unknown EV charging word writes the mode alone; window-end hour outside 0-24 unknown; dead TEXT_FIELDS, SungrowBattery.capacity_kwh, async_browse deleted; duplicated capability-test-block lookup, NEVER_PUBLISH literal, SG work-state sets, stale comments. Filed T-136 (Wallbox stop as decade), T-137 (Pack probe evidence), T-138 (Export scale key), T-139 (Owner writes and tests), T-140 (Setup checks the serial). Left for the diagnosis scripts unit: block_test's busy outcome, which shares its words with blocks.py. Next: Integration: diagnosis and capability test, Diagnosis scripts, Generators and helpers, Dev, release and CI.

2026-12-01 08:00 CET: units Integration: diagnosis and capability test, Diagnosis scripts, Generators and helpers, Dev, release and CI reviewed (reviewer agents read, each finding checked here). Every unit now has a Last executed date. Fixed: a leftover whose run moved nothing locked the capability test for good (dropped when read now); an owner's stop that left a wallbox or documented device changed raised no repair until restart; the inverter's repair restore ran with polling on; the 'not seen running' repair showed the 'registers refused' text (own text now); iHomeManager shares the SG's busy-aware nothing_answered; the CLI's --restore ignored an inverter not seen running and deleted its snapshot; Ctrl+C exited 5 with no snapshot and the diagnosis's handler read leave from args; probe units 'nothing here' on lost reads; ha_watch --restore went to :8125 whatever the note said; tag input pasted into run scripts; validate.yml without a read-only token; sync_version's script list hand-kept; make gen did not write the two review docs; the generated battery 'no' from a 0 % level alone; firmware_support missed packs on unit 2; history year range literals in four generators; stale comments and doc drift. Dead: testimony.unanswered. Filed T-141 (Release workflow order), T-142 (CI coverage and paths), T-143 (Field script restore), T-144 (Busy block outcome), T-145 (Restore without full poll), T-146 (Wallbox identify three-valued), T-147 (Generator lost reads), T-148 (Name review covers all). The managed wallbox restore fix reaches the diagnosis scripts only with a release and pin bump (they pin 0.1.61). Next round: due date, oldest unit first.

2026-12-01 15:30 CET: every task the round filed, T-134 (Restore order: SoC pair) through T-148 (Name review covers all), is done and archived. T-149 (Pack evidence follow-ups) is still open: T-137 (Pack probe evidence)'s fix raised it, and it and waits on the maintainer. The library fixes reach the diagnosis scripts only with a release and pin bump (they pin 0.1.61). Next round: due date, oldest unit first.

2026-12-02 17:45 CET: unit Hybrid inverter map reviewed (all 12 files), the first round with the extended checklist. Fixed: export_scale._ask caught ModbusError where the rest of the probe catches LOST, so a bare socket error on the probe write escaped before the read and put-back (test added, fails without the fix); faults.FaultWord carried each word's address beside registers.py's, read only by the test that held the two together, now the map alone; capabilities' four *_CODES_ONLY sets and their four copies of one branch in probe() are one table, GRANTED_ONLY_BY, and generate_firmware_support reads it (generated docs unchanged). Left as written: the schedule and history fields stay one declaration per register, because that is what makes registers.py reviewable against the specification. No ONE-SHOT markers, no literal addresses, no dead code. The 5214-only battery power sensors are T-046 (Battery power fallback), already filed. Next round: Capability test: running it.
<!-- SECTION:NOTES:END -->
